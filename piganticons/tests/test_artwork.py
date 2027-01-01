import struct
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
class Artwork(unittest.TestCase):
    def test_artwork_sizes_and_launcher(self):
        for size in (32,48,64,128,256):
            data=(ROOT/"assets"/f"piganticons-{size}.png").read_bytes()
            self.assertEqual(data[:8],b"\x89PNG\r\n\x1a\n")
            self.assertEqual(struct.unpack(">II",data[16:24]),(size,size))
        build=(ROOT/"build-deb.sh").read_text()
        self.assertIn("Icon=/usr/share/pixmaps/piganticons.png",build)
        self.assertIn("X-PigOSx-Version=1.2.2",build)
        self.assertIn('assets/piganticons.png "$root/usr/lib/piganticons/piganticons.png"',build)
        self.assertIn("Version: 1.2.2",(ROOT/"packaging/control").read_text())
