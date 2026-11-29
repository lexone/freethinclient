import urllib.request
from pathlib import Path
from app import users
import test_core


class ClientIsoDownloadTests(test_core.PanelTests):
    def test_iso_download_is_admin_only_and_streams_expected_bytes(self):
        root=Path(self.directory.name)/'boot';root.mkdir()
        self.server.configuration['boot_root']=str(root)
        self.assertEqual(self.request('/api/boot/client.iso')[0],401)
        self.login()
        self.assertEqual(self.request('/api/boot/client.iso')[0],404)
        content=b'ISO stream fixture'*(1024*100)
        (root/'freethinclient-blue-amd64.iso').write_bytes(content)
        request=urllib.request.Request(self.url+'/api/boot/client.iso',headers={'Cookie':self.cookie})
        with urllib.request.urlopen(request) as response:
            self.assertEqual(response.headers['Content-Type'],'application/x-iso9660-image')
            self.assertIn('attachment',response.headers['Content-Disposition'])
            self.assertEqual(response.read(),content)
        self.assertTrue(self.request('/api/fleet')[1]['boot']['iso_available'])
        users.save(self.server.store,dict(username='operator',name='Operator',role='operator',password='operator long password'),'admin')
        self.request('/api/login',dict(username='operator',password='operator long password'))
        self.assertEqual(self.request('/api/boot/client.iso')[0],403)
