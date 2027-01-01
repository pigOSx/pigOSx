"""Versioned read-only content and local archives, independent of package updates."""
import datetime as dt
import json
import os
from pathlib import Path
import re
import tempfile
import urllib.request
from urllib.parse import urlsplit
from stories import SECTORS, generate, followup as next_episode

VERSION = "0.3.3"
VERSION_DATE = "2027-01-01"
URL = "https://raw.githubusercontent.com/pigOSx/pigOSx/main/pigzone32/content/live.json"
REGISTER_URL = "https://raw.githubusercontent.com/pigOSx/pigOSx/main/pigzone32/content/registre.pdf"
MAX_PDF_BYTES = 10_000_000
GROUP = "https://www.facebook.com/groups/182669237891358"
MAX_BYTES = 2_000_000
ID = re.compile(r"[a-z0-9][a-z0-9-]{0,80}\Z")

def need(condition, message):
    if not condition: raise ValueError(message)

def string(value, maximum=2500, empty=False):
    return isinstance(value,str) and len(value)<=maximum and (empty or bool(value.strip())) and "\x00" not in value

def date(value, empty=False):
    if empty and value=="": return True
    if not isinstance(value,str): return False
    try: return dt.date.fromisoformat(value).isoformat()==value
    except ValueError: return False

def identifier(value): return isinstance(value,str) and bool(ID.fullmatch(value))

def validate_canon(data):
    need(isinstance(data,dict) and set(data)=={"schema_version","revision","source","group_url","characters","events"}, "Registre inconnu")
    need(data["schema_version"]==1 and type(data["revision"]) is int and 1<=data["revision"]<=10**9, "Révision invalide")
    need(string(data["source"],1000) and data["group_url"]==GROUP,"Source invalide")
    chars, events=data["characters"],data["events"]
    need(isinstance(chars,list) and len(chars)<=1000 and isinstance(events,list) and len(events)<=3000,"Registre trop grand")
    seen=set()
    for c in chars:
        need(isinstance(c,dict) and set(c)=={"id","name","role","note"},"Personnage invalide")
        need(identifier(c["id"]) and c["id"] not in seen and string(c["name"],160) and string(c["role"],200) and string(c["note"],1500),"Personnage invalide ou dupliqué")
        seen.add(c["id"])
    eids=set()
    for e in events:
        need(isinstance(e,dict) and set(e)=={"id","title","date","summary","characters","source"},"Événement invalide")
        need(identifier(e["id"]) and e["id"] not in eids and string(e["title"],240) and date(e["date"],True) and string(e["summary"],8000) and string(e["source"],1000),"Événement invalide ou dupliqué")
        need(isinstance(e["characters"],list) and all(identifier(c) and c in seen for c in e["characters"]),"Personnage de fait non référencé")
        eids.add(e["id"])
    return data

def validate_story(s):
    need(isinstance(s,dict) and set(s)=={"id","date","sector","level","title","location","witness","report","choices"},"Dossier invalide")
    need(identifier(s["id"]) and date(s["date"]) and isinstance(s["sector"],str) and s["sector"] in SECTORS,"Dossier invalide")
    for f in ("level","title","location","witness","report"): need(string(s[f],8000 if f=="report" else 400),"Texte invalide")
    need(isinstance(s["choices"],list) and len(s["choices"])==3,"Choix invalides")
    for c in s["choices"]:
        need(isinstance(c,dict) and set(c)=={"label","result"} and string(c["label"],160) and string(c["result"],1500),"Choix invalide")
    return s

def validate_feed(data):
    need(isinstance(data,dict) and set(data)=={"schema_version","edition","canon","daily"} and data["schema_version"]==1 and date(data["edition"]),"Édition inconnue")
    validate_canon(data["canon"])
    daily=data["daily"]
    need(isinstance(daily,list) and len(daily)==7,"Édition incomplète")
    for i, s in enumerate(daily):
        validate_story(s)
        need(s["date"]==(dt.date.fromisoformat(data["edition"])+dt.timedelta(days=i)).isoformat(),"Calendrier incohérent")
    return data

def build_feed(canon, today):
    validate_canon(canon)
    monday=today-dt.timedelta(days=today.weekday())
    daily=[]
    for i in range(7):
        day=(monday+dt.timedelta(days=i)).isoformat()
        used={s["title"] for s in daily}
        for attempt in range(50):
            s=generate(day,nonce=f"edition-{canon['revision']}-{attempt}",canon=canon)
            if s["title"] not in used:break
        daily.append(s)
    return validate_feed({"schema_version":1,"edition":monday.isoformat(),"canon":canon,"daily":daily})

def read_json(p):
    with Path(p).open("rb") as f: content=f.read(MAX_BYTES+1)
    need(len(content)<=MAX_BYTES,"Fichier trop volumineux")
    return json.loads(content)

def write_json(path,value):
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(dir=path.parent,prefix=".zone32-")
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as f:
            json.dump(value,f,ensure_ascii=False,indent=2);f.write("\n")
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)

def bundled_feed():
    p=Path(__file__).with_name("live.json")
    if not p.is_file():p=Path(__file__).resolve().parents[1]/"content/bootstrap.json"
    return validate_feed(read_json(p))

def user_data():
    base=Path(os.environ.get("XDG_DATA_HOME",str(Path.home()/".local/share")))
    return base/"pigzone32"

def cache_path(): return Path(os.environ.get("XDG_CACHE_HOME",str(Path.home()/".cache")))/"pigzone32"/"live.json"

def latest_local():
    bundled=bundled_feed()
    try:
        cached=validate_feed(read_json(cache_path()))
        if (cached["canon"]["revision"]>=bundled["canon"]["revision"]
                and cached["edition"]>=bundled["edition"]
                and (cached["canon"]["revision"]>bundled["canon"]["revision"]
                     or cached["edition"]>bundled["edition"]
                     or all(s["id"].startswith("z32-v3-") for s in cached["daily"]))):
            return cached,"Dernière édition GitHub en cache"
    except (OSError,ValueError,TypeError): pass
    return bundled,"Édition embarquée"

def fetch(current):
    req=urllib.request.Request(URL,headers={"User-Agent":"pigZone32/"+VERSION})
    with urllib.request.urlopen(req,timeout=12) as res:
        loc=urlsplit(res.geturl())
        need(loc.scheme=="https" and loc.hostname=="raw.githubusercontent.com","Hôte inattendu")
        raw=res.read(MAX_BYTES+1)
    need(len(raw)<=MAX_BYTES,"Édition trop volumineuse")
    new=validate_feed(json.loads(raw))
    need(new["canon"]["revision"]>=current["canon"]["revision"] and new["edition"]>=current["edition"],"Édition distante antérieure")
    try: write_json(cache_path(),new)
    except OSError: pass
    return new

def register_page(canon,kind="characters",query="",page=0,page_size=12):
    """Filter without creating a GTK widget per character."""
    import unicodedata
    def clean(s):
        return "".join(c for c in unicodedata.normalize("NFKD",s.casefold()) if not unicodedata.combining(c))
    need(kind in ("characters","events") and type(page_size) is int and 1<=page_size<=50,"Page invalide")
    fields=("name","role","note") if kind=="characters" else ("title","date","summary","source")
    q=clean(str(query).strip())
    names={x["id"]:x["name"] for x in canon["characters"]}
    candidates=canon[kind]
    matches=[item for item in candidates if q in clean(" ".join(item[f] for f in fields)+
        (" "+" ".join(names[k] for k in item.get("characters",[]) if k in names)))]
    if kind=="characters":matches.sort(key=lambda i:clean(i["name"]))
    count=len(matches);last=max(0,(count-1)//page_size);page=min(max(0,int(page)),last)
    return matches[page*page_size:(page+1)*page_size],count,page,last

def pdf_valid(raw):
    return 10 < len(raw) <= MAX_PDF_BYTES and raw.startswith(b"%PDF-") and raw.rstrip().endswith(b"%%EOF")

def register_pdf():
    """Fetch only the published PDF; use a verified local copy when offline."""
    cache=cache_path().with_name("registre.pdf")
    bundled=Path(__file__).with_name("registre.pdf")
    tmp=None
    try:
        req=urllib.request.Request(REGISTER_URL,headers={"User-Agent":"pigZone32/"+VERSION})
        with urllib.request.urlopen(req,timeout=12) as res:
            loc=urlsplit(res.geturl())
            need(loc.scheme=="https" and loc.hostname=="raw.githubusercontent.com","Hôte inattendu")
            raw=res.read(MAX_PDF_BYTES+1)
        need(pdf_valid(raw),"PDF du registre invalide")
        cache.parent.mkdir(parents=True,exist_ok=True)
        fd,tmp=tempfile.mkstemp(dir=cache.parent,prefix=".registre-")
        with os.fdopen(fd,"wb") as file:file.write(raw)
        os.replace(tmp,cache);tmp=None
        return cache,"Registre GitHub actualisé"
    except (OSError,ValueError):
        pass
    finally:
        if tmp is not None:
            try:os.unlink(tmp)
            except OSError:pass
    for p,label in ((cache,"Registre en cache"),(bundled,"Registre embarqué")):
        try:
            with p.open("rb") as file:raw=file.read(MAX_PDF_BYTES+1)
            if pdf_valid(raw):return p,label
        except OSError:pass
    raise OSError("Aucun registre PDF disponible hors connexion")

def daily(feed,today=None):
    today=today or dt.date.today()
    key=today.isoformat()
    for story in feed["daily"]:
        if story["date"]==key:return story,"Édition hebdomadaire"
    return generate(key,nonce="local-jour-"+str(feed["canon"]["revision"]),canon=feed["canon"]),"Génération locale du jour"

def random_story(sector=None,canon=None,previous_title=None):
    import secrets
    return generate(dt.date.today().isoformat(),sector,secrets.token_hex(16),canon=canon,previous_title=previous_title)

def followup(story,choice,canon=None):
    validate_story(story)
    need(type(choice) is int and 0<=choice<3,"Choix invalide")
    import secrets
    return validate_story(next_episode(story,choice,canon,secrets.token_hex(12)))

def read_archive(path=None):
    p=Path(path or user_data()/"archives.json")
    if not p.exists():return []
    data=read_json(p)
    need(isinstance(data,list) and len(data)<=120,"Archives invalides")
    for a in data:
        need(isinstance(a,dict) and set(a)=={"story","choice","saved"},"Archive invalide")
        validate_story(a["story"]);need(type(a["choice"]) is int and 0<=a["choice"]<3 and string(a["saved"],60),"Archive invalide")
    return data

def record(story,choice,path=None):
    validate_story(story);need(type(choice) is int and 0<=choice<3,"Choix invalide")
    p=Path(path or user_data()/"archives.json")
    rows=read_archive(p)
    rows=[a for a in rows if a["story"]["id"]!=story["id"]]
    rows.insert(0,{"story":story,"choice":choice,"saved":dt.datetime.now().astimezone().isoformat(timespec="seconds")})
    write_json(p,rows[:120])
    return rows[:120]
