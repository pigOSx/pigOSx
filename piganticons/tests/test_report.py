import random
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
import diagnostics as db
import report

class OfficialReportTest(unittest.TestCase):
    def setUp(self):
        self.date=datetime(2027,1,1,19,0)
        self.results=db.generate(db.DEFAULT_SCOPE,{},random.Random(1))

    def test_a4_multipage(self):
        pages=report.render_pages(self.results,db.DEFAULT_SCOPE,self.date)
        self.assertGreater(len(pages),1)
        for page in pages:
            self.assertEqual(tuple(page.get_extents()),(0,0,report.W,report.H))

    def test_pdf_contents(self):
        self.results[0]["fixed"]=True
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"report.pdf"
            report.write_pdf(path,self.results,db.DEFAULT_SCOPE,self.date)
            self.assertTrue(path.read_bytes().startswith(b"%PDF-"))
            if shutil.which("pdftotext"):
                text=subprocess.check_output(["pdftotext",str(path),"-"],text=True)
                for phrase in ("PRÉSIPAUTÉ DE CAUSSENS","RAPPORT OFFICIEL","État : classé","État : à traiter","Page 1","pigProtect"):
                    self.assertIn(phrase,text)
                for item in self.results:self.assertIn(item["code"],text)

    def test_interrupted_without_results(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"interrupted.pdf"
            report.write_pdf(path,[],db.DEFAULT_SCOPE,self.date,True)
            self.assertTrue(path.read_bytes().startswith(b"%PDF-"))
            if shutil.which("pdftotext"):
                text=subprocess.check_output(["pdftotext",str(path),"-"],text=True)
                self.assertIn("Bilan partiel",text)
                self.assertIn("Aucun dossier enregistré",text)
