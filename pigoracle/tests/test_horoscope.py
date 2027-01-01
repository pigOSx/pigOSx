import sys
import unittest
from datetime import datetime, timezone, timedelta
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import oracle as o
import horoscope as h

DAY = datetime(2027, 1, 1, 12, tzinfo=timezone.utc)

class HoroscopeTests(unittest.TestCase):
    def test_all_signs_are_complete_and_distinct(self):
        readings = [o.horoscope_general(i, DAY) for i in range(12)]
        self.assertEqual(len(set(readings)), 12)
        for i, reading in enumerate(readings):
            self.assertIn(o.SIGNS[i], reading)
            for title, _, _ in h.DOMAINS:
                self.assertIn(title+"\n", reading)
            self.assertIn("Ambiance générale", reading)
            self.assertIn("Symboles du jour", reading)
            self.assertIn("Repères astronomiques", reading)
            self.assertIn("non prédictive", reading)
            self.assertGreater(len(reading), 1800)
            self.assertEqual(reading, o.horoscope_general(i, DAY))
    def test_daily_variation(self):
        for i in range(12):
            for j in range(len(h.DOMAINS)):
                variants = [h.variant((DAY+timedelta(days=n)).date(), i, j) for n in range(31)]
                self.assertTrue(all(a != b for a,b in zip(variants,variants[1:])))
                self.assertGreater(len(set(variants)), 2)
        self.assertNotEqual(o.horoscope_general(0, DAY), o.horoscope_general(0, DAY+timedelta(days=1)))
    def test_personal_uses_chart(self):
        chart = o.chart("01/01/2000","12:00","UTC",51.4779,0)
        text = o.horoscope_personal(chart, DAY)
        self.assertIn("Horoscope personnalisé", text)
        self.assertIn("Lune natale", text)
        self.assertIn("Ascendant", text)
        self.assertIn("Transits vers votre thème natal", text)
        self.assertIn(o.SIGNS[o.sign(chart["positions"]["Soleil"])], text)
    def test_missing_birth_time_is_not_precise(self):
        chart = o.chart("01/01/2000","","UTC","","")
        text = o.horoscope_personal(chart, DAY)
        self.assertIn("Heure de naissance inconnue", text)
        self.assertNotIn("Transits vers votre thème natal", text)
    def test_bad_input(self):
        with self.assertRaises(ValueError): o.horoscope_general(12, DAY)
        with self.assertRaises(ValueError): o.horoscope_general(0, datetime(2027,1,1))
    def test_periods(self):
        for days in (7,30,90,365):
            text=h.period_reading(7,DAY,days)
            self.assertIn((DAY+timedelta(days=days)).strftime("%d/%m/%Y"),text)
            self.assertIn("Lecture détaillée de la date finale",text)
            self.assertIn("Dates étudiées",text)
            self.assertIn("échantillonnés",text)
