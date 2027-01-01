import datetime as dt
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
sys.path.insert(0,str(ROOT.parent/"tools"))
import core
from stories import SECTORS,generate
from episodes import EPISODES
from zone32_record_post import register

class ZoneTests(unittest.TestCase):
    def setUp(self):
        self.canon=core.read_json(ROOT/"content/canon.json")
        self.feed=core.build_feed(self.canon,dt.date(2026,12,27))
    def test_week_calendar_and_determinism(self):
        self.assertEqual(self.feed["edition"],"2026-12-21")
        self.assertEqual(len(self.feed["daily"]),7)
        self.assertEqual(len({s["title"] for s in self.feed["daily"]}),7)
        self.assertEqual(self.feed,core.build_feed(self.canon,dt.date(2026,12,27)))
        self.assertNotEqual(self.feed,core.build_feed(self.canon,dt.date(2026,12,28)))
        self.assertEqual(core.daily(self.feed,dt.date(2026,12,27))[1],"Édition hebdomadaire")
        self.assertEqual(core.daily(self.feed,dt.date(2027,1,1))[1],"Génération locale du jour")
    def test_many_scenarios_and_choices(self):
        unique=set(); titles=set()
        for sector in SECTORS:
            for n in range(100):
                r=core.validate_story(generate("2026-12-27",sector,str(n),self.canon))
                self.assertEqual(r["sector"],sector)
                unique.add(r["report"]); titles.add(r["title"])
                self.assertIn("Archive officielle consultée",r["report"])
        self.assertGreater(len(unique),150)
        self.assertEqual(len(titles),50)
        self.assertEqual(len(EPISODES),5)
        self.assertTrue(all(len(scenes)==10 for scenes in EPISODES.values()))
        self.assertTrue(all(dialogue.startswith("—") and len(choices)==3 for scenes in EPISODES.values() for _,_,dialogue,_,choices in scenes))
    def test_new_character_and_fact(self):
        post={"event":{"id":"nouveau-fait","title":"Le frigo interplanétaire","date":"2026-12-27","summary":"Le frigo demande un visa.","characters":["nouveau"],"source":"Publication validée par Jean"},"new_characters":[{"id":"nouveau","name":"Zork de Test","role":"Agent fictif","note":"Nouvel agent."}]}
        new=register(self.canon,post)
        self.assertEqual(new["revision"],self.canon["revision"]+1)
        self.assertEqual(new["characters"][-1]["name"],"Zork de Test")
        self.assertEqual(new["events"][-1]["title"],"Le frigo interplanétaire")
        # Test that the generator uses the newly registered records without
        # relying on random sampling from an ever-growing population.
        focused=dict(new,characters=[new["characters"][-1]],events=[new["events"][-1]])
        core.validate_canon(focused)
        report=generate("2026-12-27","antenne","nouveau-registre",focused)["report"]
        self.assertIn("frigo interplanétaire",report)
        self.assertIn("Zork de Test",report)
        with self.assertRaises(ValueError):register(new,post)
    def test_followup_keeps_the_decision(self):
        story=self.feed["daily"][0]
        next=core.followup(story,1,self.canon)
        self.assertNotEqual(story["id"],next["id"])
        self.assertNotEqual(story["title"],next["title"])
        self.assertEqual(story["sector"],next["sector"])
        self.assertIn(story["choices"][1]["label"],next["report"])
        self.assertIn("UNE HEURE PLUS TARD",next["report"])
    def test_old_cached_week_does_not_hide_new_dialogue(self):
        older=json.loads(json.dumps(self.feed))
        for story in older["daily"]:
            story["id"]=story["id"].replace("z32-v3-","z32-")
        with tempfile.TemporaryDirectory() as d:
            cache=Path(d)/"cache.json"
            core.write_json(cache,older)
            with patch.object(core,"cache_path",return_value=cache),patch.object(core,"bundled_feed",return_value=self.feed):
                self.assertEqual(core.latest_local()[0],self.feed)
    def test_bad_content_rejected(self):
        broken=json.loads(json.dumps(self.feed))
        broken["daily"][0]["commands"]=["rm"]
        with self.assertRaises(ValueError):core.validate_feed(broken)
        broken=json.loads(json.dumps(self.feed))
        broken["canon"]["events"][0]["characters"]=["does-not-exist"]
        with self.assertRaises(ValueError):core.validate_feed(broken)
    def test_archive_survives_changes(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"archives.json"
            s=self.feed["daily"][0]
            core.record(s,1,p)
            self.assertEqual(core.read_archive(p)[0]["choice"],1)
            core.record(s,2,p)
            self.assertEqual(len(core.read_archive(p)),1)
            self.assertEqual(core.read_archive(p)[0]["choice"],2)
            p.write_text("invalid")
            with self.assertRaises(ValueError):core.record(s,0,p)
            self.assertEqual(p.read_text(),"invalid")
    def test_feed_remote_cannot_execute(self):
        self.assertEqual(core.URL,"https://raw.githubusercontent.com/pigOSx/pigOSx/main/pigzone32/content/live.json")
        new=core.build_feed(self.canon,dt.date(2026,12,28))
        class Response:
            def __enter__(self):return self
            def __exit__(self,*_):pass
            def geturl(self):return core.URL
            def read(self,_):return json.dumps(new).encode()
        with tempfile.TemporaryDirectory() as d,patch.object(core.urllib.request,"urlopen",return_value=Response()),patch.object(core,"cache_path",return_value=Path(d)/"cache.json"):
            self.assertEqual(core.fetch(self.feed),new)
            self.assertEqual(core.read_json(Path(d)/"cache.json"),new)
if __name__=="__main__":unittest.main()
