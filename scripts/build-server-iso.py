#!/usr/bin/env python3
"""Remaster verified Ubuntu media; preserve original BIOS/UEFI boot images.

The distributed ISO asks for network, disk and Linux identity. It contains no
password, private signing key, machine token or universal client certificate.
"""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import tarfile
import tempfile
from pathlib import Path

SOURCE=Path(__file__).resolve().parents[1]
UBUNTU_NAME='ubuntu-24.04.5-live-server-amd64.iso'
UBUNTU_SHA256='97f3d7ffb032c3eb3b23d2c8be9cc76e60c2c1f2c0146ba5ba9fe01cafae0fd8'


def digest(path):
    result=hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda:stream.read(4*1024*1024),b''):result.update(block)
    return result.hexdigest()


def media_checksums(original,overrides):
    """Retain Ubuntu's media checks and refresh added or modified files."""
    lines=[]
    for line in original.splitlines():
        name=line[34:].removeprefix('./')
        if name not in overrides and name!='md5sum.txt':lines.append(line)
    for name,path in sorted(overrides.items()):
        checksum=hashlib.md5(Path(path).read_bytes(),usedforsecurity=False).hexdigest()
        lines.append(checksum+'  ./'+name)
    return '\n'.join(lines)+'\n'


def autoinstall():
    return {'autoinstall':{'version':1,'interactive-sections':['network','storage','identity'],
        'locale':'pt_BR.UTF-8','keyboard':{'layout':'br'},'timezone':'America/Sao_Paulo',
        'refresh-installer':{'update':False},'ssh':{'install-server':True,'allow-pw':True},
        'late-commands':[
            ['sh','-c','cd /cdrom/freethinclient && sha256sum -c SHA256SUMS'],
            ['mkdir','-p','/target/opt/freethinclient-installer'],
            ['tar','-xzf','/cdrom/freethinclient/payload.tar.gz','-C','/target/opt/freethinclient-installer'],
            ['install','-m','0644','/target/opt/freethinclient-installer/deploy/freethinclient-firstboot.service','/target/etc/systemd/system/freethinclient-firstboot.service'],
            ['curtin','in-target','--target=/target','--','systemctl','enable','freethinclient-firstboot.service']],
        'shutdown':'reboot'}}


def payload(target,build_client=True):
    with tarfile.open(target,'w:gz') as archive:
        for name in ('VERSION','README.md','install.sh','app','web','client','scripts','deploy','docs'):
            path=SOURCE/name
            for file in sorted(path.rglob('*')) if path.is_dir() else [path]:
                relative=file.relative_to(SOURCE)
                public=relative.as_posix()=='deploy/release-public.pem'
                if file.is_file() and not file.is_symlink() and '__pycache__' not in file.parts and (public or file.suffix not in ('.pem','.key','.pyc','.env','.iso','.pdf')):
                    archive.add(file,arcname=relative.as_posix(),recursive=False)
        import io
        raw=json.dumps({'build_client':build_client}).encode()
        info=tarfile.TarInfo('appliance.json');info.size=len(raw);info.mode=0o644
        archive.addfile(info,io.BytesIO(raw))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ubuntu-iso',type=Path,required=True)
    parser.add_argument('--ubuntu-sha256',default=UBUNTU_SHA256)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--panel-only',action='store_true',help='Do not build the client image on first boot')
    args=parser.parse_args()
    base=args.ubuntu_iso.resolve();output=args.output.resolve()
    if not base.is_file() or output.exists() or base==output:raise SystemExit('Use uma ISO de origem existente e um destino novo.')
    if not re.fullmatch('[a-fA-F0-9]{64}',args.ubuntu_sha256):raise SystemExit('SHA-256 inválido')
    if digest(base)!=args.ubuntu_sha256.lower():raise SystemExit('A ISO Ubuntu não corresponde ao SHA-256 esperado.')
    if not shutil.which('xorriso'):raise SystemExit('Instale xorriso em um builder Linux.')
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='ftc-server-iso-') as folder:
        folder=Path(folder);media=folder/'freethinclient';media.mkdir()
        payload(media/'payload.tar.gz',not args.panel_only)
        (media/'SHA256SUMS').write_text(digest(media/'payload.tar.gz')+'  payload.tar.gz\n')
        config=folder/'autoinstall.yaml';config.write_text(json.dumps(autoinstall(),ensure_ascii=False,indent=2),encoding='utf-8')
        grub=folder/'grub.cfg'
        info=folder/'disk-info'
        subprocess.run(['xorriso','-osirrox','on','-indev',str(base),'-extract','/.disk/info',str(info)],check=True)
        if not re.search(r'Ubuntu-Server 24\.04\.[0-9]+.*amd64',info.read_text()):
            raise SystemExit('A mídia deve ser Ubuntu Server 24.04 LTS amd64.')
        subprocess.run(['xorriso','-osirrox','on','-indev',str(base),'-extract','/boot/grub/grub.cfg',str(grub)],check=True)
        text=grub.read_text();text=text.replace('Try or Install Ubuntu Server','Instalar FreeThinClient (rede, disco e usuario)')
        # xorriso preserves the read-only mode of files stored on optical media.
        grub.chmod(0o644)
        grub.write_text(text)
        original_checksums=folder/'original-md5sum.txt'
        subprocess.run(['xorriso','-osirrox','on','-indev',str(base),'-extract','/md5sum.txt',str(original_checksums)],check=True)
        checksums=folder/'updated-md5sum.txt'
        overrides={'boot/grub/grub.cfg':grub,'autoinstall.yaml':config}
        overrides.update({'freethinclient/'+file.name:file for file in media.iterdir()})
        checksums.write_text(media_checksums(original_checksums.read_text(),overrides))
        # Do not pass the zero-touch `autoinstall` kernel flag: retain the
        # installer's confirmation as well as network/storage/identity screens.
        subprocess.run(['xorriso','-indev',str(base),'-outdev',str(output),'-boot_image','any','replay',
                        '-map',str(config),'/autoinstall.yaml','-map',str(media),'/freethinclient',
                        '-map',str(grub),'/boot/grub/grub.cfg','-map',str(checksums),'/md5sum.txt','-commit','-end'],check=True)
    (output.parent/'SHA256SUMS').write_text(digest(output)+'  '+output.name+'\n')
    print('ISO criada:',output)
    print('Instalação assistida: rede, disco e conta Linux. Pacotes e imagem cliente exigem internet no primeiro boot.')


if __name__=='__main__':main()
