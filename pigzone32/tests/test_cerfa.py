import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
import core,cerfa

def stub(path,form,values):
    Path(path).write_bytes(b'%PDF-1.4\n%mock PDF\n%%EOF\n')

class Forms(unittest.TestCase):
    def test_unlimited_and_paginated(self):
        with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,{'XDG_DATA_HOME':d}),patch.object(cerfa,'render_pdf',stub):
            draft=cerfa.draft('bureau',title=cerfa.TEMPLATES['bureau'][0])
            first, form=cerfa.create(draft)
            ids={form['id']}
            for i in range(144):
                path,record=cerfa.create(draft,{'declarant':str(i)})
                ids.add(record['id'])
            self.assertEqual(len(ids),145)
            self.assertTrue(first.is_file())
            data,total,page,other=cerfa.list_forms()
            self.assertEqual(total,145)
            self.assertEqual(len(data),12)
            self.assertEqual(other,12)
            self.assertEqual(cerfa.list_forms('vierge')[1],1)
            self.assertEqual(cerfa.list_forms('%')[1],0)
            self.assertEqual(cerfa.pdf_path(form['id']),first)
            self.assertEqual(cerfa.list_forms(page=999)[2],12)

    def test_pdf_generation(self):
        try: import reportlab
        except ImportError: self.skipTest("ReportLab non disponible dans cet environnement")
        with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,{'XDG_DATA_HOME':d}):
            draft=cerfa.draft('bureau',title=cerfa.TEMPLATES['bureau'][0])
            for vals in ({},{'declarant':'Éléonore','lieu':'Caussens','motif':'Test','observations':'Merci'}):
                path,record=cerfa.create(draft,vals)
                self.assertTrue(core.pdf_valid(path.read_bytes()))

    def test_register_pagination(self):
        canon=core.validate_canon(core.read_json(ROOT/'content/canon.json'))
        data,count,page,last=core.register_page(canon)
        self.assertEqual(count,len(canon["characters"]))
        self.assertGreaterEqual(count,192)
        self.assertEqual(len(data),12)
        self.assertTrue(core.register_page(canon,page=last)[0])
        data,count,*_=core.register_page(canon,query='Jean Beyrie')
        self.assertTrue(any(x['id']=='jean' and '57 ans' in x['note'] for x in data))
        self.assertGreater(core.register_page(canon,query='eleonore')[1],0)
        self.assertEqual(core.register_page(canon,'events')[1],len(canon["events"]))
