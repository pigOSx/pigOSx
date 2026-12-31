import hashlib
import pathlib
import subprocess
import tempfile
import unittest

ROOT=pathlib.Path(__file__).resolve().parents[1]
DEB="pigboot_1.0.0_all.deb"
THEME="usr/share/plymouth/themes/pigosx-signature06"

class BuildTest(unittest.TestCase):
    def test_build_reproducibility_and_exact_artwork(self):
        with tempfile.TemporaryDirectory() as work:
            work=pathlib.Path(work)
            for name in ("first","second"):
                subprocess.run(["sh",str(ROOT/"build-deb.sh"),str(work/name)],check=True)
            a=work/"first"/DEB
            b=work/"second"/DEB
            self.assertEqual(a.read_bytes(),b.read_bytes())
            extracted=work/"files"
            subprocess.run(["dpkg-deb","-x",str(a),str(extracted)],check=True)
            theme=extracted/THEME
            self.assertEqual(len(list(theme.iterdir())),129)
            self.assertEqual(hashlib.sha256((theme/"watermark.png").read_bytes()).hexdigest(),"8a4f3f5a65e2287e96f1b21225811013ff98dceb7d0cdec727265074ff89aaa1")
            conf=(theme/"pigosx-signature06.plymouth").read_text()
            self.assertIn("ModuleName=two-step",conf)
            self.assertIn("ImageDir=/usr/share/plymouth/themes/pigosx-signature06",conf)
            self.assertIn("UseFirmwareBackground=false",conf)
            control=work/"control"
            subprocess.run(["dpkg-deb","-e",str(a),str(control)],check=True)
            for name in ("postinst","prerm","postrm"):
                subprocess.run(["sh","-n",str(control/name)],check=True)
            self.assertNotIn("update-grub",(control/"postinst").read_text())
            self.assertIn("update-initramfs -u -k all",(control/"postinst").read_text())
    def test_packages_control(self):
        self.assertIn("Depends: plymouth, plymouth-theme-spinner, initramfs-tools",(ROOT/"packaging/control").read_text())

if __name__=="__main__":
    unittest.main()
