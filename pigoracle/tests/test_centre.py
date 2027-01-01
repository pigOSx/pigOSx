import os,sys,tempfile,unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
import chinese,biorhythm,membership,member_card,report_archive,pdf_open
from report import create_pdf

class CentreTests(unittest.TestCase):
    def test_chinese_boundaries(self):
        self.assertIn("Coq",chinese.reading(date(1969,3,16)))
        self.assertIn("Terre",chinese.reading(date(1969,3,16)))
        self.assertIn("Cheval",chinese.reading(date(2027,2,5)))
        self.assertIn("Chèvre",chinese.reading(date(2027,2,6)))
    def test_biorhythm(self):
        d=date(2000,1,1)
        self.assertEqual(list(biorhythm.values(d,d).values()),[0,0,0])
        self.assertEqual(len(biorhythm.series(d,date(2001,1,1))),31)
        with self.assertRaises(ValueError):biorhythm.values(d,date(1999,1,1))
    def test_membership_stable_and_optional(self):
        p=membership.update({"name":"Visiteur test"},{},True)
        self.assertTrue(membership.valid(p))
        other=membership.update({"name":"Second membre"},{},True)
        self.assertNotEqual(p["member_id"],other["member_id"])
        self.assertEqual(membership.update({"name":"Visiteur test"},p,True)["member_id"],p["member_id"])
        self.assertFalse(membership.valid(membership.update({},p,False)))
        with self.assertRaises(ValueError):membership.details({"name":"Solo"})
    def test_documents_and_private_archive(self):
        p=membership.update({"name":"Test","first":"Jean","last":"Exemple","day":"16/03/1969"},{},True)
        with tempfile.TemporaryDirectory() as d:
            card=Path(d)/"carte.pdf";ref=member_card.create_card(card,p)
            self.assertTrue(card.read_bytes().startswith(b"%PDF-"))
            self.assertEqual(card.stat().st_mode&0o777,0o600)
            archived=report_archive.archive("Test",ref,card,d)
            self.assertEqual(archived.read_bytes(),card.read_bytes())
            self.assertEqual(report_archive.list_reports("Solo",d),[])
            with self.assertRaises(ValueError):report_archive.archive("Test",ref,card,d)
            with self.assertRaises(ValueError):report_archive.get_report("Test","../carte.pdf",d)
            report_archive.remove("Test",ref+".pdf",d)
            self.assertEqual(report_archive.list_reports("Test",d),[])
            pdf=Path(d)/"bilan.pdf";create_pdf(pdf,p,None,"Lecture de test",kind="bilan")
            self.assertTrue(pdf.read_bytes().startswith(b"%PDF-"))
    def test_card_creation_without_viewer(self):
        p=membership.update({"name":"Test"},{},True)
        ref,path=pdf_open.create_member_card(p)
        try:
            self.assertTrue(path.is_file())
            self.assertEqual(path.parent.stat().st_mode&0o777,0o700)
            with patch.object(pdf_open.shutil,"which",return_value="/usr/bin/pigpdf"),patch.object(pdf_open.subprocess,"Popen") as opener:
                pdf_open.open_report(path)
                self.assertEqual(opener.call_args.args[0],["/usr/bin/pigpdf",str(path)])
        finally:path.unlink();path.parent.rmdir()
