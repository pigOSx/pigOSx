import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
import core
class RegisterTests(unittest.TestCase):
    def test_complete_bootstrap(self):
        feed=core.validate_feed(core.read_json(ROOT/'content/bootstrap.json'))
        self.assertGreaterEqual(len(feed['canon']['characters']),192)
        self.assertGreaterEqual(len(feed['canon']['events']),21)
        self.assertTrue(core.pdf_valid((ROOT/'content/registre.pdf').read_bytes()))
    def test_valid_pdf_cache(self):
        raw=(ROOT/'content/registre.pdf').read_bytes()
        from io import BytesIO
        class Response(BytesIO):
            def geturl(self):return core.REGISTER_URL
        with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,{'XDG_CACHE_HOME':d}):
            with patch('urllib.request.urlopen',return_value=Response(raw)):
                path,status=core.register_pdf()
                self.assertEqual(path.read_bytes(),raw)
                self.assertIn('GitHub',status)
            with patch('urllib.request.urlopen',side_effect=OSError('offline')):
                cached,status=core.register_pdf()
                self.assertEqual(cached,path)
                self.assertIn('cache',status)
    def test_invalid_pdf_preserves_cache(self):
        raw=(ROOT/'content/registre.pdf').read_bytes()
        from io import BytesIO
        class Response(BytesIO):
            def geturl(self):return core.REGISTER_URL
        with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,{'XDG_CACHE_HOME':d}):
            with patch('urllib.request.urlopen',return_value=Response(raw)):path,_=core.register_pdf()
            with patch('urllib.request.urlopen',return_value=Response(b'an invalid remote document')):
                cached,status=core.register_pdf()
                self.assertEqual(cached.read_bytes(),raw)
                self.assertIn('cache',status)
