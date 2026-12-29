import ast
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
APP=ROOT/"src/main.py"

class PigSpeedTests(unittest.TestCase):
    def test_selftest(self):
        subprocess.run([sys.executable,str(APP),"--self-test"],check=True)

    def test_version(self):
        source=ast.parse(APP.read_text())
        version=next(ast.literal_eval(n.value) for n in source.body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id=="VERSION")
        self.assertIn("Version: "+version,(ROOT/"packaging/control").read_text())
        self.assertIn("X-PigOSx-Version="+version,(ROOT/"packaging/pigspeed.desktop").read_text())

    def test_icons(self):
        for size in (32,48,64,128,256):
            data=(ROOT/f"assets/{size}x{size}/pigspeed.png").read_bytes()
            self.assertEqual(data[:8],b"\x89PNG\r\n\x1a\n")
            self.assertEqual(int.from_bytes(data[16:20],"big"),size)
            self.assertEqual(int.from_bytes(data[20:24],"big"),size)
