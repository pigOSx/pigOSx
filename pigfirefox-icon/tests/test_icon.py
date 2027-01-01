import importlib.util
import pathlib
import tempfile
import unittest
import subprocess
import hashlib
from unittest.mock import patch

ROOT=pathlib.Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("icon_sync",ROOT/"sync.py")
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

class IconTests(unittest.TestCase):
    def test_existing_install_migration(self):
        with tempfile.TemporaryDirectory() as work:
            home=pathlib.Path(work)/"home"; home.mkdir()
            data=home/".local/share";state=home/".local/state/pigfirefox-icon"
            master=data/"icons/pigosx-pigfirefox-minimal.png"
            master.parent.mkdir(parents=True);master.write_bytes(b"old")
            aliases=data/"icons/pigOSx-Files-Clair/48x48/apps";aliases.mkdir(parents=True)
            (aliases/"firefox.png").symlink_to(master)
            (aliases/"pigFirefox.svg").write_bytes(b"old svg")
            (aliases/"pigCalendar.png").write_bytes(b"preserve")
            hub=data/"pigHub/app/signature04";hub.mkdir(parents=True)
            (hub/"pigfirefox.png").write_bytes(b"old hub")
            outside=pathlib.Path(work)/"outside";outside.mkdir();(outside/"firefox.png").write_bytes(b"do not touch")
            (data/"icons/pigOSx-link").symlink_to(outside,target_is_directory=True)
            png=(ROOT/"assets/pigfirefox.png").read_bytes()
            with patch.object(m.os,"getuid",return_value=home.stat().st_uid or 1000):
                changes=m.sync(home,data,state,png)
                self.assertEqual(master.read_bytes(),png)
                self.assertEqual((aliases/"firefox.png").read_bytes(),png)
                self.assertTrue((aliases/"firefox.png").is_symlink())
                self.assertIn(b"data:image/png;base64,",(aliases/"pigFirefox.svg").read_bytes())
                self.assertEqual((hub/"pigfirefox.png").read_bytes(),png)
                self.assertEqual((aliases/"pigCalendar.png").read_bytes(),b"preserve")
                self.assertEqual((outside/"firefox.png").read_bytes(),b"do not touch")
                self.assertEqual(m.sync(home,data,state,png),[])
            self.assertEqual(len(changes),3)
    def test_plain_firefox_untouched(self):
        with tempfile.TemporaryDirectory() as work:
            home=pathlib.Path(work)
            data=home/".local/share"
            with patch.object(m.os,"getuid",return_value=home.stat().st_uid or 1000):
                self.assertEqual(m.sync(home,data,home/".local/state/test",(ROOT/"assets/pigfirefox.png").read_bytes()),[])
            self.assertFalse((data/"icons").exists())
    def test_selection_persists_and_invalid_values_default(self):
        with tempfile.TemporaryDirectory() as work:
            home=pathlib.Path(work);data=home/".local/share";root=ROOT/"assets"
            self.assertEqual(m.selected_asset(home,data,root),root/"pigfirefox.png")
            with patch.object(m.os,"getuid",return_value=home.stat().st_uid or 1000):
                for value,filename in m.CHOICES.items():
                    m.select(home,data,value)
                    self.assertEqual(m.selection(home,data),value)
                    self.assertEqual(m.selected_asset(home,data,root),root/filename)
                    self.assertTrue((root/filename).is_file())
                with self.assertRaises(ValueError):m.select(home,data,"../../unsafe")
            (data/"pigFirefox/icon-choice").write_text("invalid")
            self.assertEqual(m.selection(home,data),"original")
    def test_reproducible_package(self):
        with tempfile.TemporaryDirectory() as work:
            work=pathlib.Path(work)
            for name in ("one","two"):subprocess.run(["sh",str(ROOT/"build-deb.sh"),str(work/name)],check=True)
            first=work/"one/pigfirefox-icon_1.1.1_all.deb"
            second=work/"two/pigfirefox-icon_1.1.1_all.deb"
            self.assertEqual(first.read_bytes(),second.read_bytes())
            self.assertEqual(subprocess.check_output(["dpkg-deb","-f",str(first),"Package"],text=True).strip(),"pigfirefox-icon")
            subprocess.run(["dpkg-deb","-e",str(first),str(work/"control")],check=True)
            subprocess.run(["sh","-n",str(work/"control/postinst")],check=True)
if __name__=="__main__":unittest.main()

