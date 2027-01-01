import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
import core
from integrate import patch_source, patch_icons, integrate
from pig_catalogue import discover
SAMPLE='''def icon_candidates(r):
    key=r['key']
    yield ASSETS/(key+'.png')

class Hub(Gtk.ApplicationWindow):
    def __init__(self,application):
        controls=Gtk.Box()
        self.hidden_count=label('', 'muted');controls.pack_start(self.hidden_count,True,True,0)
        self.refresh()
'''
class CentralTests(unittest.TestCase):
    def test_signature_icon_and_version(self):
        import xml.etree.ElementTree as ET
        root=Path(__file__).resolve().parents[1]
        icon=ET.parse(root/"assets/pighub-central.svg").getroot()
        ns={"s":"http://www.w3.org/2000/svg"}
        import base64,struct
        image=icon.find("s:image",ns)
        self.assertIsNotNone(image)
        href=image.get("{http://www.w3.org/1999/xlink}href")
        self.assertTrue(href.startswith("data:image/png;base64,"))
        png=base64.b64decode(href.split(",",1)[1],validate=True)
        self.assertEqual(png,(root/"assets/pighub.png").read_bytes())
        self.assertEqual(png[:8],b"\x89PNG\r\n\x1a\n")
        self.assertEqual(struct.unpack(">II",png[16:24]),(256,256))
        self.assertEqual(png[25],6)  # canal alpha, pas de fond carré
        self.assertIn("Version: "+core.VERSION,(root/"packaging/control").read_text())
        self.assertIn("X-PigOSx-Version="+core.VERSION,(root/"packaging/pighub-central.desktop").read_text())
        self.assertIn("Icon=pighub-central",(root/"packaging/pighub-central.desktop").read_text())

    def test_patch(self):
        patched=patch_source(SAMPLE)
        self.assertIn("Versions et mises à jour",patched)
        self.assertEqual(patch_source(patched),patched)
        self.assertIn("self.refresh()",patched)
        with self.assertRaises(ValueError):patch_source("x=1")
    def test_system_icons(self):
        patched=patch_icons(SAMPLE)
        self.assertIn("/usr/share/icons/hicolor",patched)
        self.assertEqual(patch_icons(patched),patched)
        self.assertLess(patched.index("/usr/share/icons/hicolor"),patched.index("yield ASSETS"))
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/"256x256/apps/pigprofil.png"
            f.parent.mkdir(parents=True);f.write_bytes(b"test")
            self.assertEqual(core.system_icon("pigprofil",[Path(d)]),f)
            self.assertIsNone(core.system_icon("../pigprofil",[Path(d)]))
    def test_backup(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"pighub.py"
            p.write_text(SAMPLE)
            integrate(p)
            self.assertEqual(next(p.parent.glob("*.avant-central-*")).read_text(),SAMPLE)
            self.assertIn("Versions et mises à jour",p.read_text())
    def test_new_app_and_unknown_version(self):
        with tempfile.TemporaryDirectory() as d:
            home=Path(d)
            b=home/".local/bin";b.mkdir(parents=True)
            a=b/"pigfuture";a.write_text("#!/bin/sh\nexit 99");a.chmod(0o755)
            app=home/".local/share/applications";app.mkdir(parents=True)
            (app/"pigfuture.desktop").write_text(f"[Desktop Entry]\nType=Application\nName=pigFuture\nExec={a}\nVersion=1.0\n")
            local=discover(home,home/".local/share")
            with patch.object(core,"package_version",return_value=None):
                rows=core.inventory({"applications":[]},home,local)
                row=next(r for r in rows if r["id"]=="pigfuture")
                self.assertTrue(row["installed"])
                self.assertIsNone(row["version"])
                self.assertFalse(row["registered"])
                (app/"pigfuture.desktop").write_text(f"[Desktop Entry]\nType=Application\nName=pigFuture\nExec={a}\nX-PigOSx-Version=2.3.4\n")
                row=next(r for r in core.inventory({"applications":[]},home,discover(home,home/".local/share")) if r["id"]=="pigfuture")
                self.assertEqual(row["version"],"2.3.4")
    def test_static_version_never_executes(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"pigtest"
            p.write_text("VERSION='3.2.1'\nraise RuntimeError('must never execute')\n")
            self.assertEqual(core.static_version(p),"3.2.1")
            p.write_text("VERSION=get_version()")
            self.assertIsNone(core.static_version(p))
    def test_pilot_never_claimed_as_main_version(self):
        build={"package":"pighub-central","component":"pigHub Central","version":"0.1.0","channel":"pilot","date":"2026-12-27","publisher":"pigOSx","changelog":"Test"}
        data={"schema_version":1,"applications":[{"id":"pighub","name":"pigHub","description":"Test","builds":[build]}]}
        core.validate(data)
        with patch.object(core,"package_version",side_effect=lambda p:"0.1.0" if p=="pighub-central" else None):
            row=core.inventory(data,local={})[0]
            self.assertIsNone(row["version"])
            self.assertEqual(row["builds"][0]["installed_version"],"0.1.0")
        with self.assertRaises(ValueError):core.validate({"schema_version":1,"applications":data["applications"]*2})
if __name__=="__main__":unittest.main()
