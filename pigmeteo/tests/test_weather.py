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

    def test_ephemeris_exact_date_and_cached_offline(self):
        raw={"response":{"query":{"jour":"2","mois":"1","annee":"2027"},
             "saintdujour":{"nom":"Saint Exemple","description":"Évêque (IV<sup>e</sup> siècle)",
             "contenu":"<p><img src='x'>Une courte notice historique.</p><script>malicious()</script>",
             "lien":"http://nominis.cef.fr:80/contenus/saint/123/exemple.html"}}}
        with patch.object(m,"remote",return_value=raw) as remote:
            result=m.ephemeris("2027-01-02")
            self.assertEqual(remote.call_args.args,(m.NOMINIS,{"jour":2,"mois":1,"annee":2027}))
            self.assertEqual(result["description"],"Évêque (IVe siècle)")
            self.assertEqual(result["excerpt"],"Une courte notice historique.")
            self.assertEqual(result["url"],"https://nominis.cef.fr/contenus/saint/123/exemple.html")
        with patch.object(m,"remote",side_effect=OSError):
            self.assertEqual(m.ephemeris("2027-01-02"),result)
            with self.assertRaises(RuntimeError):
                m.ephemeris("2027-01-03")

    def test_ephemeris_validation(self):
        for date in ("2027-02-29", "../bad", "2027-1-2"):
            with self.assertRaises(ValueError):
                m.ephemeris(date)
        raw={"response":{"query":{"jour":"1","mois":"1","annee":"2027"},
             "saintdujour":{"nom":"Fête", "contenu":" ".join(["mot"]*50),
             "lien":"https://evil.invalid/contenus/saint/1/"}}}
        with patch.object(m,"remote",return_value=raw):
            with self.assertRaises(RuntimeError):
                m.ephemeris("2027-01-02")
            result=m.ephemeris("2027-01-01")
            self.assertLessEqual(len(result["excerpt"].split()),24)
            self.assertTrue(result["excerpt"].endswith("…"))
            self.assertEqual(result["url"],"https://nominis.cef.fr/")

    def test_ephemeris_route(self):
        server,url=m.start_server()
        base=url.rsplit("/",1)[0]+"/"
        try:
            expected={"date":"2027-01-01","name":"Fête"}
            with patch.object(m,"ephemeris",return_value=expected) as lookup:
                self.assertEqual(json.load(urlopen(base+"api/ephemeris?date=2027-01-01")),expected)
                lookup.assert_called_once_with("2027-01-01")
            with self.assertRaises(HTTPError) as err:
                urlopen(base+"api/ephemeris?date=bad")
            self.assertEqual(err.exception.code,400)
        finally:
            server.shutdown()
            server.server_close()

    def test_desktop_shortcut_once_and_localized(self):
        desktop=self.base/"Bureau"
        desktop.mkdir()
        config=self.base/"config"/"pigmeteo"
        with patch.object(m.subprocess,"run") as trust:
            self.assertTrue(m.seed_desktop_shortcut(self.base,desktop,config))
            target=desktop/"pigmeteo.desktop"
            self.assertIn("Exec=/usr/bin/pigmeteo",target.read_text())
            self.assertTrue(target.stat().st_mode & 0o100)
            trust.assert_called_once()
            self.assertFalse(m.seed_desktop_shortcut(self.base,desktop,config))
            target.unlink()
            self.assertFalse(m.seed_desktop_shortcut(self.base,desktop,config))
            self.assertFalse(target.exists())

    def test_desktop_shortcut_preserves_existing_and_symlinks(self):
        desktop=self.base/"Desktop"
        desktop.mkdir()
        config=self.base/"config"/"pigmeteo"
        original=desktop/"Météo.desktop"
        original.write_text("[Desktop Entry]\nExec=pigmeteo\n")
        self.assertFalse(m.seed_desktop_shortcut(self.base,desktop,config))
        self.assertFalse((desktop/"pigmeteo.desktop").exists())
        self.assertEqual(original.read_text(),"[Desktop Entry]\nExec=pigmeteo\n")
        link=self.base/"Bureau"
        link.symlink_to(desktop,target_is_directory=True)
        self.assertFalse(m.seed_desktop_shortcut(self.base,link,self.base/"new"))
        self.assertFalse(m.seed_desktop_shortcut(self.base,self.base,self.base/"new"))
        original.unlink()
        (desktop/"pigmeteo.desktop").write_text("Ne pas écraser")
        self.assertFalse(m.seed_desktop_shortcut(self.base,desktop,self.base/"new"))
        self.assertEqual((desktop/"pigmeteo.desktop").read_text(),"Ne pas écraser")

    def test_local_settings_and_assets(self):
        server,url=m.start_server()
        base=url.rsplit("/",1)[0]+"/"
        try:
            html=urlopen(base+"index.html").read().decode()
            self.assertIn("pigMétéo",html)
            self.assertIn("Service Présipautaire de Météorologie",html)
            self.assertIn("Open-Meteo",html)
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
