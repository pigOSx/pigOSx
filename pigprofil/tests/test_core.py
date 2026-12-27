import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import subprocess
import json

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))
import core

class ProfileTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.path = self.root / "pigosx/profile.json"

    def test_profiles_unique(self):
        self.assertEqual(len(core.PROFILES), len(core.BY_ID))
        self.assertEqual(len(core.PROFILES), 12)
        for p in core.PROFILES:
            self.assertIn("pigUpdate", p.applications)
            self.assertIn("pigRepair", p.applications)
            self.assertIn("pigHub", p.applications)

    def test_missing(self):
        self.assertIsNone(core.read_profile(self.path))

    def test_save_reload_and_change(self):
        core.save_profile("commerce", self.path)
        self.assertEqual(core.read_profile(self.path).id, "commerce")
        core.save_profile("liberal", self.path)
        self.assertEqual(core.read_profile(self.path).id, "liberal")
        self.assertEqual(self.path.stat().st_mode & 0o777, 0o600)
        self.assertEqual(json.loads(self.path.read_text()), {"schema_version":1,"profile":"liberal"})

    def test_local_only(self):
        with patch.dict(os.environ, {"XDG_CONFIG_HOME":str(self.root)}):
            self.assertEqual(core.profile_path(), self.path)
            core.save_profile("confidentiel")
            self.assertEqual(core.read_profile().id, "confidentiel")

    def test_unknown_profile_no_write(self):
        with self.assertRaises(ValueError):
            core.save_profile("invalid", self.path)
        self.assertFalse(self.path.exists())

    def test_invalid_json(self):
        self.path.parent.mkdir()
        self.path.write_text("invalid")
        with self.assertRaises(ValueError):
            core.read_profile(self.path)

    def test_symlink_rejected(self):
        target = self.root / "other.json"
        target.write_text("keep")
        self.path.parent.mkdir()
        self.path.symlink_to(target)
        with self.assertRaises(ValueError):
            core.save_profile("commerce", self.path)
        self.assertEqual(target.read_text(), "keep")

    def test_detected_does_not_execute(self):
        with patch("core.shutil.which", return_value="/usr/bin/pigmail") as which:
            self.assertTrue(core.detected("pigMail"))
            which.assert_called_once_with("pigmail")

    def test_cli_change_and_first_run_skip(self):
        env = dict(os.environ, XDG_CONFIG_HOME=str(self.root))
        cmd = [sys.executable, str(SRC / "pigprofil.py")]
        subprocess.run(cmd + ["--set-profile", "general"], env=env, check=True, capture_output=True)
        subprocess.run(cmd + ["--set-profile", "education"], env=env, check=True, capture_output=True)
        result = subprocess.run(cmd + ["--show-profile"], env=env, check=True, text=True, capture_output=True)
        self.assertEqual(result.stdout.strip(), "education")
        subprocess.run(cmd + ["--first-run"], env=env, check=True, capture_output=True)
        self.assertEqual(core.read_profile(self.path).id,"education")

if __name__ == "__main__":
    unittest.main()
