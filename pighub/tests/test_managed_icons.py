import json
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
import managed_icons as m

def entry(name,icon,cmd=None):
    return f"[Desktop Entry]\nType=Application\nName={name}\nExec={cmd or name.lower()} %U\nIcon={icon}\nActions=Other;\n[Desktop Action Other]\nName=Other\nExec=unchanged\nIcon=unchanged\n".encode()

class ManagedIcons(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.home=self.root/"home";self.home.mkdir()
        self.data=self.home/".local/share";self.local=self.data/"applications";self.local.mkdir(parents=True)
        self.desktop=self.home/"Bureau";self.desktop.mkdir()
        self.state=self.home/".local/state/icons";self.system=self.root/"usr/share";self.bank=self.system/"pighub-central/icon-bank";self.bank.mkdir(parents=True)
        self.apps=self.system/"applications";self.apps.mkdir()
        self.png=m.PNG+b"new"
    def put(self,p,data):
        p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data);return p
    def plan(self):return m.plan(self.home,self.data,self.desktop,self.bank,self.system)
    def test_salon_stale_launchers_and_hub(self):
        coucou=self.put(self.bank/"pigcoucou.png",self.png)
        ant=self.put(self.system/"pixmaps/piganticons.png",m.PNG+b"commissaire")
        logo=self.put(self.system/"pighub-central/pighub.png",m.PNG+b"hub")
        archa=self.put(self.bank/"pigarchive.png",m.PNG+b"archive")
        original=entry("pigCoucou","/old/cuckoo.png","/home/jean/.local/bin/pigcoucou")
        c=self.put(self.local/"pigcoucou.desktop",original)
        a=self.put(self.desktop/"piganticons.desktop",entry("pigAnticons","old"))
        h=self.put(self.local/"pighub-central.desktop",entry("Versions et mises à jour","/old/pighub-signature-four.svg","/usr/bin/pighub-central"))
        ar=self.put(self.desktop/"pigarchive.desktop",entry("pigArchive","old"))
        hub=self.put(self.data/"pigHub/app/pighub.py",b"# pigHub Icones dynamiques 2.0")
        old=self.put(hub.parent/"assets/pigcoucou.png",m.PNG+b"old")
        theme=self.put(self.home/".icons/pigOSx-Integral-11/scalable/application/pigcoucou.svg",b"ignored")
        theme2=self.put(self.home/".icons/pigOSx-Integral-11/scalable/applications/pigcoucou.svg",b"old")
        foreign=self.put(self.home/".icons/Custom/scalable/apps/pigcoucou.svg",b"custom")
        changes=self.plan()
        self.assertIn(b"Icon="+str(coucou).encode(),changes[c]);self.assertIn(b"Exec=/home/jean/.local/bin/pigcoucou %U",changes[c])
        self.assertIn(b"Icon=unchanged",changes[c])
        self.assertIn(b"Icon="+str(ant).encode(),changes[a])
        self.assertIn(b"Icon="+str(logo).encode(),changes[h])
        self.assertIn(b"Icon="+str(archa).encode(),changes[ar])
        self.assertEqual(changes[old],self.png);self.assertEqual(changes[hub.parent/"signature04/pigcoucou.png"],self.png)
        self.assertIn(b"base64,",changes[theme2]);self.assertNotIn(theme,changes);self.assertNotIn(foreign,changes)
        backup=m.apply(self.home,self.state,changes)
        self.assertTrue((backup/"journal.json").is_file())
        self.assertIn(original,[p.read_bytes() for p in backup.glob("*.bak")])
        self.assertEqual(self.plan(),{})
    def test_new_package_icon_takes_priority(self):
        self.put(self.bank/"pigprofil.png",self.png)
        actual=self.put(self.system/"icons/hicolor/256x256/apps/pigprofil.png",m.PNG+b"new package")
        self.put(self.apps/"pigprofil.desktop",entry("pigProfil","pigprofil"))
        p=self.put(self.local/"pigprofil.desktop",entry("pigProfil","old"))
        self.assertIn(str(actual).encode(),self.plan()[p])
        future=self.put(self.system/"pixmaps/pigfuture.png",self.png)
        self.put(self.apps/"pigfuture.desktop",entry("pigFuture",str(future)))
        p2=self.put(self.desktop/"pigfuture.desktop",entry("pigFuture","old"))
        self.assertIn(str(future).encode(),self.plan()[p2])
    def test_symlink_and_non_pig_untouched(self):
        self.put(self.bank/"pigcoucou.png",self.png)
        foreign=self.put(self.local/"foreign.desktop",entry("foreign","old"))
        p=self.local/"pigcoucou.desktop";p.symlink_to(foreign)
        self.assertNotIn(p,self.plan());self.assertNotIn(foreign,self.plan())
        self.assertEqual(foreign.read_bytes(),entry("foreign","old"))
    def test_nemo_and_firefox(self):
        nemo=self.put(self.bank/"nemo.png",self.png)
        self.put(self.apps/"nemo.desktop",entry("Nemo","folder","/usr/bin/nemo"))
        self.put(self.system/"pigfirefox-icon/pigfirefox.png",self.png)
        ff=self.put(self.apps/"firefox.desktop",entry("Firefox","firefox","/usr/bin/firefox"))
        plan=self.plan();self.assertIn(str(nemo).encode(),plan[self.local/"nemo.desktop"])
        self.assertNotIn(self.local/ff.name,plan)
        (self.data/"pigFirefox").mkdir()
        self.assertIn(self.local/ff.name,self.plan())
    def test_firefox_validated_choice_is_not_overwritten(self):
        default=self.put(self.system/"pigfirefox-icon/pigfirefox.png",m.PNG+b"default")
        selected=self.put(self.system/"pigfirefox-icon/royal-pink.png",m.PNG+b"pink")
        self.put(self.data/"pigFirefox/icon-choice",b"royal-pink\n")
        target=self.put(self.local/"pigfirefox.desktop",entry("pigFirefox","old","/usr/bin/firefox"))
        changes=self.plan()
        self.assertIn(str(selected).encode(),changes[target])
        m.apply(self.home,self.state,changes)
        self.assertEqual(self.plan(),{})
        self.put(self.data/"pigFirefox/icon-choice",b"../outside")
        self.assertIn(str(default).encode(),self.plan()[target])
    def test_bank_provenance(self):
        b=json.loads((Path(__file__).resolve().parents[1]/"assets/icon-bank.json").read_text())
        self.assertIn("pigcoucou.png",b);self.assertIn("pigarchive.png",b);self.assertNotIn("piganticons.png",b)
        self.assertGreaterEqual(len(b),17)
if __name__=="__main__":unittest.main()
