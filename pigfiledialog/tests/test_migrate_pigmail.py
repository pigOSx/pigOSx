import ast,hashlib,sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
import migrate_pigmail as m
class PatchTests(unittest.TestCase):
    def test_patch_only_function(self):
        raw=b'def choose(parent,title,save=False,name="",folder=None):\n return None\n\ndef other():\n return "unchanged"\n'
        node=ast.parse(raw.decode()).body[0]
        fingerprint=hashlib.sha256(ast.get_source_segment(raw.decode(),node).encode()).hexdigest()
        with patch.object(m,"KNOWN_CHOOSE",fingerprint):
            changed=m.patch_code(raw)
            self.assertIn(b"from pigfiledialog_ui.api import choose",changed)
            self.assertEqual(changed.split(b"def other():")[1],raw.split(b"def other():")[1])
            self.assertEqual(m.patch_code(changed),changed)
            with self.assertRaises(ValueError):m.patch_code(raw.replace(b"return None",b"return 1"))
    def test_unrecognized(self):
        with self.assertRaises(ValueError):m.patch_code(b"def choose():\n pass\n")
