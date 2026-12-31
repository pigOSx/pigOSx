import os
import datetime as dt
import json
import pathlib
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import app

CLEAN = "Scanned files: 12\nInfected files: 0\n"
class TestProtect(unittest.TestCase):
    def test_clean(self):
        self.assertEqual(app.summarize(0, CLEAN).state, "success")
    def test_alert(self):
        self.assertEqual(app.summarize(1, CLEAN.replace("files: 0","files: 1")).state, "danger")
    def test_errors(self):
        self.assertEqual(app.summarize(0, CLEAN+"Total errors: 2\n").state, "warning")
    def test_empty(self):
        self.assertEqual(app.summarize(0, CLEAN.replace("12","0")).state, "warning")
    def test_no_summary(self):
        self.assertEqual(app.summarize(0, "").state, "warning")
    def test_engine_failure(self):
        self.assertEqual(app.summarize(2, CLEAN).state, "warning")
    def test_cancel(self):
        self.assertEqual(app.summarize(0, CLEAN, True).state, "warning")
    def test_permissions(self):
        self.assertEqual(app.summarize(0, CLEAN+"Permission denied").state, "warning")
    def test_target(self):
        with tempfile.TemporaryDirectory() as d:
            f = pathlib.Path(d)/"-test name"
            f.touch()
            cmd = app.scan_command(f)
            self.assertEqual(cmd[-1], str(f))
            self.assertNotIn("--remove",cmd)
            self.assertIn("--fail-if-cvd-older-than=7",cmd)
            link = pathlib.Path(d)/"link"
            link.symlink_to(f)
            with self.assertRaises(ValueError):
                app.scan_command(link)
    def test_cancel_before_start(self):
        with tempfile.TemporaryDirectory() as d:
            run = app.Runner()
            run.cancel()
            self.assertEqual(run.run(d, lambda x: None).state,"warning")
    def test_real_subprocess_protocol(self):
        with tempfile.TemporaryDirectory() as d:
            script=pathlib.Path(d)/"scanner"
            script.write_text("#!/bin/sh\nprintf 'Scanned files: 1\\nInfected files: 0\\n'\n")
            script.chmod(0o755)
            with patch.object(app, "scan_command", lambda target: [str(script)]):
                self.assertEqual(app.Runner().run(d, lambda x: None).state,"success")
    def test_machine_mounts(self):
        data={"filesystems":[
            {"target":"/","fstype":"ext4","source":"/dev/nvme0n1p2"},
            {"target":"/home","fstype":"ext4","source":"/dev/nvme1n1p1"},
            {"target":"/boot/efi","fstype":"vfat","source":"/dev/nvme0n1p1"},
            {"target":"/mnt/remote","fstype":"nfs","source":"host:/share"},
            {"target":"/proc","fstype":"proc","source":"proc"},
            {"target":"/run","fstype":"tmpfs","source":"tmpfs"},
            {"target":"/media/local","fstype":"exfat","source":"/dev/sdb1"}]}
        self.assertEqual(app.local_mount_targets(data),["/","/home","/boot/efi","/media/local"])
        with patch.object(app,"command_text",return_value=(0,json.dumps(data))):
            plan=app.machine_plan()
            self.assertTrue(plan.machine)
            self.assertIn("/",plan.targets)
            self.assertNotIn("/mnt/remote",plan.targets)

    def test_machine_scan_command(self):
        cmd=app.scan_command(["/",str(pathlib.Path.home())])
        self.assertIn("/",cmd)
        self.assertIn("--cross-fs=no",cmd)
        self.assertIn("--exclude-dir=^/(proc|sys|dev|run)(/|$)",cmd)
        self.assertNotIn("--remove",cmd)
        self.assertNotIn("sudo",cmd)
        with self.assertRaises(ValueError):
            app.scan_command("/proc")
        with self.assertRaises(ValueError):
            app.scan_command([])

    def test_quick_target_subset(self):
        with tempfile.TemporaryDirectory() as d:
            home=pathlib.Path(d)
            dl=home/"Downloads";dl.mkdir()
            desktop=home/"Desktop";desktop.mkdir()
            with patch.object(app.pathlib.Path,"home",return_value=home), \
                    patch.object(app,"default_downloads",return_value=str(dl)), \
                    patch.object(app,"user_dir",return_value=str(desktop)):
                plan=app.quick_plan()
            self.assertEqual(plan.targets,[str(dl),str(desktop)])
            self.assertFalse(plan.machine)

    def test_db_status_no_signature(self):
        with patch.object(app,"command_text",side_effect=[(0,"ClamAV 1.5.0"),(0,"active"),(0,"active")]):
            status=app.engine_status()
        self.assertFalse(status["db_ready"])
        self.assertTrue(status["fresh"])

    def test_db_status_recent(self):
        stamp=dt.datetime.now().strftime("%a %b %d %H:%M:%S %Y")
        with patch.object(app,"command_text",side_effect=[(0,"ClamAV 1.5.0/12345/"+stamp),(0,"active"),(0,"active")]):
            status=app.engine_status()
        self.assertTrue(status["db_ready"])

    def test_db_status_stale(self):
        stamp=(dt.datetime.now()-dt.timedelta(days=9)).strftime("%a %b %d %H:%M:%S %Y")
        with patch.object(app,"command_text",side_effect=[(0,"ClamAV 1.5.0/12345/"+stamp),(0,"active"),(0,"active")]):
            status=app.engine_status()
        self.assertFalse(status["db_ready"])

    def test_history_private(self):
        with tempfile.TemporaryDirectory() as d:
            with patch.dict(os.environ,{"XDG_STATE_HOME":d}):
                app.add_history("Analyse machine",app.summarize(0,CLEAN),3)
                rows=app.read_history()
                self.assertEqual(rows[0]["files"],12)
                self.assertEqual(rows[0]["state"],"success")
                self.assertEqual((pathlib.Path(d)/"pigprotect/history.json").stat().st_mode & 0o777,0o600)

if __name__ == "__main__":
    unittest.main()
