import copy
import importlib.util
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("validate_catalogue", ROOT / "tools/validate_catalogue.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

class CatalogueTest(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / "catalogue.json").read_text(encoding="utf-8"))

    def test_valid(self):
        self.assertEqual(module.validate(self.data), len(self.data["applications"]))

    def test_duplicate(self):
        self.data["applications"].append(copy.deepcopy(self.data["applications"][0]))
        with self.assertRaises(ValueError):
            module.validate(self.data)

    def test_no_premature_publication(self):
        self.data["applications"][0]["stable"] = {"url": "https://example.invalid/unsafe"}
        with self.assertRaises(ValueError):
            module.validate(self.data)

    def test_invalid_channel(self):
        self.data["channel"] = "experimental"
        with self.assertRaises(ValueError):
            module.validate(self.data)

    def test_unknown_field(self):
        self.data["applications"][0]["installer"] = "unexpected"
        with self.assertRaises(ValueError):
            module.validate(self.data)

if __name__ == "__main__":
    unittest.main()
