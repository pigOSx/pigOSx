import sys
import tempfile
import unittest
from pathlib import Path
src=Path(__file__).resolve().parents[1]/'src'
if src.exists():sys.path.insert(0,str(src))
import backend as b
class CustomProviderTests(unittest.TestCase):
    def test_persist_name_and_profile(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'profiles.json'
            uuid='00000000-0000-0000-0000-000000000001'
            self.assertEqual(b.save_profile_provider('FroggyVPN',path=p),'FroggyVPN')
            b.save_profile_provider('froggyvpn',uuid,path=p)
            self.assertEqual(b.load_profile_providers(p),(['FroggyVPN'],{uuid:'FroggyVPN'}))
            self.assertEqual(p.stat().st_mode&0o777,0o600)
            self.assertNotIn('privatekey',p.read_text().lower())
    def test_invalid_provider_rejected(self):
        with self.assertRaises(b.VPNError):b.provider_name('bad\nname')
        with self.assertRaises(b.VPNError):b.provider_name(' ')
    def test_corrupt_storage_safe(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'profiles.json';p.write_text('broken')
            self.assertEqual(b.load_profile_providers(p),([],{}))
if __name__=='__main__':unittest.main()
