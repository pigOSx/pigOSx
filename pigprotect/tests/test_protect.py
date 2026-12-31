import os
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
if __name__ == "__main__":
    unittest.main()
