import importlib.util
import json
import tarfile
import tempfile
import unittest
import subprocess
import sys
import shutil
import os
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('server_iso',ROOT/'scripts/build-server-iso.py')
iso=importlib.util.module_from_spec(spec);spec.loader.exec_module(iso)


class ServerIsoTests(unittest.TestCase):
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
