#!/usr/bin/env python3
"""Capture real UI screenshots from an isolated, clearly marked demo panel."""
import argparse
import base64
import json
import os
import secrets
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
if os.name=='nt':sys.path.insert(0,str(Path(tempfile.gettempdir())/'ftc-browser-deps'))
import websocket
from app.server import ControlServer
from app.security import password_hash
from app import fleet


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,default=ROOT/'docs/images');parser.add_argument('--chrome');args=parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    chrome=args.chrome or shutil.which('google-chrome') or r'C:\Program Files\Google\Chrome\Application\chrome.exe'
    with tempfile.TemporaryDirectory(prefix='ftc-guide-') as temporary:
        temporary=Path(temporary);boot=temporary/'boot';boot.mkdir()
        for name in ('vmlinuz','initrd.img','filesystem.squashfs','boot.ipxe','freethinclient-blue-amd64.iso'):(boot/name).write_text('Demonstration fixture, not a boot image')
        image_state=temporary/'image';image_state.mkdir();unit=image_state/'worker.service';unit.touch()
        (image_state/'status.json').write_text(json.dumps(dict(state='done',step=5,message='Imagem publicada. Reinicie os clientes para carregar a nova versão.',timestamp=int(time.time()),actor='admin',versions={'chromium':'exemplo de versão instalada','linux-image-amd64':'Debian 12'},rollback_available=True)))
        (image_state/'job.log').write_text('Demonstração do acompanhamento\nComponentes do cliente atualizados.\nImagem publicada; próximo passo: reiniciar os clientes pelo PXE.\n',encoding='utf-8')
        update=temporary/'update.json';update.write_text(json.dumps(dict(state='current',version=(ROOT/'VERSION').read_text().strip(),timestamp=int(time.time()),log=['Consulta de demonstração: assinatura válida.','A versão instalada está atualizada.'])))
        password=secrets.token_urlsafe(24)
        server=ControlServer(('127.0.0.1',0),temporary/'data',dict(admin_hash=password_hash(password),repository='lexone/freethinclient',secure_cookie=False,
            update_status=str(update),update_request=str(temporary/'request.json'),boot_root=str(boot),image_status=str(image_state/'status.json'),image_unit=str(unit)))
        group=fleet.save_group(server.store,dict(name='Laboratório 01',description='Navegação e sistemas da instituição',homepage='https://www.example.org',mode='desktop',show_shutdown=True,show_restart=True,dns_override=True,dns_servers=['192.0.2.53'],allow_network_settings=True))
        device=fleet.enroll(server.store,dict(name='pc-lab-01',mac='02:00:00:00:00:10',firmware='uefi'))
        fleet.assign(server.store,dict(id=device['id'],group_id=group))
        fleet.heartbeat(server.store,device['id'],dict(ip='192.0.2.21',dns_status=dict(state='applied',message='DNS do grupo aplicado.')))
        fleet.enroll(server.store,dict(name='pc-novo-02',mac='02:00:00:00:00:20',firmware='uefi'))
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        profile=temporary/'chrome'
        process=subprocess.Popen([chrome,'--headless=new','--no-sandbox','--disable-gpu','--no-first-run','--no-default-browser-check','--remote-debugging-port=0','--user-data-dir='+str(profile),'about:blank'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
        ws=None
        try:
            active=profile/'DevToolsActivePort';deadline=time.time()+20
            while not active.exists():
                if process.poll() is not None or time.time()>deadline:raise RuntimeError('Chrome não iniciou')
                time.sleep(.1)
            port=active.read_text().splitlines()[0]
            pages=json.load(urllib.request.urlopen('http://127.0.0.1:'+port+'/json'))
            ws=websocket.create_connection(next(page for page in pages if page['type']=='page')['webSocketDebuggerUrl'],suppress_origin=True,timeout=10)
            number=0
            def call(method,params=None):
                nonlocal number
                number+=1;identity=number;ws.send(json.dumps(dict(id=identity,method=method,params=params or {})))
                while True:
                    result=json.loads(ws.recv())
                    if result.get('id')==identity:
                        if 'error' in result:raise RuntimeError(result['error'])
                        return result.get('result',{})
            def js(expression,wait=False):
                result=call('Runtime.evaluate',dict(expression=expression,returnByValue=True,awaitPromise=wait))
                if 'exceptionDetails' in result:raise RuntimeError(result['exceptionDetails'])
                return result.get('result',{}).get('value')
            def wait(expression):
                deadline=time.time()+15
                while not js(expression):
                    if time.time()>deadline:raise RuntimeError('UI timeout: '+expression)
                    time.sleep(.1)
            def screenshot(name):
                time.sleep(.25)
                raw=call('Page.captureScreenshot',dict(format='png',captureBeyondViewport=False))['data']
                (args.output/name).write_bytes(base64.b64decode(raw))
            call('Emulation.setDeviceMetricsOverride',dict(width=1440,height=1000,deviceScaleFactor=1,mobile=False))
            call('Page.navigate',dict(url=f'http://127.0.0.1:{server.server_port}/'))
            wait("document.readyState==='complete' && document.getElementById('login-form')!==null")
            js("const badge=document.createElement('div');badge.textContent='AMBIENTE DE DEMONSTRAÇÃO · dados ilustrativos';badge.style.cssText='position:fixed;bottom:12px;right:12px;background:#08233f;color:white;padding:7px 12px;font:12px sans-serif;z-index:99999;border-radius:6px';document.body.appendChild(badge)")
            screenshot('01-login.png')
            js("document.querySelector('[name=username]').value='admin';document.querySelector('[name=password]').value="+json.dumps(password)+";document.getElementById('login-form').requestSubmit()")
            wait("document.getElementById('dashboard').hidden===false")
            for key,name in [('overview','02-visao-geral.png'),('machines','03-maquinas.png'),('groups','04-grupos.png'),('shortcuts','05-atalhos.png'),('network','06-rede-dns.png'),('boot','07-imagens-boot.png'),('updates','08-atualizacoes.png'),('users','09-usuarios.png'),('desktop','10-aparencia.png')]:
                js("location.hash='#"+key+"';window.scrollTo(0,0)")
                if key=='groups':js("resetGroup(fleetState.groups[0]);window.scrollTo(0,0)")
                screenshot(name)
                if key=='boot':
                    js("document.getElementById('image-manager').scrollIntoView({block:'start'})")
                    screenshot('12-manutencao-imagem.png')
            js("location.hash='#machines';window.scrollTo(0,0);openRemoteConsole(fleetState.devices.find(d=>d.approved))")
            screenshot('11-console-remoto.png')
            print('Capturadas 12 telas reais do painel em ambiente de demonstração.')
        finally:
            if ws:
                try:ws.send(json.dumps(dict(id=9999,method='Browser.close')))
                except Exception:pass
                ws.close()
            try:process.wait(timeout=5)
            except subprocess.TimeoutExpired:process.kill();process.wait()
            server.shutdown();server.server_close();thread.join()


if __name__=='__main__':main()
