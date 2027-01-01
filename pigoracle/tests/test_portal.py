import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch, MagicMock
from datetime import date
import sys
import json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
import locations
import insights
import pdf_open
import oracle as o
class PortalTests(unittest.TestCase):
    def test_local_city_and_timezone(self):
        p=locations.local_search("Condom")[0]
        self.assertEqual(p.timezone,"Europe/Paris")
        chart=o.chart("15/08/1990","13:10",p.timezone,p.latitude,p.longitude)
        self.assertIsNotNone(chart["asc"])
        self.assertIn("Ascendant",insights.natal_text(chart))
        self.assertEqual(locations.local_search("Montreal")[0].timezone,"America/Toronto")
        self.assertEqual(locations.local_search("zzzz"),[])
    def test_online_query_contains_only_city(self):
        payload={"results":[{"name":"Paris","admin1":"Île-de-France","country":"France","latitude":48.8566,"longitude":2.3522,"timezone":"Europe/Paris"},{"name":"Invalid","latitude":99,"longitude":2,"timezone":"UTC"}]}
        with patch.object(locations,"urlopen") as opener:
            opener.return_value.__enter__.return_value.read.return_value=json.dumps(payload).encode()
            rows=locations.online_search("Paris")
            self.assertEqual(len(rows),1)
            request=opener.call_args.args[0]
            self.assertIn("name=Paris",request.full_url)
            self.assertNotIn("birth",request.full_url)
            self.assertNotIn("prenom",request.full_url)
            self.assertEqual(rows[0].source,"Open-Meteo / GeoNames")
    def test_numbers_and_compatibility(self):
        self.assertEqual(insights.life_path(date(2000,1,1)),4)
        self.assertEqual(insights.name_number("Éléonore"),8)
        text=insights.numerology("01/01/2000","Jean",2027)
        self.assertIn("CHEMIN DE VIE · 4",text);self.assertIn("ANNÉE PERSONNELLE 2027 · 4",text)
        self.assertIn("Capricorne",insights.compatibility("01/01/2000","01/07/2000"))
        with self.assertRaises(ValueError):insights.numerology("31/02/2000")
    def test_distinct_decks_and_symbols(self):
        self.assertEqual(len(o.CARDS),22)
        for mode in ("Tarot","Nature","Zone 32"):
            r=o.draw_oracle(mode,"Mon avenir")
            self.assertIn("Trois cartes",r);self.assertIn("pas une prédiction",r)
    def test_pdf_open_private_without_save_dialog(self):
        with patch.object(pdf_open.shutil,"which",return_value="/usr/bin/pigpdf"),patch.object(pdf_open.subprocess,"Popen") as popen:
            ref,path=pdf_open.create_and_open({},None,"Lecture de test")
            try:
                self.assertTrue(path.read_bytes().startswith(b"%PDF-"))
                self.assertEqual(path.parent.stat().st_mode&0o777,0o700)
                self.assertEqual(path.stat().st_mode&0o777,0o600)
                self.assertEqual(popen.call_args.args[0],["/usr/bin/pigpdf",str(path)])
            finally:path.unlink();path.parent.rmdir()
    def test_pdf_fallback_default(self):
        with patch.object(pdf_open.shutil,"which",return_value=None),patch.object(pdf_open.subprocess,"Popen") as popen:
            _,path=pdf_open.create_and_open({},None,"Lecture de test")
            try:self.assertEqual(popen.call_args.args[0][0],"xdg-open")
            finally:path.unlink();path.parent.rmdir()
if __name__=="__main__":unittest.main()
