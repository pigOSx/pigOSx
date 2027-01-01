"""Fail before package builds when a registered catalogue entry is incomplete."""
import datetime
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
FIELDS = {"name", "component", "description", "publisher", "date", "changelog"}


def validate_metadata(path):
    try:
        meta = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(meta, dict) or set(meta) != FIELDS:
            raise ValueError("unexpected metadata fields")
        if any(not isinstance(value, str) or not value.strip() or len(value) > 2000
               for value in meta.values()):
            raise ValueError("invalid metadata value")
        datetime.date.fromisoformat(meta["date"])
    except (OSError, ValueError) as exc:
        raise ValueError(f"{path}: {exc}") from exc


class PackageMetadataTests(unittest.TestCase):
    def test_all_registered_packages_have_metadata(self):
        registry = json.loads((ROOT / "packages.json").read_text(encoding="utf-8"))
        for recipe in registry["packages"]:
            with self.subTest(package=recipe["package"]):
                validate_metadata(ROOT / recipe["source"] / "application.json")

    def test_missing_metadata_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, "application.json"):
                validate_metadata(Path(tmp) / "application.json")

    def test_incomplete_metadata_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "application.json"
            path.write_text('{"name":"pigTest"}', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "unexpected metadata fields"):
                validate_metadata(path)

    def test_invalid_date_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "application.json"
            data = {field: "pigTest" for field in FIELDS}
            data["date"] = "2027-02-30"
            path.write_text(json.dumps(data), encoding="utf-8")
            with self.assertRaises(ValueError):
                validate_metadata(path)


if __name__ == "__main__":
    unittest.main()
