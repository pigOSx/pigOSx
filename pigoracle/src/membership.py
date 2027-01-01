"""Voluntary, local Centre membership; no account or external registry."""
from datetime import date
import re
import uuid

CENTRE = "Centre de Recherche Astrologique Alien Catholique Nucléaire et Porcin de Caussens"
ACRONYM = "CRAACNPC"
MOTTO = "La foi, la connaissance et l’infini."
MEMBER_ID = re.compile(r"CRAACNPC-[A-F0-9]{12}\Z")

def valid(profile):
    try:
        return bool(profile.get("member") is True
                    and MEMBER_ID.fullmatch(str(profile.get("member_id","")))
                    and date.fromisoformat(profile["member_since"]))
    except (ValueError,TypeError,KeyError):
        return False

def update(profile, previous, enabled):
    for k in ("member_id","member_since"):
        profile.pop(k,None)
    profile["member"] = bool(enabled)
    if enabled:
        if valid(previous):
            profile["member_id"] = previous["member_id"]
            profile["member_since"] = previous["member_since"]
        else:
            profile["member_id"] = ACRONYM+"-"+uuid.uuid4().hex[:12].upper()
            profile["member_since"] = date.today().isoformat()
    return profile

def display_name(profile):
    return " ".join((str(profile.get("first") or "")+" "+str(profile.get("last") or "")).split()) or str(profile.get("name") or "").strip()

def details(profile):
    if not valid(profile):raise ValueError("Enregistrez votre adhésion volontaire au Centre avant de créer la carte.")
    name=display_name(profile)
    if not name:raise ValueError("Un prénom ou un pseudonyme est requis.")
    return name,profile["member_id"],date.fromisoformat(profile["member_since"]).strftime("%d/%m/%Y")
