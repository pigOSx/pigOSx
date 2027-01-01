"""Daily Catholic calendar, Nominis (French Bishops' Conference).
Only the calendar date is sent; no personal data. Cached notices work offline.
"""
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
import json
import os
import re
import tempfile
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen

NOMINIS="https://nominis.cef.fr/json/saintdujour.php"
HOME="https://nominis.cef.fr/"
WEEKDAYS=("lundi","mardi","mercredi","jeudi","vendredi","samedi","dimanche")
MONTHS=("janvier","février","mars","avril","mai","juin","juillet","août","septembre","octobre","novembre","décembre")
# Original summaries of selected fixed celebrations, not a purported complete calendar.
FIXED={
 (1,1):("Sainte Marie, Mère de Dieu","La tradition catholique célèbre la maternité divine de Marie au premier jour de l’année. Le 1er janvier est aussi une journée de prière pour la paix."),
 (1,6):("Épiphanie (date traditionnelle)","La fête rappelle la manifestation du Christ aux nations, symbolisée par la visite des Mages. En France, elle est célébrée un dimanche selon le calendrier liturgique."),
 (2,2):("Présentation du Seigneur","Quarante jours après Noël, la liturgie se souvient de la présentation de Jésus au Temple. Cette fête, appelée Chandeleur, évoque le Christ lumière des nations."),
 (3,19):("Saint Joseph","Époux de Marie, Joseph est présenté dans les Évangiles comme le gardien de Jésus. La tradition chrétienne l’invoque comme patron des familles et des travailleurs."),
 (6,29):("Saints Pierre et Paul","Deux grandes figures des débuts de l’Église. Pierre et Paul ont joué un rôle central dans la transmission de la foi chrétienne."),
 (8,15):("Assomption de la Vierge Marie","Cette solennité catholique célèbre l’entrée de Marie dans la gloire de Dieu. Elle occupe une place importante dans la tradition mariale."),
 (10,4):("Saint François d’Assise","Religieux italien du Moyen Âge, il fonda l’ordre franciscain. Son engagement pour la pauvreté et la fraternité a marqué l’histoire de l’Église."),
 (11,1):("Toussaint","La tradition catholique célèbre tous les saints, connus ou inconnus. Cette solennité rappelle la vocation universelle à la sainteté."),
 (11,11):("Saint Martin de Tours","Ancien soldat devenu évêque de Tours au IVe siècle, Martin est célèbre pour le geste de partager son manteau avec un pauvre."),
 (12,6):("Saint Nicolas","Évêque de Myre dans l’Antiquité chrétienne, Nicolas est associé à la générosité. Sa fête a donné naissance à de nombreuses traditions européennes."),
 (12,8):("Immaculée Conception de Marie","La tradition catholique célèbre Marie préservée du péché originel dès sa conception. Le dogme a été proclamé en 1854."),
 (12,25):("Nativité du Seigneur · Noël","Les chrétiens célèbrent la naissance de Jésus à Bethléem. La fête exprime la joie, l’espérance et le mystère de l’Incarnation."),
 (12,26):("Saint Étienne","Étienne est présenté dans les Actes des Apôtres comme l’un des premiers diacres. La tradition chrétienne le considère comme le premier martyr."),
 (12,27):("Saint Jean, apôtre et évangéliste","La tradition chrétienne associe Jean à l’Évangile qui porte son nom. Sa fête se situe dans l’octave de Noël."),
}

class Plain(HTMLParser):
    def __init__(self):super().__init__(convert_charrefs=True);self.parts=[];self.skip=0
    def handle_starttag(self,tag,attrs):
        if tag in ("script","style"):self.skip+=1
        elif tag in ("br","p","div","li"):self.parts.append(" ")
    def handle_endtag(self,tag):
        if tag in ("script","style"):self.skip=max(0,self.skip-1)
        elif tag in ("p","div","li"):self.parts.append(" ")
    def handle_data(self,data):
        if not self.skip:self.parts.append(data)
def plain(value):
    p=Plain();p.feed(value if isinstance(value,str) else "");p.close()
    return " ".join("".join(p.parts).split())

def french_date(day):
    return f"{WEEKDAYS[day.weekday()].capitalize()} {day.day}{'er' if day.day==1 else ''} {MONTHS[day.month-1]} {day.year}"

def safe_url(url):
    u=urlsplit(str(url))
    return HOME.rstrip("/")+u.path if u.scheme in ("https","http") and u.hostname=="nominis.cef.fr" and u.path.startswith("/contenus/saint/") else HOME

def cache_root():
    return Path(os.environ.get("XDG_CACHE_HOME") or Path.home()/".cache")

def cached(day,base=None):
    base=Path(base) if base is not None else cache_root()
    for app in ("pigOracle","pigmeteo"):
        p=base/app/"ephemeris"/(day.isoformat()+".json")
        try:
            if p.is_symlink() or p.stat().st_size>100_000:continue
            val=json.loads(p.read_text(encoding="utf-8"))
            if val.get("date")==day.isoformat() and isinstance(val.get("name"),str) and val["name"]:
                # Normalize the shared pigMétéo cache and limit third-party excerpts.
                desc=plain(val.get("description"));excerpt=plain(val.get("excerpt"))
                return {"date":day.isoformat(),"name":plain(val["name"])[:150],"notice":" ".join((desc+" "+excerpt).split()[:24]),"url":safe_url(val.get("url")),"source":"Nominis · cache local"}
        except (OSError,ValueError,TypeError,AttributeError):pass
    if (day.month,day.day) in FIXED:
        name,notice=FIXED[(day.month,day.day)]
        return {"date":day.isoformat(),"name":name,"notice":notice,"url":HOME,"source":"Calendrier catholique · notice locale"}
    return {"date":day.isoformat(),"name":"Saint du jour en attente","notice":"La date est disponible hors connexion. La notice sera actualisée dès que Nominis répondra.","url":HOME,"source":"Nominis temporairement indisponible"}

def fetch(day,base=None):
    base=Path(base) if base is not None else cache_root()
    req=Request(NOMINIS+"?"+urlencode({"jour":day.day,"mois":day.month,"annee":day.year}),headers={"User-Agent":"pigOracle/0.2.2","Accept":"application/json"})
    with urlopen(req,timeout=10) as response:
        u=urlsplit(response.geturl())
        if u.scheme!="https" or u.hostname!="nominis.cef.fr":raise ValueError("Source inattendue.")
        raw=response.read(2_000_001)
    if len(raw)>2_000_000:raise ValueError("Réponse trop volumineuse.")
    result=json.loads(raw)["response"];query=result["query"]
    if tuple(int(query[x]) for x in ("annee","mois","jour"))!=(day.year,day.month,day.day):raise ValueError("Date inattendue.")
    saint=result["saintdujour"];name=plain(saint["nom"])[:150]
    if not name:raise ValueError("Fête indisponible.")
    description=plain(saint.get("description"));body=plain(saint.get("contenu"))
    # Short attributed excerpt, not a reproduction of the biography.
    words=(description+" "+body).split();notice=" ".join(words[:24])+("…" if len(words)>24 else "")
    if not notice:notice="La fiche Nominis permet de découvrir son histoire."
    val={"date":day.isoformat(),"name":name,"description":notice,"excerpt":"","url":safe_url(saint.get("lien"))}
    try:
        p=base/"pigOracle"/"ephemeris"/(day.isoformat()+".json");p.parent.mkdir(parents=True,mode=0o700,exist_ok=True)
        fd,tmp=tempfile.mkstemp(dir=p.parent,prefix=".ephemeris-")
        try:
            with os.fdopen(fd,"w",encoding="utf-8") as f:json.dump(val,f,ensure_ascii=False)
            os.replace(tmp,p)
        finally:
            if os.path.exists(tmp):os.unlink(tmp)
        for old in sorted(p.parent.glob("????-??-??.json"),reverse=True)[90:]:
            if old.is_file() and not old.is_symlink():old.unlink()
    except OSError:pass
    return {"date":day.isoformat(),"name":name,"notice":notice,"url":val["url"],"source":"Nominis · Conférence des évêques de France"}
