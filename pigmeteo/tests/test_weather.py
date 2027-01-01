import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.request import Request, urlopen
from urllib.error import HTTPError

spec=importlib.util.spec_from_file_location("pigmeteo", Path(__file__).resolve().parents[1]/"src/pigmeteo.py")
m=importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

FIXTURE={"current":{"temperature_2m":8,"time":"2027-01-01T10:00"},"daily":{"time":["2027-01-01"]},"hourly":{"time":["2027-01-01T10:00"]}}

class WeatherTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.base=Path(self.temp.name)
        self.paths=patch.multiple(m,DATA=self.base/"config",CACHE=self.base/"cache")
        self.paths.start()

    def tearDown(self):
        self.paths.stop()
        self.temp.cleanup()

    def test_default_and_validation(self):
        self.assertEqual(m.settings()["default"]["name"],"Caussens")
        self.assertEqual(m.settings({"theme":"invalid"})["theme"],"auto")
        for bad in (float("nan"),91,float("inf")):
            with self.assertRaises(ValueError):
                m.place({"name":"A","latitude":bad,"longitude":0})

    def test_cache_and_offline(self):
        with patch.object(m,"remote",return_value=FIXTURE) as remote:
            first=m.forecast(m.CAUSSENS,True)
            self.assertEqual(first["source"],"live")
            self.assertEqual(remote.call_args.args[1]["forecast_days"],16)
            self.assertEqual(m.forecast(m.CAUSSENS)["source"],"cache")
            remote.assert_called_once()
        with patch.object(m,"remote",side_effect=OSError):
            result=m.forecast(m.CAUSSENS,True)
            self.assertEqual(result["source"],"stale")
            self.assertIn("warning",result)
            with self.assertRaises(RuntimeError):
                m.forecast({"name":"Autre","latitude":0,"longitude":0},True)

    def test_search(self):
        with patch.object(m,"remote",return_value={"results":[{"name":"Auch","admin2":"Gers","country":"France","latitude":43.64,"longitude":.58}]}):
            self.assertEqual(m.search("Auch")["places"][0]["name"],"Auch")
        with patch.object(m,"remote",side_effect=OSError):
            self.assertEqual(m.search("Caussens")["places"][0]["name"],"Caussens")
            with self.assertRaises(RuntimeError):
                m.search("Toulouse")

    def test_local_settings_and_assets(self):
        server,url=m.start_server()
        base=url.rsplit("/",1)[0]+"/"
        try:
            self.assertIn("pigMétéo",urlopen(base+"index.html").read().decode())
            for path in ("app.js","style.css"):
                self.assertGreater(len(urlopen(base+path).read()),1000)
            st=json.load(urlopen(base+"api/settings"))
            st["theme"]="dark"
            st["wind"]="ms"
            origin=f"http://127.0.0.1:{server.server_port}"
            req=Request(base+"api/settings",data=json.dumps(st).encode(),headers={"Content-Type":"application/json","Origin":origin},method="POST")
            self.assertEqual(json.load(urlopen(req))["theme"],"dark")
            self.assertEqual(json.load(urlopen(base+"api/settings"))["wind"],"ms")
            bad=Request(base+"api/settings",data=b"{}",headers={"Origin":"http://example.invalid"},method="POST")
            with self.assertRaises(HTTPError) as e:
                urlopen(bad)
            self.assertEqual(e.exception.code,403)
            with self.assertRaises(HTTPError):
                urlopen(origin+"/api/settings")
        finally:
            server.shutdown()
            server.server_close()

if __name__=="__main__":
    unittest.main()
