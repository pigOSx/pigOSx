import os,sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
import core
POLICY="""pigoracle:
  Installed: 0.2.1
  Candidate: 0.2.2
  Version table:
     0.2.2 700
        700 https://raw.githubusercontent.com/pigOSx/pigOSx/apt-fleet stable/main amd64 Packages
 *** 0.2.1 100
        100 /var/lib/dpkg/status
pigdemo:
  Installed: (none)
  Candidate: 1.0
  Version table:
     1.0 500
        500 https://raw.githubusercontent.com/pigOSx/pigOSx/apt-fleet-fake stable/main amd64 Packages
pighub-central:
  Installed: 0.1.11
  Candidate: 0.1.12
  Version table:
     0.1.12 700
        700 https://raw.githubusercontent.com/pigOSx/pigOSx/apt-fleet stable/main amd64 Packages
"""
class StableTests(unittest.TestCase):
    def test_exact_fleet_source(self):
        self.assertEqual(core.parse_apt_policy(POLICY),{"pigoracle":"0.2.2","pighub-central":"0.1.12"})
    def test_stable_and_pilot_are_distinct(self):
        data={"applications":[{"id":"pigoracle","name":"pigOracle","description":"Oracle","builds":[{"package":"pigoracle","component":"pigOracle","version":"0.2.3","channel":"pilot","date":"2027-01-01","publisher":"pigOSx","changelog":"Test"}]}]}
        with patch.object(core,"package_version",return_value="0.2.1"):
            row=core.inventory(data,local={},stable=core.parse_apt_policy(POLICY))[0]
        self.assertEqual(row["version"],"0.2.1")
        self.assertEqual(row["stable_components"],{"pigoracle":"0.2.2"})
        self.assertEqual(row["builds"][0]["version"],"0.2.3")
        self.assertIsNone(row["launch_id"])
if __name__=="__main__":unittest.main()
