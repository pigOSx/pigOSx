import sys
import unittest
import tempfile
import math
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
import oracle as o
import astronomy as ae

class VerifiedSky(unittest.TestCase):
    def test_j2000_positions(self):
        c=o.chart("01/01/2000","12:00","UTC",51.4779,0)
        self.assertAlmostEqual(c["positions"]["Soleil"],280.369,places=2)
        self.assertAlmostEqual(c["positions"]["Lune"],223.324,places=2)
        self.assertEqual(len(c["positions"]),10)
        self.assertAlmostEqual(c["asc"],24.27,places=1)
        self.assertEqual(len(c["houses"]),12)
        self.assertAlmostEqual(o.norm(c["houses"][6]-c["asc"]),180)
    def test_real_horizon_independent_projection(self):
        t=o.astro_time(datetime(2027,1,1,12,tzinfo=timezone.utc))
        for lat,lon in [(48.8566,2.3522),(-33.8688,151.2093),(0,0),(64.1466,-21.9426),(40.71,-74)]:
            asc,mc=o.axes(t,lat,lon);rot=ae.Rotation_ECT_EQD(t)
            def horizon(angle):
                a=math.radians(angle)
                eq=ae.EquatorFromVector(ae.RotateVector(rot,ae.Vector(math.cos(a),math.sin(a),0,t)))
                return ae.Horizon(t,ae.Observer(lat,lon),eq.ra,eq.dec,ae.Refraction.Airless)
            a=horizon(asc)
            self.assertAlmostEqual(a.altitude,0,places=6)
            self.assertTrue(0<a.azimuth<180)
            m=horizon(mc)
            self.assertTrue(min(abs(m.azimuth),abs(m.azimuth-180),abs(m.azimuth-360))<1e-5)
    def test_historical_dst(self):
        self.assertEqual(o.birth_utc("01/07/2026","12:00","Europe/Paris").hour,10)
        self.assertEqual(o.birth_utc("01/01/2026","12:00","Europe/Paris").hour,11)
        with self.assertRaises(ValueError):o.birth_utc("29/03/2026","02:30","Europe/Paris")
        with self.assertRaises(ValueError):o.birth_utc("25/10/2026","02:30","Europe/Paris")
        self.assertEqual(o.birth_utc("25/10/2026","02:30","Europe/Paris",0).hour,0)
        self.assertEqual(o.birth_utc("25/10/2026","02:30","Europe/Paris",1).hour,1)
    def test_unknown_birth_time_no_ascendant(self):
        c=o.chart("15/08/1990","","Europe/Paris","","")
        self.assertIsNone(c["asc"]);self.assertIsNone(c["mc"]);self.assertFalse(c["houses"]);self.assertTrue(c["approx"])
    def test_invalid_coordinates(self):
        with self.assertRaises(ValueError):o.chart("01/01/2000","12:00","UTC",float("nan"),0)
        with self.assertRaises(ValueError):o.chart("01/01/2000","12:00","UTC",90,0)
    def test_aspect_geometry(self):
        self.assertEqual(o.aspects({"A":359,"B":1}),[(2,"A","Conjonction","B")])
        self.assertEqual(o.aspects({"A":0},{"B":120}),[(0,"A","Trigone","B")])
    def test_oracle_and_privacy(self):
        for mode in ("Tarot","Nature","Zone 32"):
            self.assertIn("pas une prédiction",o.draw_oracle(mode,"Amour"))
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"profiles.json";self.assertEqual(o.load_profiles(p),{})
            o.save_profiles({"Jean":{"day":"01/01/2000"}},p)
            self.assertEqual(o.load_profiles(p)["Jean"]["day"],"01/01/2000")
            self.assertEqual(p.stat().st_mode&0o777,0o600)
            o.save_profiles({},p);self.assertEqual(o.load_profiles(p),{})
if __name__=="__main__":unittest.main()
