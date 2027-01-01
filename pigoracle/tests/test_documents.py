import sys,tempfile,unittest
from datetime import datetime,timezone
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
import oracle as o
import documents as d
from report import create_pdf

class Documents(unittest.TestCase):
    def test_pdf_generation_and_external_import(self):
        with tempfile.TemporaryDirectory() as work:
            folder=Path(work);p=folder/"theme.pdf"
            profile={"name":"Test","day":"01/01/2000","hour":"12:00","zone":"UTC","lat":"51.4779","lon":"0"}
            c=o.chart(profile["day"],profile["hour"],profile["zone"],profile["lat"],profile["lon"])
            create_pdf(p,profile,c,"Lecture symbolique.")
            self.assertTrue(p.read_bytes().startswith(b"%PDF-"))
            self.assertGreater(p.stat().st_size,10000)
            key=d.add_pdf(p,"Astrodienst",folder)
            self.assertEqual(d.get_pdf(key,folder).read_bytes(),p.read_bytes())
            self.assertEqual(d.records(folder)[key]["provider"],"Astrodienst")
            d.delete_pdf(key,folder)
            self.assertEqual(d.records(folder),{})
            junk=folder/"bad.pdf";junk.write_text("bad")
            with self.assertRaises(ValueError):d.add_pdf(junk,"Astrodienst",folder)
    def test_adaptive_dialogue(self):
        self.assertEqual(o.category("Projet",["Examiner les options"]),"travail")
        self.assertNotEqual(o.next_question("Amour",[]),o.next_question("Emploi",[]))
        self.assertIsNone(o.next_question("Emploi",["a","b","c","d"]))
        out=o.interpret("Nature","Travail",["Actif","Changement","Quelques mois","Comparer"])
        self.assertIn("possibilités",out)
        self.assertIn("non prédictive",out)
    def test_general_horoscope_without_profile(self):
        r=o.horoscope_general(0,datetime(2027,1,1,12,tzinfo=timezone.utc))
        self.assertIn("Bélier",r);self.assertIn("non prédictif",r)
    def test_lunar_nodes(self):
        c=o.chart("01/01/2000","12:00","UTC",51.4779,0)
        self.assertAlmostEqual(o.norm(c["points"]["Nœud S. (osculateur)"]-c["points"]["Nœud N. (osculateur)"]),180)
        self.assertIn(c["phase"],["Dernier croissant","Dernier quartier"])
if __name__=="__main__":unittest.main()
