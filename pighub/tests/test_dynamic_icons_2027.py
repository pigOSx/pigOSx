import ast
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
import integrate
import icon_migrate
class DynamicIcons(unittest.TestCase):
    def test_patch_replaces_frozen_priorities(self):
        old="from pathlib import Path\ndef icon_candidates(r):\n    yield Path('/ancienne/banque.png')\n"
        new=integrate.patch_icons(old)
        self.assertIn(integrate.ICON_MARKER,new)
        self.assertNotIn("/ancienne/banque.png",new)
        self.assertEqual(integrate.patch_icons(new),new)
        self.assertEqual(len([n for n in ast.parse(new).body if isinstance(n,ast.FunctionDef)]),1)
    def test_no_periodic_overwrite_after_user_opt_in(self):
        with tempfile.TemporaryDirectory() as d:
            h=Path(d);data=h/".local/share";state=h/".local/state/pighub-central"
            app=data/"pigHub/app";(app/"assets").mkdir(parents=True)
            (app/"pighub.py").write_text(integrate.ICON_MARKER)
            icon=app/"assets/pighub.png";icon.write_bytes(b"identite-utilisateur")
            with patch.object(icon_migrate.os,"getuid",return_value=os.stat(h).st_uid or 1000):
                self.assertEqual(icon_migrate.sync(h,data,state,b"\x89PNG\r\n\x1a\nnouveau"),[])
            self.assertEqual(icon.read_bytes(),b"identite-utilisateur")

if __name__=="__main__":unittest.main()
