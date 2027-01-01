import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
import icon_migrate as m

class AutoIcons(unittest.TestCase):
    def test_auto_migration_retry_and_idempotence(self):
        with tempfile.TemporaryDirectory() as d:
            h=Path(d); data=h/".local/share"; app=data/"pigHub/app/pighub.py"
            app.parent.mkdir(parents=True)
            app.write_text("def icon_candidates(r):\n    yield 'old'\n")
            script=ROOT/"install/pigHub-Icones-2.0.py"
            with patch.object(m.subprocess,"run",return_value=subprocess.CompletedProcess([],1)) as run:
                self.assertFalse(m.migrate_dynamic(h,data,script))
                self.assertEqual(run.call_count,1)
                self.assertFalse(m.migrate_dynamic(h,data,script))
                self.assertEqual(run.call_count,2)
            app.write_text("# pigHub Icones dynamiques 2.0")
            with patch.object(m.subprocess,"run") as run:
                self.assertFalse(m.migrate_dynamic(h,data,script))
                run.assert_not_called()
    def test_no_hub_or_link_is_safe(self):
        with tempfile.TemporaryDirectory() as d:
            h=Path(d); data=h/".local/share"; app=data/"pigHub/app/pighub.py"
            script=ROOT/"install/pigHub-Icones-2.0.py"
            with patch.object(m.subprocess,"run") as run:
                self.assertFalse(m.migrate_dynamic(h,data,script))
                app.parent.mkdir(parents=True)
                app.symlink_to(script)
                self.assertFalse(m.migrate_dynamic(h,data,script))
                run.assert_not_called()
    def test_local_patch_preserves_preferences_and_creates_backup(self):
        import importlib.util
        spec=importlib.util.spec_from_file_location("dynamic",ROOT/"install/pigHub-Icones-2.0.py")
        mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
        with tempfile.TemporaryDirectory() as d:
            h=Path(d);data=h/".local/share";app=data/"pigHub/app/pighub.py"
            app.parent.mkdir(parents=True)
            original="def icon_candidates(r):\n    yield 'old'\n"
            app.write_text(original)
            preference=h/".config/pigHub/preferences.json";preference.parent.mkdir(parents=True);preference.write_text('{"favorites":["pigmail"]}')
            state=h/".local/state/pigHub-Icones-2.0"
            with patch.multiple(mod,HOME=h,DATA=data,HUB=app,STATE=state), patch.object(mod,"stopped"):
                mod.install()
                self.assertIn(mod.MARK,app.read_text())
                self.assertEqual(preference.read_text(),'{"favorites":["pigmail"]}')
                self.assertEqual(len(list(state.glob("avant-*"))),1)
                mod.install()
                self.assertEqual(len(list(state.glob("avant-*"))),1)
                mod.rollback()
                self.assertEqual(app.read_text(),original)
    def test_installer_uses_versioned_package(self):
        # The full reconstruction is kept on the approved source branch.
        source=ROOT.parent/"piginstall/full/__main__.py"
        if source.exists():
            text=source.read_text()
            self.assertIn("astage('Icônes pigHub',sync_hub_icons)",text)
            self.assertIn("astage('Synchronisation GitHub signée',fleet_sync)",text)
            self.assertNotIn("astage('Icônes pigHub',lambda:runfile",text)
if __name__=="__main__":unittest.main()
