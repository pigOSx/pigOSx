import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
import sys
import os
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
import migrate

class TestMigration(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.home=Path(self.temp.name)
        self.data=self.home/".local/share";self.conf=self.home/".config";self.state=self.home/".local/state"
        self.desktop=self.home/"Bureau";self.desktop.mkdir()
    def tearDown(self):
        self.temp.cleanup()
    def write(self,path,txt):
        path.parent.mkdir(parents=True,exist_ok=True);path.write_text(txt)
    def run_migration(self):
        return migrate.migrate(self.home,self.data,self.conf,self.state,self.desktop,settings=False)
    def test_old_launchers_removed_and_saved(self):
        old=self.data/"applications/pigantivirus.desktop"
        self.write(old,"[Desktop Entry]\nName=pigAntivirus\nExec=pigantivirus\n")
        bin=self.home/".local/bin/pigantivirus"
        self.write(bin,"#!/bin/sh\nexec pigantivirus.py\n")
        self.write(self.desktop/"pigantivirus.desktop","Name=pigAntivirus\n")
        protect=self.data/"applications/pigprotect.desktop";self.write(protect,"Name=pigProtect\n")
        self.assertTrue(self.run_migration())
        self.assertFalse(old.exists());self.assertFalse(bin.exists())
        self.assertFalse((self.desktop/"pigantivirus.desktop").exists())
        self.assertTrue(protect.exists())
        self.assertTrue(list(self.state.rglob("pigantivirus.desktop")))
    def test_history_and_favorite_preserved(self):
        old=self.conf/"pigAntivirus/fictional-history.json"
        self.write(old,'{"faux": 3}')
        pref=self.conf/"pigHub/preferences.json"
        self.write(pref,json.dumps({"favorites":["pigmail","desktop:pigantivirus.desktop","pigantivirus","pigprotect"],"hidden":["pigbackup"],"custom":[]}))
        self.run_migration()
        new=self.conf/"pigAnticons/fictional-history.json"
        self.assertEqual(json.loads(new.read_text()),{"faux":3})
        self.assertTrue(old.exists())
        self.assertEqual(json.loads(pref.read_text())["favorites"],["pigmail","desktop:piganticons.desktop","piganticons","pigprotect"])
        new.write_text('{"faux": 5}')
        self.run_migration()
        self.assertEqual(json.loads(new.read_text()),{"faux":5})
    def test_unrelated_file_not_removed(self):
        old=self.home/".local/bin/pigantivirus";self.write(old,"unrelated")
        self.run_migration();self.assertTrue(old.exists())
    def test_symlink_not_modified(self):
        target=self.home/"keep";target.write_text("pigantivirus")
        old=self.home/".local/bin/pigantivirus";old.parent.mkdir(parents=True);old.symlink_to(target)
        self.run_migration()
        self.assertTrue(old.is_symlink());self.assertTrue(target.exists())
    def test_fresh_no_action(self):
        self.assertEqual(self.run_migration(),[])
    def test_new_app_is_not_old_name(self):
        source=Path(__file__).resolve().parents[1]/"src/piganticons.py"
        txt=source.read_text()
        self.assertIn('TITLE="pigAnticons 1.2.2"',txt)
        self.assertIn("Bureau des conneries · Pour la sécurité informatique : pigProtect",txt)
        self.assertNotIn("pigAntivirus",txt)

if __name__=="__main__":unittest.main()
