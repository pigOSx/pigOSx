import json
import tempfile
import unittest
from pathlib import Path
from install_dictionary import merge, apply, URL, PREF

class DictionaryTests(unittest.TestCase):
    def test_default_and_idempotence(self):
        data = merge({})
        self.assertEqual(data["policies"]["Extensions"]["Install"], [URL])
        self.assertEqual(data["policies"]["Preferences"][PREF], {"Value": "fr", "Status": "default"})
        self.assertEqual(merge(data), data)

    def test_preserve_preferences_and_extensions(self):
        data = {"policies": {"DisableTelemetry": True, "Extensions": {"Install": ["other"]}, "Preferences": {PREF: "en-US"}}}
        result = merge(data)
        self.assertEqual(result["policies"]["Preferences"][PREF], "en-US")
        self.assertEqual(result["policies"]["Extensions"]["Install"], ["other", URL])
        self.assertTrue(result["policies"]["DisableTelemetry"])
        self.assertEqual(data["policies"]["Extensions"]["Install"], ["other"])

    def test_conflict(self):
        with self.assertRaises(ValueError):
            merge({"policies": {"ExtensionSettings": {"*": {"installation_mode": "blocked"}}}})

    def test_file_backed_up(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "policies.json"
            original = b'{"policies":{"DisableTelemetry":true}}'
            path.write_bytes(original)
            self.assertTrue(apply(path))
            self.assertFalse(apply(path))
            self.assertEqual(next(Path(root).glob("*.bak")).read_bytes(), original)
            self.assertTrue(json.loads(path.read_text())["policies"]["DisableTelemetry"])

    def test_invalid_file_unchanged(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "policies.json"
            path.write_text("invalid")
            with self.assertRaises(ValueError):
                apply(path)
            self.assertEqual(path.read_text(), "invalid")

if __name__ == "__main__":
    unittest.main()
