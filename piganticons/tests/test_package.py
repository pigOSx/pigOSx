import ast
import json
import re
import struct
import unittest
import wave
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
class PackageTests(unittest.TestCase):
    def test_sources_compile(self):
        for p in (ROOT/"src").glob("*.py"):
            compile(p.read_text(),str(p),"exec")
    def test_version(self):
        control=(ROOT/"packaging/control").read_text()
        version=re.search(r"^Version: (.+)$",control,re.M).group(1)
        self.assertIn("X-PigOSx-Version="+version,(ROOT/"packaging/piganticons.desktop").read_text())
        self.assertIn('TITLE="pigAnticons '+version+'"',(ROOT/"src/piganticons.py").read_text())
        self.assertIn("Icon=/usr/share/pixmaps/piganticons.png",(ROOT/"packaging/piganticons.desktop").read_text())
    def test_icon_sizes(self):
        for n in (32,48,64,128,256,512):
            p=ROOT/"assets"/("piganticons.png" if n==512 else f"piganticons-{n}.png")
            raw=p.read_bytes()
            self.assertEqual(raw[:8],b"\x89PNG\r\n\x1a\n")
            self.assertEqual(struct.unpack(">II",raw[16:24]),(n,n))
    def test_sounds(self):
        for p in (ROOT/"assets").glob("*.wav"):
            with wave.open(str(p),"rb") as wav:self.assertGreater(wav.getnframes(),0)
