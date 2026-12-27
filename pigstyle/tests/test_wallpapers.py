import os,sys, tempfile, shutil, unittest
from pathlib import Path
from gi.repository import Gio,GLib
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
import pigwallpapers as m
BASE=Path(__file__).resolve().parents[1]
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        m.HOME=Path(self.tmp.name)
        m.ROOT=m.HOME/"wallpapers"/"pack"
        m.PREF=m.HOME/"config"/"wallpapers.json"
        m.BACKUP=m.HOME/"backups"
        m.ROOT.mkdir(parents=True)
        for n in m.NAMES:shutil.copyfile(BASE/"wallpapers"/(n+".jpg"),m.ROOT/(n+".jpg"))
        self.bg=m.settings(m.SCHEMA)
        for key in ("picture-uri","picture-uri-list","picture-options","slideshow-enabled"):self.bg.reset(key)
        m.settings(m.SLIDE).reset("slideshow-enabled")
    def tearDown(self):self.tmp.cleanup()
    def test_map(self):
        for mode,expected in (("Signature","Glass"),("Midnight","Midnight"),("Pearl","Pearl"),("Reveillon","Fusion"),("Noel","Pearl")):
            self.assertEqual(m.wallpaper(mode, "prefer-light" if mode=="Noel" else "default").stem,expected)
        f=m.ROOT.parent/"Noel.jpg";f.write_bytes(b"old");self.assertEqual(m.wallpaper("Noel"),f)
        self.assertEqual(m.wallpaper("future","prefer-dark").stem,"Midnight")
        self.assertEqual(m.wallpaper("future","prefer-light").stem,"Pearl")
        self.assertIsNone(m.wallpaper(None))
    def test_single(self):
        m.apply("Signature")
        self.assertEqual(self.bg.get_string("picture-uri"),(m.ROOT/"Glass.jpg").as_uri())
        self.assertEqual(self.bg.get_string("picture-options"),"zoom")
        self.assertFalse(m.settings(m.SLIDE).get_boolean("slideshow-enabled"))
        self.assertFalse(m.plan("Signature"))
        self.assertTrue(list(m.BACKUP.glob("*.json")))
    def test_multi(self):
        v=GLib.Variant("aa{sv}",[
           {"connector":GLib.Variant("s","eDP-1"),"picture-uri":GLib.Variant("s","file:///old"),"picture-options":GLib.Variant("s","none"),"slideshow":GLib.Variant("b",True)},
           {"connector":GLib.Variant("s","HDMI-1"),"picture-uri":GLib.Variant("s","file:///other"),"custom":GLib.Variant("i",17)}])
        self.assertTrue(self.bg.set_value("picture-uri-list",v))
        m.apply("Midnight")
        result=self.bg.get_value("picture-uri-list").unpack()
        self.assertEqual(len(result),2)
        for i in result:self.assertEqual(i["picture-uri"],(m.ROOT/"Midnight.jpg").as_uri())
        self.assertEqual(result[0]["connector"],"eDP-1")
        self.assertEqual(result[1]["connector"],"HDMI-1")
        self.assertEqual(result[1]["custom"],17)
        self.assertFalse(result[0]["slideshow"])
        self.assertEqual(result[0]["picture-options"],"zoom")
        self.assertFalse(m.plan("Midnight"))
    def test_selection(self):
        m.select("Fusion","Signature","default")
        self.assertEqual(m.wallpaper("Pearl").stem,"Fusion")
        m.select("off","Signature","default");self.assertIsNone(m.wallpaper("Pearl"))
        self.assertEqual(self.bg.get_string("picture-uri"),(m.ROOT/"Fusion.jpg").as_uri())
        m.select("auto","Pearl","prefer-light")
        self.assertEqual(self.bg.get_string("picture-uri"),(m.ROOT/"Pearl.jpg").as_uri())
if __name__=="__main__":unittest.main(verbosity=2)
