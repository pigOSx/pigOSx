import os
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
