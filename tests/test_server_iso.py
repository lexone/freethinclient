import importlib.util
import json
import tarfile
import tempfile
import unittest
import subprocess
import sys
import shutil
import os
from unittest.mock import patch
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('server_iso',ROOT/'scripts/build-server-iso.py')
iso=importlib.util.module_from_spec(spec);spec.loader.exec_module(iso)


class ServerIsoTests(unittest.TestCase):
    def test_builder_accepts_read_only_grub_extracted_from_optical_media(self):
        with tempfile.TemporaryDirectory() as folder:
            folder=Path(folder);base=folder/'ubuntu.iso';base.write_bytes(b'verified media fixture')
            output=folder/'result.iso'
            def xorriso(command,**kwargs):
                if '-extract' in command:
                    name=command[command.index('-extract')+1];target=Path(command[-1])
                    target.write_text('Ubuntu-Server 24.04.5 LTS amd64' if name=='/.disk/info' else '0'*32+'  ./boot/grub/grub.cfg\n' if name=='/md5sum.txt' else 'Try or Install Ubuntu Server')
                    target.chmod(0o444)
                else:
                    grub=Path(command[command.index('/boot/grub/grub.cfg')-1])
                    self.assertIn('Instalar FreeThinClient',grub.read_text())
                    checksums=Path(command[command.index('/md5sum.txt')-1]).read_text()
                    self.assertNotIn('0'*32,checksums)
                    self.assertIn('./freethinclient/payload.tar.gz',checksums)
                    output.write_bytes(b'remastered fixture')
            with patch.object(sys,'argv',['builder','--ubuntu-iso',str(base),'--ubuntu-sha256',iso.digest(base),'--output',str(output)]),patch.object(iso.shutil,'which',return_value='xorriso'),patch.object(iso.subprocess,'run',side_effect=xorriso):
                iso.main()
            self.assertTrue((folder/'SHA256SUMS').is_file())

    def test_media_checksums_preserve_ubuntu_and_replace_changed_entries(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'new';path.write_bytes(b'new configuration')
            old='a'*32+'  ./casper/filesystem.squashfs\n'+'b'*32+'  ./boot/grub/grub.cfg\n'
            result=iso.media_checksums(old,{'boot/grub/grub.cfg':path})
            self.assertIn('a'*32+'  ./casper/filesystem.squashfs',result)
            self.assertNotIn('b'*32,result)
            import hashlib
            self.assertIn(hashlib.md5(path.read_bytes()).hexdigest()+'  ./boot/grub/grub.cfg',result)

    def test_media_requires_network_disk_and_identity_choices(self):
        value=iso.autoinstall()['autoinstall']
        self.assertEqual(value['interactive-sections'],['network','storage','identity'])
        self.assertNotIn('password',json.dumps(value))
        self.assertNotIn('identity',value)
        self.assertEqual(value['shutdown'],'reboot')
        self.assertEqual(value['late-commands'][0],['sh','-c','cd /cdrom/freethinclient && sha256sum -c SHA256SUMS'])
        self.assertTrue(any('freethinclient-firstboot.service' in str(command) for command in value['late-commands']))

    def test_payload_contains_installer_and_only_public_signing_key(self):
        with tempfile.TemporaryDirectory() as folder:
            archive=Path(folder)/'payload.tar.gz';iso.payload(archive,True)
            with tarfile.open(archive) as source:
                names=source.getnames()
                self.assertIn('install.sh',names)
                self.assertIn('scripts/setup-server.sh',names)
                self.assertIn('deploy/freethinclient-firstboot.service',names)
                self.assertEqual([name for name in names if name.endswith(('.pem','.key','.env'))],['deploy/release-public.pem'])
                self.assertTrue(json.load(source.extractfile('appliance.json'))['build_client'])
                self.assertFalse(any('.git/' in name or 'identity.json' in name for name in names))

    @unittest.skipUnless(os.name=='nt','Validação do montador PowerShell no Windows')
    def test_join_verifies_parts_and_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as folder:
            folder=Path(folder);source=folder/'fixture.iso';data=b'ISO assembler fixture'*15000;source.write_bytes(data)
            target=folder/'download'
            subprocess.run([sys.executable,str(ROOT/'scripts/split-iso.py'),str(source),str(target)],check=True,capture_output=True)
            shutil.copyfile(ROOT/'scripts/join-iso.ps1',target/'join-iso.ps1')
            result=subprocess.run(['powershell','-NoProfile','-ExecutionPolicy','Bypass','-File',str(target/'join-iso.ps1')],capture_output=True)
            self.assertEqual(result.returncode,0,result.stderr.decode(errors='replace'))
            self.assertEqual((target/'fixture.iso').read_bytes(),data)
            result=subprocess.run(['powershell','-NoProfile','-ExecutionPolicy','Bypass','-File',str(target/'join-iso.ps1')],capture_output=True)
            self.assertNotEqual(result.returncode,0)
