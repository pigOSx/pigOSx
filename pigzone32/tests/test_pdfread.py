import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
import pdfread

class Reader(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)
        self.doc=self.root/"Registre officiel été.pdf"
        self.doc.write_bytes(b"%PDF-1.7\ncontenu")
    def tearDown(self):self.tmp.cleanup()
    def which(self,name):return {"pdfcraft":"/usr/bin/pdfcraft","xreader":"/usr/bin/xreader"}.get(name)
    def test_explicit_read(self):
        x=pdfread.reader_commands(self.doc,self.which,self.root)
        self.assertEqual(x[0],["/usr/bin/pdfcraft","--new-window","--language","fr","--mode","read",str(self.doc)])
        self.assertEqual(x[1],["/usr/bin/xreader",str(self.doc)])
    def test_local_engine(self):
        exe=self.root/"pigPDF/engine/0.23.2/bin/pdfcraft";exe.parent.mkdir(parents=True);exe.touch();exe.chmod(0o700)
        x=pdfread.reader_commands(self.doc,lambda n:None,self.root)
        self.assertEqual(x[0][0],str(exe));self.assertIn("read",x[0])
    def test_fallback(self):
        pop=Mock(side_effect=[OSError("missing"),"running"])
        self.assertEqual(pdfread.open_pdf(self.doc,pop,self.which,self.root),"running")
        self.assertEqual(pop.call_args.args[0],["/usr/bin/xreader",str(self.doc)])
    def test_no_default_editor(self):
        with self.assertRaises(OSError):pdfread.open_pdf(self.doc,Mock(),lambda n:None,self.root)
    def test_invalid_file(self):
        self.doc.write_bytes(b"not pdf")
        with self.assertRaises(ValueError):pdfread.reader_commands(self.doc,self.which,self.root)
    def test_missing_file(self):
        self.doc.unlink()
        with self.assertRaises(OSError):pdfread.reader_commands(self.doc,self.which,self.root)
    def test_no_auto_print_or_write(self):
        old=self.doc.read_bytes();p=Mock()
        pdfread.open_pdf(self.doc,p,self.which,self.root)
        self.assertEqual(self.doc.read_bytes(),old);self.assertEqual(p.call_count,1)
        self.assertNotIn("--print",p.call_args.args[0])
