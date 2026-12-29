import sys
import unittest
from unittest.mock import patch, Mock
from pathlib import Path
src=Path(__file__).resolve().parents[1]/'src'
if src.exists():sys.path.insert(0,str(src))
import backend as b

def catalogue(*builds):
    return {'schema_version':1,'applications':[{'id':'pigvpn','builds':list(builds)}]}
def build(v,channel='pilot',name='pigvpn'):
    return {'package':name,'version':v,'channel':channel,'url':'https://evil.invalid/script','command':'evil'}
class UpdateTests(unittest.TestCase):
    def test_numeric_version_order_and_no_downgrade(self):
        self.assertEqual(b.find_update(catalogue(build('0.2.9'),build('0.2.10')),installed='0.2.2'),('0.2.10','pilot'))
        self.assertIsNone(b.find_update(catalogue(build('0.2.1')),installed='0.2.2'))
    def test_reject_foreign_package_and_invalid_version(self):
        self.assertIsNone(b.find_update(catalogue(build('9.9.9',name='pigmail'),build('999.9.9; bad'),build('1.0.0','experimental')),installed='0.2.2'))
    def test_catalogue_missing(self):
        with self.assertRaises(ValueError):b.find_update({'schema_version':1,'applications':[]})
    def test_untrusted_fields_not_returned(self):
        self.assertEqual(b.find_update(catalogue(build('1.0.0','stable')),installed='0.2.2'),('1.0.0','stable'))
    def test_reject_redirect(self):
        response=Mock();response.geturl.return_value='https://evil.invalid/catalogue'
        opener=Mock();opener.open.return_value.__enter__=Mock(return_value=response);opener.open.return_value.__exit__=Mock(return_value=False)
        with patch.object(b.urllib.request,'build_opener',return_value=opener):
            with self.assertRaises(b.VPNError):b.check_updates()
if __name__=='__main__':unittest.main()
