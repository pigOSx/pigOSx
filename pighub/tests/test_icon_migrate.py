import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
import icon_migrate as m

class Icons(unittest.TestCase):
    def test_existing_hub_and_theme(self):
        with tempfile.TemporaryDirectory() as d:
            home=Path(d);data=home/'.local/share';state=home/'.local/state/pighub-central'
            legacy=data/'pigHub/app'
            (legacy/'assets').mkdir(parents=True)
            (legacy/'pighub.py').write_text('# legacy')
            a=legacy/'assets/pighub.png';a.write_bytes(b'old')
            b=data/'icons/pigOSx-Glass/48x48/apps/pighub.svg';b.parent.mkdir(parents=True);b.write_text('old')
            png=(ROOT/'assets/pighub.png').read_bytes()
            with patch.object(m.os,'getuid',return_value=os.stat(home).st_uid or 1000):
                changed=m.sync(home,data,state,png)
                self.assertIn(a,changed)
                self.assertEqual(a.read_bytes(),png)
                self.assertIn(b,changed)
                self.assertIn(b'data:image/png',b.read_bytes())
                self.assertEqual(m.sync(home,data,state,png),[])
                self.assertGreaterEqual(len(list((state/'originals').glob('*.json'))),2)
