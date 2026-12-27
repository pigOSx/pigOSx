"""Scenes for the entirely fictional Présipauté, reproducible by seed."""
import hashlib
import random
from episodes import EPISODES, OPENINGS, CLOSERS, AFTERMATH

SECTORS = {
    "laboratoire": "Laboratoire nucléaire et porcin",
    "antenne": "Antenne intergalactique",
    "terrain": "Patrouille rurale",
    "bureau": "Administration présipautaire",
    "cantine": "Cantine et hygiène douteuse",
}
PLACES = ["la grand-rue de Caussens", "le Présimarché", "le Centre de Recherche", "la cantine présipautaire", "la sortie vers Condom", "le PrésiBazar", "la Zone 32", "le local technique d'Energipoue", "la salle des fêtes", "le porte-avions sans mer", "le rond-point imaginaire", "l'ancien local de la météo universelle"]
RANKS = ["CROTTE ALPHA", "PANNE DE BON SENS", "GRAVITÉ LICENCIEUSE", "MARTIEN HUMIDE", "INCLASSABLE MAIS TAMPONNÉ", "GROIN ROUGE", "NUISANCE DIPLOMATIQUE", "DÉMERDAGE MAXIMAL"]
NEW_STAFF = ["Gustave Pétarou, expert fictif en flatulométrie", "Odette Cracamel, cheffe fictive des dossiers collants", "Boris de la Soucoupe, assistant martien", "Zblort-32, stagiaire venu d'une lune inconnue", "Josiane Pissefroid, inspectrice fictive du ridicule", "Norbert Croûton, technicien des fréquences à la graisse"]
SAFE_WITNESSES = ["Firmin Blasquette", "Fulbert Caniveau", "Pr Éléonore Brésin", "Kévin Dubail", "Augustine", "Ginette", "Marcel Vopillo", "Bérangère Lamoule", "Momo Bercier", "La mère Lapluche", "Raymonde Lefort", "Jean-Fifi Delatruie", "Gwenaël Vinci-Leborgne"]

def seed_rng(seed):
    return random.Random(int.from_bytes(hashlib.sha256(str(seed).encode()).digest()[:16], "big"))

def generate(day, sector=None, nonce="jour", canon=None, previous_title=None):
    rng=seed_rng(f"zone32-scenes-v2|{day}|{sector}|{nonce}")
    sector=sector if sector in EPISODES else rng.choice(list(EPISODES))
    candidates=[episode for episode in EPISODES[sector] if episode[0]!=previous_title]
    title,scene,dialogue,twist,options=rng.choice(candidates)
    opening,detail=rng.choice(OPENINGS)
    place=rng.choice(PLACES)
    witness=rng.choice(SAFE_WITNESSES+NEW_STAFF)
    # The vulgar dialogue is attributed to the fictional narrator, not a real person.
    report=f"{opening}, à Caussens. {detail} La permanence du Centre signale l'arrivée de {witness}.\n\n{scene}\n\n{dialogue}\n\n{twist}\n\n{rng.choice(CLOSERS)}"
    context=""
    if canon:
        events=canon.get("events",[])
        characters=canon.get("characters",[])
        if events:
            e=rng.choice(events+events[-min(5,len(events)):])
            context+="\n\nArchive officielle consultée : « "+e["title"]+" ». Rapprochement fictif."
        if characters:
            c=rng.choice(characters+characters[-min(5,len(characters)):])
            context+="\nPersonnage du registre en liaison : "+c["name"]+" ("+c["role"]+")."
    ident=hashlib.sha256(f"v2|{day}|{sector}|{nonce}".encode()).hexdigest()[:14]
    chosen=rng.sample(options,len(options))
    return {
        "id":"z32-"+ident,"date":str(day),"sector":sector,"level":rng.choice(RANKS),
        "title":title,"location":place,"witness":witness,"report":report+context,
        "choices":[{"label":a,"result":r+"\n\n"+rng.choice(AFTERMATH)} for a,r in chosen]
    }

def followup(story, choice, canon=None, nonce="suite"):
    branch=story["choices"][choice]
    successor=generate(story["date"],story["sector"],story["id"]+"|"+str(choice)+"|"+nonce,canon,story["title"])
    successor["report"]="UNE HEURE PLUS TARD — Votre dernière décision (« "+branch["label"]+" ») a mis le village en émoi. "+branch["result"].split("\n\n",1)[0]+"\n\nLe téléphone du Centre n'arrête plus de sonner. Une autre catastrophe fictive s'annonce pendant qu'on essaie encore de se démerder avec la précédente.\n\n"+successor["report"]
    return successor
