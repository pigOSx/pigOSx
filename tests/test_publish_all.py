"""Offline tests for publication of all registered pilots."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import publish_pilot

class PublishAllTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.artifact=self.root/"artifacts"
        self.artifact.joinpath("pilot").mkdir(parents=True)
        self.artifact.joinpath("stable").mkdir()
        rows=[]
        for app, channel in [("pigtest","pilot"),("pigtheme","pilot"),("pigstable","stable")]:
            rows.append({"id":app,"source":app,"package":app,"channel":channel})
            control=self.root/app/"packaging"/"control"
            control.parent.mkdir(parents=True)
            control.write_text(f"Package: {app}\nVersion: 1.0\n")
            (self.artifact/channel/f"{app}_1.0_all.deb").write_bytes(app.encode())
        self.root.joinpath("packages.json").write_text(json.dumps({"schema_version":1,"packages":rows}))
        self.artifact.joinpath("pilot/unknown_1.0_all.deb").write_bytes(b"unknown")
        mocked=patch.object(publish_pilot,"field",side_effect=lambda p,key:p.name.split("_")[0 if key=="Package" else 1])
        mocked.start()
        self.addCleanup(mocked.stop)

    def test_all_registered_pilots_only(self):
        result=publish_pilot.publish_all(self.root,self.artifact)
        self.assertEqual({p.parent.parent.name for p in result},{"pigtest","pigtheme"})
        self.assertFalse(self.root.joinpath("pigstable/pilot").exists())
        self.assertFalse(self.root.joinpath("unknown").exists())
        for p in result:
            self.assertIn(hashlib.sha256(p.read_bytes()).hexdigest()+"  "+p.name,p.parent.joinpath("SHA256SUMS").read_text())

    def test_idempotent_and_immutable(self):
        initial=publish_pilot.publish_all(self.root,self.artifact)
        self.assertEqual(initial,publish_pilot.publish_all(self.root,self.artifact))
        initial[0].write_bytes(b"preserve me")
        with self.assertRaises(ValueError):
            publish_pilot.publish_all(self.root,self.artifact)
        self.assertEqual(initial[0].read_bytes(),b"preserve me")

    def test_missing_registered_artifact_fails(self):
        self.artifact.joinpath("pilot/pigtheme_1.0_all.deb").unlink()
        with self.assertRaises(ValueError):
            publish_pilot.publish_all(self.root,self.artifact)
