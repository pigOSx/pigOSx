import ast
import hashlib
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
DEB=ROOT/"pigcalendar_0.2.1_all.deb"

class Release(unittest.TestCase):
    def test_exact_package(self):
        self.assertEqual(hashlib.sha256(DEB.read_bytes()).hexdigest(),"574317ab6eb40ec966bdc621e044c913206705fe77ca9bcba0e347b864c083b5")
        for key,value in (("Package","pigcalendar"),("Version","0.2.1"),("Architecture","all")):
            self.assertEqual(subprocess.check_output(["dpkg-deb","-f",str(DEB),key],text=True).strip(),value)
    def test_source_and_entry_points(self):
        with tempfile.TemporaryDirectory() as work:
            root=Path(work)
            subprocess.run(["dpkg-deb","-R",str(DEB),str(root)],check=True)
            self.assertTrue((root/"usr/bin/pigcalendar").is_file())
            self.assertTrue((root/"usr/share/applications/pigcalendar.desktop").is_file())
            for p in root.rglob("*.py"):
                ast.parse(p.read_bytes(),filename=str(p))
            for script in ("postinst","preinst","prerm","postrm"):
                p=root/"DEBIAN"/script
                if p.exists(): subprocess.run(["sh","-n",str(p)],check=True)
            for p in root.rglob("*"):
                self.assertFalse(p.is_symlink(),str(p))
    def test_build(self):
        with tempfile.TemporaryDirectory() as work:
            subprocess.run(["sh",str(ROOT/"build-deb.sh"),work],check=True)
            self.assertEqual((Path(work)/DEB.name).read_bytes(),DEB.read_bytes())

if __name__=="__main__":
    unittest.main()
