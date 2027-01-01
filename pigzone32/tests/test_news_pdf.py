import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
import core,news_pdf
class NewsTests(unittest.TestCase):
    def test_story_and_every_successor(self):
        feed=core.bundled_feed()
        old,_=core.daily(feed)
        with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,{'XDG_DATA_HOME':d}):
            for choice in range(3):
                core.record(old,choice)
                original=news_pdf.export(story=old,choice=choice)
                follow=core.followup(old,choice,feed['canon'])
                self.assertNotEqual(old['id'],follow['id'])
                self.assertIn(old['choices'][choice]['label'],follow['report'])
                successor=news_pdf.export(story=follow)
                self.assertNotEqual(original,successor)
                self.assertTrue(core.pdf_valid(original.read_bytes()))
                self.assertTrue(core.pdf_valid(successor.read_bytes()))
            self.assertEqual(len(list(news_pdf.directory().glob('*.pdf'))),6)
    def test_registered_fact(self):
        feed=core.bundled_feed()
        with tempfile.TemporaryDirectory() as d:
            output=news_pdf.export(event=feed['canon']['events'][0],destination=d)
            self.assertTrue(core.pdf_valid(output.read_bytes()))
    def test_bad_choice(self):
        story,_=core.daily(core.bundled_feed())
        with self.assertRaises(ValueError):news_pdf.export(story=story,choice=-1)
