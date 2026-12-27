from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import os,sys,json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
import core,integration

class FileTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        (self.root/"Photos").mkdir();(self.root/"café.jpg").write_bytes(b"not an image")
        (self.root/"notes.txt").write_text("notes");(self.root/".hidden.txt").write_text("hidden")

    def test_listing_filter_search(self):
        rows,total=core.scan(self.root)
        self.assertEqual(total,3);self.assertEqual(rows[0].name,"Photos")
        self.assertEqual([x.name for x in core.scan(self.root,True,filter_spec=("Images",[(1,"image/*")]))[0]],["Photos","café.jpg"])
        self.assertEqual([x.name for x in core.scan(self.root,query="CAFÉ")[0]],["café.jpg"])
        self.assertEqual([x.name for x in core.scan(self.root,only_dirs=True)[0]],["Photos"])
        self.assertEqual(len(core.scan(self.root,True)[0]),4)

    def test_uri_and_multi_select(self):
        self.assertTrue(core.as_uri(self.root/"café.jpg").endswith("caf%C3%A9.jpg"))
        self.assertEqual(len(core.check_open([self.root/"café.jpg",self.root/"notes.txt"],multiple=True)),2)
        with self.assertRaises(ValueError):core.check_open([self.root/"Photos"])
        with self.assertRaises(ValueError):core.check_open([self.root/"café.jpg",self.root/"notes.txt"])
        self.assertEqual(core.check_open([self.root/"Photos"],directory=True),[(self.root/"Photos").as_uri()])
        self.assertEqual(core.byte_path(list(os.fsencode(self.root)+b"\0")),self.root)

    def test_save_target_no_mutation(self):
        p=core.save_target(self.root,"test.txt")
        self.assertFalse(p.exists())
        for s in ("","../test","a/b","..","\x00"):
            with self.assertRaises(ValueError):core.save_target(self.root,s)
        self.assertEqual(core.save_target(self.root,"notes.txt").read_text(),"notes")
        targets=core.save_multiple(self.root,["notes.txt","notes.txt","new.txt"])
        self.assertEqual([p.name for p in targets],["notes (1).txt","notes (2).txt","new.txt"])
        self.assertEqual((self.root/"notes.txt").read_text(),"notes")
        self.assertEqual(core.byte_name(b"notes.txt\0"),"notes.txt")
        self.assertEqual(core.byte_name(b"./notes.txt\0"),"")

    def test_preferences_and_symlinks(self):
        with patch.dict(os.environ,{"XDG_CONFIG_HOME":str(self.root)}):
            prefs=core.load_preferences();prefs["view"]="details";prefs["favorites"]=[str(self.root/"Photos")]
            core.save_preferences(prefs);self.assertEqual(core.load_preferences(),prefs)
            core.cfg().joinpath("preferences.json").write_text('{"view":"bad"}')
            self.assertEqual(core.load_preferences()["view"],"grid")
            p=self.root/"link";p.symlink_to(self.root/"notes.txt")
            with self.assertRaises(OSError):core.atomic(p,b"modified")

    def test_portal_configuration_preserves_other_backends(self):
        original="[preferred]\ndefault=xapp;gtk;\norg.freedesktop.impl.portal.ScreenCast=xapp;\norg.freedesktop.impl.portal.FileChooser=gtk;\n"
        new=integration.update_config(original).decode()
        self.assertIn("default=xapp;gtk;",new);self.assertIn("org.freedesktop.impl.portal.ScreenCast=xapp;",new)
        self.assertIn("org.freedesktop.impl.portal.FileChooser=pigfiledialog;gtk;",new)

    def test_effective_portal_priority_and_restore(self):
        conf=self.root/"config";data=self.root/"system"
        with patch.dict(os.environ,{"XDG_CONFIG_HOME":str(conf),"XDG_CONFIG_DIRS":str(data),"XDG_CURRENT_DESKTOP":"X-Cinnamon"}):
            sysfile=data/"xdg-desktop-portal/x-cinnamon-portals.conf";sysfile.parent.mkdir(parents=True)
            sysfile.write_text("[preferred]\ndefault=xapp;gtk;\n")
            self.assertEqual(integration.effective_conf(),sysfile)
            target=integration.target_conf();self.assertEqual(target,conf/"xdg-desktop-portal/x-cinnamon-portals.conf")
            new=integration.update_config(sysfile.read_text())
            state=integration.snapshot(target,new);core.atomic(target,new)
            self.assertEqual(integration.effective_conf(),target)
            integration.restore(state);self.assertFalse(target.exists());self.assertEqual(sysfile.read_text(),"[preferred]\ndefault=xapp;gtk;\n")

if __name__=="__main__":unittest.main()
