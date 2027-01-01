import json,sys,tempfile,unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
import ephemeris
import daily_door

class EphemerisTests(unittest.TestCase):
    def test_date_and_offline(self):
        day=date(2027,1,1)
        self.assertEqual(ephemeris.french_date(day),"Vendredi 1er janvier 2027")
        with tempfile.TemporaryDirectory() as d:
            self.assertIn("Marie",ephemeris.cached(day,d)["name"])
            self.assertIn("attente",ephemeris.cached(date(2027,1,2),d)["name"])
    def test_nominis_and_cache(self):
        day=date(2027,1,2)
        payload={"response":{"query":{"annee":2027,"mois":1,"jour":2},"saintdujour":{"nom":"Saint Basile","description":"Évêque","contenu":"<p>Figure du christianisme ancien.</p><script>ne pas afficher</script>","lien":"https://nominis.cef.fr/contenus/saint/123/Test.html"}}}
        with tempfile.TemporaryDirectory() as d,patch.object(ephemeris,"urlopen") as opener:
            resp=opener.return_value.__enter__.return_value
            resp.geturl.return_value=ephemeris.NOMINIS
            resp.read.return_value=json.dumps(payload).encode()
            result=ephemeris.fetch(day,d)
            self.assertEqual(result["name"],"Saint Basile")
            self.assertNotIn("ne pas afficher",result["notice"])
            self.assertEqual(ephemeris.cached(day,d)["name"],"Saint Basile")
            req=opener.call_args.args[0]
            self.assertIn("jour=2",req.full_url)
            self.assertIn("annee=2027",req.full_url)
            self.assertEqual(set(req.full_url.split("?")[1].split("&")),{"jour=2","mois=1","annee=2027"})
            with self.assertRaises(ValueError):ephemeris.fetch(date(2027,1,3),d)
    def test_daily_door_reproducible(self):
        self.assertEqual(daily_door.reading(date(2027,1,1)),daily_door.reading(date(2027,1,1)))
        self.assertNotEqual(daily_door.reading(date(2027,1,1))["seal"],daily_door.reading(date(2027,1,2))["seal"])
    def test_safe_remote_links(self):
        self.assertEqual(ephemeris.safe_url("https://evil.example/contenus/saint/123"),ephemeris.HOME)
