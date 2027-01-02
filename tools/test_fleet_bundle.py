import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from build_fleet_bundle import build, dependencies, TIMER, POSTINST, SYNC

def fake_deb(stable, name, version="1.0.0"):
    with tempfile.TemporaryDirectory() as work:
        root=Path(work)
        (root/"DEBIAN").mkdir()
        (root/"DEBIAN/control").write_text(f"Package: {name}\nVersion: {version}\nArchitecture: all\nMaintainer: Test <test@example.invalid>\nDescription: Test\n")
        target=stable/f"{name}_{version}_all.deb"
        subprocess.run(["dpkg-deb","--root-owner-group","--build",str(root),str(target)],check=True,stdout=subprocess.DEVNULL)
        return target

class Fleet(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.root=Path(self.temp.name)
        self.stable=self.root/"stable"
        self.stable.mkdir()
    def tearDown(self):
        self.temp.cleanup()
    def test_new_app_is_dependency(self):
        fake_deb(self.stable,"pigold","1.2.3")
        one=build(self.stable,self.root/"out","1.0.0")
        fake_deb(self.stable,"pignew","2.0.0")
        two=build(self.stable,self.root/"out","1.0.1")
        def dep(p):
            return subprocess.check_output(["dpkg-deb","-f",str(p),"Depends"],text=True)
        self.assertNotIn("pignew",dep(one))
        self.assertIn("pignew (>= 2.0.0)",dep(two))
        self.assertIn("pigold (>= 1.2.3)",dep(two))
    def test_office_defaults_only_when_package_stable(self):
        import json
        fake_deb(self.stable,"pigold")
        first=build(self.stable,self.root/"out","1.0.0")
        fake_deb(self.stable,"pigpdf","1.3.0")
        fake_deb(self.stable,"pigexcel","0.1.0")
        second=build(self.stable,self.root/"out","1.0.1")
        for pkg, expected in ((first,["pigword"]), (second,["pigword","pigexcel","pigpdf"])):
            folder=self.root/pkg.stem
            subprocess.run(["dpkg-deb","-x",str(pkg),str(folder)],check=True)
            self.assertEqual(json.loads((folder/"usr/lib/pigosx-suite/office-apps.json").read_text()),expected)
            self.assertTrue((folder/"usr/lib/systemd/user/timers.target.wants/pigosx-office-defaults.timer").is_symlink())
    def test_startup_and_regular_updates(self):
        self.assertIn("OnBootSec=2min",TIMER)
        self.assertIn("OnCalendar=*-*-* *:00/30:00",TIMER)
        self.assertIn("try-restart pigosx-suite-sync.timer",POSTINST)
    def test_signed_fleet_refresh_isolated(self):
        update=[line for line in SYNC.splitlines() if line.startswith("/usr/bin/apt-get") and line.endswith(" update")]
        self.assertEqual(len(update),1)
        self.assertIn("Dir::Etc::sourcelist=/etc/apt/sources.list.d/pigosx.sources",update[0])
        self.assertIn("Dir::Etc::sourceparts=-",update[0])
        self.assertIn("APT::Get::List-Cleanup=0",update[0])
        self.assertIn("APT::Update::Error-Mode=any",update[0])
        self.assertNotIn("--allow-unauthenticated",SYNC)
        self.assertIn("--no-remove --no-install-recommends -y install pigosx-suite",SYNC)
        subprocess.run(["sh","-n"],input=SYNC,text=True,check=True)
    def test_no_pilot(self):
        pilot=self.root/"pilot";pilot.mkdir()
        fake_deb(pilot,"pigdemo")
        with self.assertRaises(ValueError):
            dependencies(pilot)
    def test_empty(self):
        with self.assertRaises(ValueError):
            dependencies(self.stable)
    def test_reject_duplicate(self):
        fake_deb(self.stable,"pigold")
        fake_deb(self.stable,"pigold","2.0")
        with self.assertRaises(ValueError):
            dependencies(self.stable)
    def test_no_overwrites(self):
        fake_deb(self.stable,"pigold")
        build(self.stable,self.root/"out","1.0.0")
        with self.assertRaises(ValueError):
            build(self.stable,self.root/"out","1.0.0")
    def test_reproducible(self):
        fake_deb(self.stable,"pigold")
        a=build(self.stable,self.root/"one","1.0.0")
        b=build(self.stable,self.root/"two","1.0.0")
        self.assertEqual(a.read_bytes(),b.read_bytes())

if __name__ == "__main__":
    unittest.main()
