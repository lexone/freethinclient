"""Capture BIOS and UEFI boot of new media in empty disposable QEMU VMs.

This validates boot only. It does not approve a disk choice or claim a complete
installation. The media's interactive disk/network/account choices stay intact.
"""
import argparse
import json
import os
import socket
import subprocess
import tempfile
import time
from pathlib import Path
from PIL import Image


def boot(iso,output,uefi):
    mode='uefi' if uefi else 'bios'
    with tempfile.TemporaryDirectory(prefix='ftc-iso-boot-') as temporary:
        temporary=Path(temporary);disk=temporary/'empty.qcow2';qmp=temporary/'qmp.sock'
        subprocess.run(['qemu-img','create','-f','qcow2',str(disk),'100G'],check=True)
        command=['qemu-system-x86_64','-machine','q35,accel=tcg','-m','3072','-smp','2',
                 '-cdrom',str(iso),'-drive','file='+str(disk)+',format=qcow2,if=virtio',
                 '-boot','order=d','-display','none','-qmp','unix:'+str(qmp)+',server=on,wait=off',
                 '-serial','file:'+str(output/f'boot-{mode}.log'),'-no-reboot']
        if uefi:
            import shutil
            code=next((path for path in (Path('/usr/share/OVMF/OVMF_CODE_4M.fd'),Path('/usr/share/OVMF/OVMF_CODE.fd')) if path.exists()),None)
            if code is None:raise RuntimeError('OVMF não encontrado')
            original=code.with_name(code.name.replace('CODE','VARS'))
            variables=temporary/'OVMF_VARS.fd';shutil.copyfile(original,variables)
            command+=['-drive',f'if=pflash,format=raw,readonly=on,file={code}',
                      '-drive',f'if=pflash,format=raw,file={variables}']
        process=subprocess.Popen(command,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
        connection=None
        try:
            for _ in range(100):
                if qmp.exists():break
                if process.poll() is not None:raise RuntimeError(process.stderr.read().decode())
                time.sleep(.1)
            connection=socket.socket(socket.AF_UNIX);connection.connect(str(qmp));reader=connection.makefile('rb')
            json.loads(reader.readline())
            def execute(name,arguments=None):
                connection.sendall((json.dumps(dict(execute=name,arguments=arguments or {}))+'\n').encode())
                while True:
                    value=json.loads(reader.readline())
                    if 'error' in value:raise RuntimeError(value)
                    if 'return' in value:return value['return']
            execute('qmp_capabilities')
            for elapsed in range(0,120,10):
                if process.poll() is not None:raise RuntimeError('QEMU encerrou antes da captura')
                print(f'Boot {mode}: {elapsed}s',flush=True);time.sleep(10)
            ppm=temporary/'screen.ppm';execute('screendump',{'filename':str(ppm)})
            image=Image.open(ppm).convert('RGB');image.save(output/f'boot-{mode}.png')
            assert len(image.resize((64,48)).getcolors(3072) or [])>8,'Tela de boot sem conteúdo suficiente'
            state=execute('query-status');assert state['status']=='running',state
            return dict(mode=mode,state='boot-captured',full_install_test=False)
        finally:
            if connection:connection.close()
            process.terminate()
            try:process.wait(timeout=5)
            except subprocess.TimeoutExpired:process.kill();process.wait()


def main():
    if os.environ.get('GITHUB_ACTIONS')!='true':raise SystemExit('Teste restrito a runner descartável')
    parser=argparse.ArgumentParser();parser.add_argument('iso',type=Path);parser.add_argument('output',type=Path);args=parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    results=[boot(args.iso.resolve(),args.output,uefi) for uefi in (False,True)]
    (args.output/'boot-validation.json').write_text(json.dumps(results,indent=2))
    print('Boot BIOS/UEFI capturado. Instalação completa ainda exige homologação.')


if __name__=='__main__':main()
