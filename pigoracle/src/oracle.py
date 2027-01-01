"""Astronomical natal chart + explicitly symbolic oracle. No network required."""
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from pathlib import Path
import math
import json
import secrets
import re
import os
import tempfile
import astronomy as ae

SIGNS=("Bélier","Taureau","Gémeaux","Cancer","Lion","Vierge","Balance","Scorpion","Sagittaire","Capricorne","Verseau","Poissons")
GLYPHS="♈♉♊♋♌♍♎♏♐♑♒♓"
ELEMENTS=("Feu","Terre","Air","Eau")*3
MODALITIES=("Cardinal","Fixe","Mutable")*4
BODIES={"Soleil":ae.Body.Sun,"Lune":ae.Body.Moon,"Mercure":ae.Body.Mercury,"Vénus":ae.Body.Venus,"Mars":ae.Body.Mars,"Jupiter":ae.Body.Jupiter,"Saturne":ae.Body.Saturn,"Uranus":ae.Body.Uranus,"Neptune":ae.Body.Neptune,"Pluton":ae.Body.Pluto}
ASPECTS=((0,"Conjonction",8),(60,"Sextile",4),(90,"Carré",6),(120,"Trigone",6),(180,"Opposition",8))
def norm(x):return x%360
def delta(a,b):return (a-b+180)%360-180
def label(x):
    x=norm(x);i=int(x//30);return f"{SIGNS[i]} {x%30:.2f}°"
def sign(x):return int(norm(x)//30)

def birth_utc(day,hour,zone,fold=None):
    """Reject missing/non-existent or ambiguous civil times rather than guess."""
    try: tz=ZoneInfo(zone)
    except (ZoneInfoNotFoundError,ValueError):raise ValueError("Fuseau IANA inconnu (ex. Europe/Paris).")
    try: naive=datetime.strptime(day+" "+hour,"%d/%m/%Y %H:%M")
    except ValueError:raise ValueError("Date JJ/MM/AAAA et heure HH:MM requises.")
    if not 1900<=naive.year<=2100:raise ValueError("Plage prise en charge : 1900–2100.")
    valid=[]
    for f in (0,1):
        a=naive.replace(tzinfo=tz,fold=f);u=a.astimezone(timezone.utc)
        if u.astimezone(tz).replace(tzinfo=None)==naive and u not in valid:valid.append(u)
    if not valid:raise ValueError("Cette heure locale n'existe pas (changement d'heure).")
    if len(valid)==2 and fold not in (0,1):raise ValueError("Heure ambiguë : choisir la première ou la seconde occurrence.")
    return valid[fold or 0] if len(valid)==2 else valid[0]

def astro_time(utc):
    if utc.tzinfo is None:raise ValueError("Heure UTC explicite nécessaire.")
    u=utc.astimezone(timezone.utc)
    return ae.Time.Make(u.year,u.month,u.day,u.hour,u.minute,u.second+u.microsecond/1e6)

def positions(t):
    return {name:ae.Ecliptic(ae.GeoVector(body,t,True)).elon%360 for name,body in BODIES.items()}

def axes(t,lat,lon):
    """Intersect true ecliptic with local horizon (east) and meridian (upper)."""
    if not math.isfinite(lat) or not math.isfinite(lon) or not -89.9<=lat<=89.9 or not -180<=lon<=180:
        raise ValueError("Latitude entre −89,9 et 89,9°, longitude entre −180 et 180°.")
    theta=math.radians(ae.SiderealTime(t)*15+lon);phi=math.radians(lat)
    east=(-math.sin(theta),math.cos(theta),0)
    up=(math.cos(phi)*math.cos(theta),math.cos(phi)*math.sin(theta),math.sin(phi))
    rotation=ae.Rotation_ECT_EQD(t)
    X=ae.RotateVector(rotation,ae.Vector(1,0,0,t))
    Y=ae.RotateVector(rotation,ae.Vector(0,1,0,t))
    dot=lambda v,w:v.x*w[0]+v.y*w[1]+v.z*w[2]
    def intersect(normal,toward):
        a,b=dot(X,normal),dot(Y,normal)
        if math.hypot(a,b)<1e-10:raise ValueError("Intersection indéterminée pour ce lieu et cet instant.")
        ang=math.atan2(-a,b)
        direction=dot(X,toward)*math.cos(ang)+dot(Y,toward)*math.sin(ang)
        if abs(direction)<1e-8:raise ValueError("Angle céleste indéterminé à cet instant.")
        return norm(math.degrees(ang)+(180 if direction<0 else 0))
    return intersect(up,east),intersect(east,up)

def lunar_node(t):
    # Osculating lunar orbital plane from actual geocentric position and
    # a symmetric finite-difference velocity in a single ecliptic frame.
    rot=ae.Rotation_EQJ_ECT(t)
    def vector(when):
        v=ae.GeoVector(ae.Body.Moon,when,False)
        return ae.RotateVector(rot,ae.Vector(v.x,v.y,v.z,t))
    r=vector(t);a=vector(t.AddDays(-.001));b=vector(t.AddDays(.001))
    vx,vy,vz=b.x-a.x,b.y-a.y,b.z-a.z
    hx=r.y*vz-r.z*vy;hy=r.z*vx-r.x*vz
    return norm(math.degrees(math.atan2(hx,-hy)))

def lunar_phase(t):
    angle=ae.MoonPhase(t)
    labels=("Nouvelle Lune","Premier croissant","Premier quartier","Gibbeuse croissante","Pleine Lune","Gibbeuse décroissante","Dernier quartier","Dernier croissant")
    return labels[int((angle+22.5)//45)%8],angle

def aspects(p,q=None):
    pairs=[]
    for i,(a,x) in enumerate(p.items()):
        for j,(b,y) in enumerate((p if q is None else q).items()):
            if q is None and j<=i:continue
            for angle,name,orb in ASPECTS:
                err=abs(abs(delta(x,y))-angle)
                if err<=orb:pairs.append((err,a,name,b))
    return sorted(pairs)

def chart(day,hour,zone,lat,lon,fold=None):
    if hour:
        utc=birth_utc(day,hour,zone,fold);t=astro_time(utc);p=positions(t)
        asc,mc=axes(t,float(lat),float(lon))
        houses=[norm(asc+i*30) for i in range(12)]
        before,after=positions(t.AddDays(-.5)),positions(t.AddDays(.5))
        retro={n:delta(after[n],before[n])<0 for n in p}
        node=lunar_node(t)
        phase,phase_angle=lunar_phase(t)
        eq=ae.Equator(ae.Body.Sun,t,ae.Observer(float(lat),float(lon)),True,True)
        sun_up=ae.Horizon(t,ae.Observer(float(lat),float(lon)),eq.ra,eq.dec,ae.Refraction.Airless).altitude>=0
        fortune=norm(asc+(p["Lune"]-p["Soleil"])*(1 if sun_up else -1))
        points={"Descendant":norm(asc+180),"Fond du ciel":norm(mc+180),"Nœud N. (osculateur)":node,"Nœud S. (osculateur)":norm(node+180),"Part de Fortune":fortune}
        return dict(utc=utc.isoformat(),positions=p,asc=asc,mc=mc,houses=houses,retro=retro,aspects=aspects(p),approx=False,points=points,phase=phase,phase_angle=phase_angle)
    # Unknown time: use midpoint only, mark positions approximate, no ASC/houses.
    utc=birth_utc(day,"12:00",zone);t=astro_time(utc);p=positions(t)
    return dict(utc=utc.isoformat(),positions=p,asc=None,mc=None,houses=[],retro={},aspects=[],approx=True,points={},phase=lunar_phase(t)[0],phase_angle=lunar_phase(t)[1])

def transits(natal,when):
    sky=positions(astro_time(when))
    return sky,aspects(sky,natal["positions"])

CARDS=(
    ("Le Soleil","Clarté, enthousiasme et partage.","Qu'est-ce qui te donne de l'énergie aujourd'hui ?"),
    ("La Lune","Écoute, intuition et incertitude.","Quelle émotion mérite d'être accueillie sans jugement ?"),
    ("L'Étoile","Espoir, patience et confiance.","Quel petit projet mérite ton attention ?"),
    ("La Tempérance","Équilibre, mesure et dialogue.","Comment créer plus d'équilibre dans ta journée ?"),
    ("Le Monde","Accomplissement et ouverture.","Qu'aimerais-tu célébrer ou terminer ?"),
    ("Le Bateleur","Curiosité, initiative et imagination.","Quelle première étape réaliste pourrais-tu essayer ?"),
    ("La Force","Courage tranquille et respect de soi.","Où peux-tu poser une limite avec douceur ?"),
    ("L'Hermite","Réflexion et temps pour soi.","Que pourrais-tu éclaircir en prenant du recul ?"),
    ("La Roue","Changement et adaptation.","Comment rester souple si tes plans évoluent ?"),
    ("La Justice","Lucidité, équilibre et responsabilité.","Quelles informations te manquent avant de décider ?"),
)
# Major arcana are traditional public-domain subjects; readings are original.
CARDS += (
    ("Le Mat","Liberté, nouveau départ.","Quel pas pourriez-vous essayer sans vous engager définitivement ?"),
    ("La Papesse","Intériorité, connaissance.","Qu'avez-vous besoin d'apprendre avant de décider ?"),
    ("L'Impératrice","Création, expression.","Quelle idée demande à prendre forme ?"),
    ("L'Empereur","Structure, limites.","Quelle règle vous aiderait à vous sentir plus libre ?"),
    ("Le Pape","Transmission, valeurs.","Quel conseil fiable pourriez-vous rechercher ?"),
    ("L'Amoureux","Choix, rencontre.","Quelles valeurs souhaitez-vous respecter dans ce choix ?"),
    ("Le Chariot","Direction, engagement.","Quelle direction avez-vous réellement envie de prendre ?"),
    ("Le Pendu","Perspective, pause.","Que verriez-vous en changeant de point de vue ?"),
    ("L'Arcane sans nom","Transition, renouvellement.","Qu'est-ce qui pourrait être laissé derrière vous ?"),
    ("Le Diable","Attachement, liberté.","Quel automatisme souhaitez-vous observer ?"),
    ("La Maison Dieu","Remise en question, reconstruction.","Quelle base solide aimeriez-vous retrouver ?"),
    ("Le Jugement","Bilan, nouvel élan.","Quel enseignement récent souhaitez-vous garder ?"),
)
NATURE_CARDS=(
    ("La Source","Renouvellement et simplicité.","Qu'est-ce qui pourrait alléger cette situation ?"),
    ("Le Chêne","Patience, ancrage et croissance.","Sur quel appui concret pourriez-vous compter ?"),
    ("Le Vent","Mouvement et souplesse.","Quelle autre piste mérite d'être envisagée ?"),
    ("La Montagne","Perspective et endurance.","Quelle petite étape est à votre portée ?"),
    ("La Brebis joyeuse","Camaraderie et douceur.","Qui pourrait partager ce moment avec vous ?"),
    ("La Rivière","Adaptation et passage.","Quelle chose pouvez-vous laisser évoluer sans la forcer ?"),
)
ZONE_CARDS=(
    ("La balise de la Zone 32","Symbole de curiosité et d'exploration.","Quelle question mériterait une observation plus attentive ?"),
    ("Le cochon cosmique","Humour et capacité à changer de perspective.","Que pourriez-vous regarder avec un peu plus de légèreté ?"),
    ("Les clochettes de Caussens","Appel au rassemblement et au dialogue.","Avec qui pourriez-vous échanger pour élargir vos idées ?"),
    ("L'antenne JLV","Métaphore de l'écoute et des signaux ambigus.","Quelles informations pouvez-vous vérifier plutôt que supposer ?"),
    ("Le cercle des étoiles","Plusieurs chemins, plusieurs possibilités.","Quelle possibilité n'avez-vous pas encore envisagée ?"),
)
def draw_oracle(mode,topic,natal=None):
    rng=secrets.SystemRandom()
    deck={"Tarot":CARDS,"Nature":NATURE_CARDS,"Zone 32":ZONE_CARDS}[mode]
    intro={"Tarot":"Tirage symbolique","Nature":"Oracle des éléments","Zone 32":"Signal imaginaire de la Zone 32"}[mode]
    cards=rng.sample(deck,3)
    context=f"Votre Soleil : {SIGNS[sign(natal['positions']['Soleil'])]} (zodiaque tropical).\n\n" if natal else ""
    lines=[intro+" · Trois cartes",context+"Sujet : "+(topic or "Réflexion générale")]
    for role,card in zip(("Ce qui vous accompagne","Ce qui demande votre attention","Une piste à explorer"),cards):
        lines.append(f"{role} — {card[0]}\n{card[1]}\n{card[2]}")
    lines.append("Lecture symbolique, pas une prédiction ni un fait vérifié.")
    return "\n\n".join(lines)

def profile_path():
    root=Path(os.environ.get("XDG_CONFIG_HOME") or Path.home()/".config")/"pigOracle"
    return root/"profiles.json"
def load_profiles(path=None):
    p=Path(path or profile_path())
    if not p.is_file():return {}
    if p.is_symlink():raise ValueError("Fichier de profils non sûr.")
    value=json.loads(p.read_text())
    if not isinstance(value,dict):raise ValueError("Profils invalides.")
    return value
def save_profiles(value,path=None):
    p=Path(path or profile_path());p.parent.mkdir(parents=True,mode=0o700,exist_ok=True)
    if p.is_symlink() or p.parent.is_symlink():raise ValueError("Fichier de profils non sûr.")
    fd,tmp=tempfile.mkstemp(dir=p.parent,prefix=".profiles-")
    try:
        with os.fdopen(fd,"w") as f:json.dump(value,f,ensure_ascii=False,indent=2)
        os.chmod(tmp,0o600);os.replace(tmp,p)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)

TOPICS={
 "relation":("amour","couple","relation","rencontre","sentiment","rupture","mariage","ami"),
 "travail":("travail","emploi","carrière","collègue","projet","entreprise","profession"),
 "argent":("argent","finance","achat","dette","investissement","budget","loterie","loto","gains","pari","jeu","hasard","chance"),
 "sante":("santé","maladie","douleur","médecin","diagnostic","traitement","guérison"),
 "famille":("famille","parent","enfant","frère","sœur","proche"),
}
QUESTIONS={
 "relation":"S'agit-il d'une relation existante, d'une rencontre espérée ou d'une décision à prendre ?",
 "travail":"Quelle est votre situation professionnelle actuelle et quelle évolution recherchez-vous ?",
 "argent":"Cherchez-vous à comprendre une inquiétude, un objectif ou une décision financière ?",
 "sante":"Souhaitez-vous plutôt explorer votre ressenti ou mettre en mots vos inquiétudes ?",
 "famille":"Quel changement ou quelle question concernant vos proches souhaitez-vous éclaircir ?",
 "general":"Quelle situation concrète souhaitez-vous mieux comprendre ?",
}
REFLECTION={
 "relation":"La lecture vous invite à examiner la qualité du dialogue et la réciprocité. Envisagez plusieurs évolutions possibles plutôt qu'un destin imposé.",
 "travail":"La lecture invite à comparer les possibilités, les moyens disponibles et les prochaines étapes concrètes.",
 "argent":"La lecture peut aider à identifier vos préoccupations, mais ne permet pas de prévoir des gains, pertes ou résultats financiers. Vérifiez les chiffres et les risques.",
 "sante":"Une lecture symbolique ne prédit ni maladie ni guérison. Pour toute question médicale, fiez-vous à des informations vérifiées et à un professionnel de santé.",
 "famille":"La lecture invite à écouter les besoins de chacun et à distinguer vos souhaits de ceux de vos proches.",
 "general":"La lecture propose de prendre du recul et de garder plusieurs scénarios ouverts.",
}
def category(topic,answers=()):
    def scan(text):
        text=text.casefold()
        return next((k for k,words in TOPICS.items() if any(re.search(r"\b"+re.escape(w)+r"(?:s|es)?\b",text) for w in words)),"general")
    direct=scan(topic)
    return direct if direct!="general" else scan(" ".join(answers))
def next_question(topic,answers):
    n=len(answers);key=category(topic,answers)
    if n==0:return QUESTIONS[key]
    if n==1:
        if category(topic)=="general" and key!="general":return QUESTIONS[key]
        return {
          "relation":"Qu'est-ce que vous aimeriez pouvoir dire ou recevoir dans cette relation, si vous souhaitez le partager ?",
          "travail":"Qu'est-ce qui vous motive profondément, et qu'est-ce qui vous retient actuellement ?",
          "famille":"Quel besoin aimeriez-vous faire entendre dans cette situation ?",
          "sante":"Qu'est-ce qui pourrait vous apporter un sentiment de soutien dans cette période ?",
          "argent":"Quelle inquiétude ou quel objectif vous semble prioritaire ?",
          "general":"Qu'aimeriez-vous voir évoluer, et qu'est-ce qui vous inquiète le plus ?",
        }[key]
    if n==2:return "Quel horizon vous intéresse : quelques jours, quelques semaines, quelques mois ou plus longtemps ?"
    if n==3:return "Qu'avez-vous déjà essayé ou quelles possibilités envisagez-vous ?"
    if n==4 and key in ("relation","famille","general"):
        return "Y a-t-il un aspect plus intime de cette situation que vous aimeriez explorer, ou préférez-vous le laisser de côté ?"
    return None

def interpret(mode,topic,answers,natal=None):
    k=category(topic,answers)
    base=draw_oracle(mode,topic,natal)
    parts=[base.split("\n\nLecture symbolique")[0],
           "Votre situation : "+(answers[0] if answers else "Non précisée"),
           "Votre attente : "+(answers[1] if len(answers)>1 else "Non précisée"),
           "Horizon : "+(answers[2] if len(answers)>2 else "Non précisé"),
           REFLECTION[k]]
    if len(answers)>4 and answers[4].strip() and answers[4]!="Non précisé":
        parts.append("Ce que vous souhaitez également explorer : "+answers[4]+". Prenez le temps de considérer ce qui vous appartient et ce qui dépend des autres.")
    if len(answers)>3 and answers[3].strip():
        parts.append("Pistes déjà envisagées : "+answers[3]+". Le tirage peut servir d'invitation à les comparer sans précipitation.")
    if natal and not natal["approx"]:
        horizon=answers[2].casefold() if len(answers)>2 else ""
        days=7 if "jour" in horizon else 30 if "semaine" in horizon else 90 if "mois" in horizon else 365 if "an" in horizon else 30
        dt=datetime.now(timezone.utc)+timedelta(days=days)
        _,ts=transits(natal,dt)
        if ts:
            err,a,aspect,b=ts[0]
            parts.append(f"Repère astronomique à l'horizon du {dt.astimezone():%d/%m/%Y} : {a} {aspect.lower()} {b} natal (orbe {err:.2f}°). L'interprétation de ce transit appartient à la tradition astrologique.")
    parts.append("Lecture symbolique personnalisée, non prédictive au sens scientifique. Le choix reste le vôtre.")
    return "\n\n".join(parts)


def horoscope_general(sign_index,when):
    if not 0<=sign_index<12:raise ValueError("Signe inconnu.")
    sky=positions(astro_time(when))
    reference={SIGNS[sign_index]:sign_index*30+15}
    angular=aspects(sky,reference)
    symbol={"Feu":"initiative et créativité","Terre":"stabilité et organisation","Air":"dialogue et idées","Eau":"écoute des émotions et recul"}[ELEMENTS[sign_index]]
    lines=[f"Horoscope général — {SIGNS[sign_index]}",f"Date : {when.astimezone():%d/%m/%Y}","Lecture traditionnelle autour de "+symbol+". Ce thème est commun au signe, pas une carte natale personnelle."]
    if angular:
        lines.append("Configuration indicative vers le milieu du signe : "+", ".join(f"{a} {kind.lower()} {b} ({err:.1f}°)" for err,a,kind,b in angular[:4]))
    lines.append("Une piste pour cette période : choisissez une action modeste et concrète en accord avec vos priorités.")
    lines.append("Positions astronomiques calculées ; horoscope symbolique, non prédictif.")
    return "\n\n".join(lines)

QUICK_TOPICS={
 "Relations et amour":("Rencontre amoureuse","Relation existante","Compatibilité amoureuse","Dialogue dans le couple","Rupture et reconstruction","Amitié et confiance"),
 "Travail et projets":("Évolution professionnelle","Nouvel emploi","Changement de carrière","Projet personnel","Relations avec les collègues","Organisation du travail"),
 "Vie quotidienne et avenir":("Mon avenir","Choix de vie","Nouvelle étape","Déménagement","Voyage","Études et apprentissage","Créativité"),
 "Famille et entourage":("Relations familiales","Parentalité","Entente avec les proches","Retrouvailles","Équilibre entre foyer et travail","Communication"),
 "Finances et objectifs":("Préoccupations financières","Organisation du budget","Projet d'achat","Rapport à l'argent","Objectifs à long terme"),
 "Bien-être et réflexion":("Gestion des émotions","Repos et équilibre","Confiance en soi","Prendre du recul","Recherche de sens","Routine personnelle"),
 "Chance et hasard":("Chance du jour","Loterie et hasard","Saisir une opportunité","Explorer mon rapport au hasard"),
 "Nature et cycles":("Cycle lunaire","Saison et rythme personnel","Éléments naturels","Nouvelle intention","Nature et inspiration"),
 "Mystères de Caussens":("Oracle de la Zone 32","Symboles et rêves","Signal imaginaire","Question à JLV","Mystère personnel"),
}

