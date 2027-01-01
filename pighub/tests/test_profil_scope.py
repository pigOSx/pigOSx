import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
import icon_migrate as m

class ProfilScopeTests(unittest.TestCase):
    def test_exact_live_regression_and_idempotence(self):
        with tempfile.TemporaryDirectory() as d:
            h=Path(d);data=h/".local/share";app=data/"pigHub/app/pighub.py"
            app.parent.mkdir(parents=True)
            icon=h/"official.png";icon.write_bytes(b"test")
            source=("from pathlib import Path\n"
                    "def icon_candidates(r):\n"
                    "    # pigProfil official icon 0.1.3\n"
                    "    if r['key']=='pigprofil':\n"
                    f"        _profil_icon = Path({str(icon)!r})\n"
                    "        if _profil_icon.is_file(): yield _profil_icon\n"
                    "    # Fin pigProfil official icon\n"
                    "    from pathlib import Path\n"
                    "    yield Path('/generic.png')\n")
            app.write_text(source)
            scope={};exec(source,scope)
            with self.assertRaises(UnboundLocalError):next(scope["icon_candidates"]({"key":"pigprofil"}))
            with patch.object(m.os,"getuid",return_value=os.stat(h).st_uid or 1000):
                self.assertTrue(m.repair_profil_scope(h,data))
                self.assertFalse(m.repair_profil_scope(h,data))
            scope={};exec(app.read_text(),scope)
            self.assertEqual(next(scope["icon_candidates"]({"key":"pigprofil"})),icon)
            self.assertEqual(next(scope["icon_candidates"]({"key":"pigmail"})),Path("/generic.png"))
            self.assertEqual(next(app.parent.glob("*.avant-profil-scope-*")).read_text(),source)
            self.assertEqual(len(list(app.parent.glob("*.avant-profil-scope-*"))),1)

    def test_unrelated_or_symlink_untouched(self):
        with tempfile.TemporaryDirectory() as d:
            h=Path(d);data=h/".local/share";app=data/"pigHub/app/pighub.py"
            app.parent.mkdir(parents=True);app.write_text("KEEP=1\n")
            with patch.object(m.os,"getuid",return_value=os.stat(h).st_uid or 1000):
                self.assertFalse(m.repair_profil_scope(h,data))
                target=h/"target.py";target.write_text("KEEP=2\n");app.unlink();app.symlink_to(target)
                self.assertFalse(m.repair_profil_scope(h,data))
                self.assertEqual(target.read_text(),"KEEP=2\n")
if __name__=="__main__":unittest.main()

