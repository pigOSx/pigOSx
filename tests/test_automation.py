import gzip
import hashlib
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
import build_packages
import build_apt_repo

class AutomationTests(unittest.TestCase):
    def test_only_pilot_admitted(self):
        rows=list(build_packages.recipes(ROOT))
        self.assertTrue(rows)
        self.assertEqual({row["channel"] for row in rows},{"pilot"})

    def test_no_stable_build(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(ValueError):
                build_packages.build(ROOT,Path(temp)/"build","stable")

    def test_signed_repo_layout_without_real_key(self):
        # Mock only GPG calls; this test verifies layout/checksums, not signatures.
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp)
            pkg=p/"pilot"
            pkg.mkdir()
            shutil.copyfile(ROOT/"pigprofil/pilot/pigprofil_0.1.1_all.deb",pkg/"pigprofil_0.1.1_all.deb")
            def fake_gpg(*args, **kwargs):
                if "--output" in args:
                    Path(args[args.index("--output")+1]).write_bytes(b"TEST SIGNATURE")
                if "--export" in args:
                    kwargs["stdout"].write(b"TEST PUBLIC KEY")
            with patch.object(build_apt_repo,"gpg",side_effect=fake_gpg):
                build_apt_repo.build(pkg,p/"output","A"*40,"pilot")
            dist=p/"output/dists/pilot"
            index=dist/"main/binary-amd64/Packages"
            self.assertEqual(gzip.decompress(index.with_suffix(".gz").read_bytes()),index.read_bytes())
            self.assertIn("Valid-Until:",(dist/"Release").read_text())
            for line in (dist/"Release").read_text().split("SHA256:\n")[1].splitlines():
                digest,size,relative=line.split()
                file=dist/relative
                self.assertEqual(hashlib.sha256(file.read_bytes()).hexdigest(),digest)
                self.assertEqual(file.stat().st_size,int(size))
            self.assertIn("Filename: pool/main/pigprofil/pigprofil_0.1.1_all.deb",index.read_text())
            self.assertTrue((dist/"InRelease").is_file())
            self.assertTrue((dist/"Release.gpg").is_file())

    def test_channel_mismatch(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(ValueError):
                build_apt_repo.build(Path(temp)/"pilot",Path(temp)/"out","A"*40,"stable")

if __name__=="__main__":
    unittest.main()
