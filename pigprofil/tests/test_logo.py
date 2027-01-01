import os
import ast
from pathlib import Path
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
import logo

class LogoTests(unittest.TestCase):
    def test_repairs_exact_application_and_keeps_other_files(self):
        with tempfile.TemporaryDirectory() as d:
            h=Path(d);data=h/".local/share";apps=data/"applications";apps.mkdir(parents=True)
            icon=h/"official.png";icon.write_bytes(b"\x89PNG\r\n\x1a\nTEST")
            old=apps/"pigapp-pigprofil.desktop"
            before="[Desktop Entry]\nName=pigProfil\nExec=pigprofil\nIcon=old\n[Desktop Action Test]\nIcon=do-not-touch\n"
            old.write_text(before)
            other=apps/"pigmail.desktop";other.write_text("[Desktop Entry]\nName=pigMail\nExec=pigmail\nIcon=old\n")
            hub=data/"pigHub/app";hub.mkdir(parents=True);(hub/"pighub.py").write_text("# existing hub")
            fixed,skipped=logo.repair(h,data,icon,h/"Bureau")
            self.assertFalse(skipped)
            self.assertIn("Icon="+str(icon),old.read_text())
            self.assertIn("Icon=do-not-touch",old.read_text())
            self.assertIn("Icon=old",other.read_text())
            self.assertEqual(next(apps.glob("*.avant-logo-*")).read_text(),before)
            self.assertEqual((hub/"assets/pigprofil.png").read_bytes(),icon.read_bytes())
            self.assertEqual((data/"icons/hicolor/256x256/apps/pigprofil.png").read_bytes(),icon.read_bytes())
            self.assertEqual(logo.repair(h,data,icon,h/"Bureau")[0],[])
    def test_priority_in_legacy_hub(self):
        with tempfile.TemporaryDirectory() as d:
            h=Path(d);data=h/".local/share";hub=data/"pigHub/app";hub.mkdir(parents=True)
            icon=h/"official.png";icon.write_bytes(b"\x89PNG\r\n\x1a\nTEST")
            code=hub/"pighub.py"
            code.write_text("from pathlib import Path\ndef icon_candidates(r):\n    from pathlib import Path\n    yield Path('/generic.png')\n")
            changed,skipped=logo.repair(h,data,icon,h/"Bureau")
            self.assertFalse(skipped)
            self.assertEqual((hub/"signature04/pigprofil.png").read_bytes(),icon.read_bytes())
            source=code.read_text();f=next(n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef))
            scope={"Path":Path};exec(compile(ast.Module(body=[f],type_ignores=[]),"<test>","exec"),scope)
            resolve=scope["icon_candidates"]
            for key in ("pigprofil","desktop:pigapp-pigprofil.desktop","desktop:org.pigosx.pigprofil.desktop"):
                self.assertEqual(next(resolve({"key":key,"app":None})),icon)
            self.assertEqual(next(resolve({"key":"pigmail","app":None})),Path("/generic.png"))
            self.assertEqual(logo.repair(h,data,icon,h/"Bureau")[0],[])
    def test_symlink_is_preserved(self):
        with tempfile.TemporaryDirectory() as d:
            h=Path(d);data=h/".local/share";apps=data/"applications";apps.mkdir(parents=True)
            icon=h/"official.png";icon.write_bytes(b"\x89PNG\r\n\x1a\nTEST")
            target=h/"target.desktop";target.write_text("KEEP")
            (apps/"pigprofil.desktop").symlink_to(target)
            _,skipped=logo.repair(h,data,icon,h/"Bureau")
            self.assertTrue(skipped)
            self.assertEqual(target.read_text(),"KEEP")
if __name__=="__main__":unittest.main()

