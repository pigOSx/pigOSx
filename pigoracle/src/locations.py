"""Birthplace lookup, deliberately sending only the typed place to the provider."""
from dataclasses import dataclass
import json
import math
import unicodedata
from urllib.parse import urlencode
from urllib.request import urlopen, Request
from zoneinfo import ZoneInfo

@dataclass(frozen=True)
class Place:
    name: str
    latitude: float
    longitude: float
    timezone: str
    source: str = "Repère local"
    def __post_init__(self):
        if not (math.isfinite(self.latitude) and -89.9 <= self.latitude <= 89.9
                and math.isfinite(self.longitude) and -180 <= self.longitude <= 180):
            raise ValueError("Coordonnées non utilisables")
        ZoneInfo(self.timezone)
    @property
    def title(self):
        return f"{self.name} · {self.timezone}"

# City centres, not the hospital or exact street. User can refine manually.
LOCAL = tuple(Place(n, lat, lon, tz) for n, lat, lon, tz in (
    ("Caussens, Gers, France",43.95,0.42,"Europe/Paris"),
    ("Condom, Gers, France",43.958,0.371,"Europe/Paris"),
    ("Auch, Gers, France",43.647,0.585,"Europe/Paris"),
    ("Toulouse, France",43.6045,1.444,"Europe/Paris"),
    ("Paris, France",48.8566,2.3522,"Europe/Paris"),
    ("Bordeaux, France",44.8378,-0.5792,"Europe/Paris"),
    ("Lyon, France",45.764,4.8357,"Europe/Paris"),
    ("Marseille, France",43.2965,5.3698,"Europe/Paris"),
    ("Tarbes, France",43.2329,0.0781,"Europe/Paris"),
    ("Pau, France",43.2951,-0.3708,"Europe/Paris"),
    ("Nantes, France",47.2184,-1.5536,"Europe/Paris"),
    ("Lille, France",50.6292,3.0573,"Europe/Paris"),
    ("Strasbourg, France",48.5734,7.7521,"Europe/Paris"),
    ("Montpellier, France",43.6108,3.8767,"Europe/Paris"),
    ("Nice, France",43.7102,7.262,"Europe/Paris"),
    ("Bruxelles, Belgique",50.8503,4.3517,"Europe/Brussels"),
    ("Genève, Suisse",46.2044,6.1432,"Europe/Zurich"),
    ("Montréal, Canada",45.5019,-73.5674,"America/Toronto"),
    ("Londres, Royaume-Uni",51.5072,-0.1276,"Europe/London"),
    ("New York, États-Unis",40.7128,-74.006,"America/New_York"),
))
def normalized(s):
    return "".join(c for c in unicodedata.normalize("NFKD",s.casefold()) if not unicodedata.combining(c)).strip()
def local_search(query):
    q=normalized(query)
    return [p for p in LOCAL if len(q)>=2 and q in normalized(p.name)]
def parse_results(payload):
    rows=[]
    for r in payload.get("results",[])[:15]:
        try:
            name=", ".join(dict.fromkeys(str(r[k]) for k in ("name","admin1","country") if r.get(k)))
            if name:
                rows.append(Place(name,float(r["latitude"]),float(r["longitude"]),r["timezone"],"Open-Meteo / GeoNames"))
        except (ValueError,TypeError,KeyError):continue
    return rows
def online_search(query):
    query=query.strip()
    if not 2<=len(query)<=120:raise ValueError("Indiquez un nom de ville (2 à 120 caractères).")
    params=urlencode({"name":query,"count":15,"language":"fr","format":"json"})
    request=Request("https://geocoding-api.open-meteo.com/v1/search?"+params,headers={"User-Agent":"pigOracle/0.2.0"})
    with urlopen(request,timeout=8) as response:
        data=json.loads(response.read(1024*1024))
    return parse_results(data)
