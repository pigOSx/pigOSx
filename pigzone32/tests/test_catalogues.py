from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
import catalogues,core

class CatalogueTests(unittest.TestCase):
    def test_all_stores(self):
        with tempfile.TemporaryDirectory() as d:
            for store in catalogues.STORES:
                p=catalogues.generate(store,d)
                self.assertTrue(core.pdf_valid(p.read_bytes()))
                rows,total,_,_=catalogues.list_catalogues(store,destination=d)
                self.assertEqual(total,1)
                self.assertEqual(rows[0]['path'],p)
            self.assertEqual(catalogues.list_catalogues(destination=d)[1],5)
    def test_persistent_paginated_archive(self):
        with tempfile.TemporaryDirectory() as d,patch.dict('os.environ',{'XDG_DATA_HOME':d}):
            paths=[catalogues.generate('pigloo') for i in range(13)]
            self.assertEqual(len(set(paths)),13)
            for p in paths:self.assertTrue(p.is_file())
            rows,total,page,last=catalogues.list_catalogues()
            self.assertEqual((len(rows),total,page,last),(12,13,0,1))
            rows,total,page,last=catalogues.list_catalogues(page=100)
            self.assertEqual((len(rows),total,page,last),(1,13,1,1))
            self.assertEqual(catalogues.list_catalogues('pigoujou')[1],0)
    def test_invalid_store(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):catalogues.generate('../escape',d)
            self.assertEqual(list(Path(d).iterdir()),[])
