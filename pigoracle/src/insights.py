"""Original, transparent symbolic readings; never predictions or probabilities."""
from datetime import datetime, date
import unicodedata
import oracle as o
THEMES = (
("Initiative","faire le premier pas, sans tout prendre en charge"),
("Coopération","privilégier l'écoute et la réciprocité"),
("Expression","donner une forme concrète à une idée"),
("Construction","avancer avec méthode et patience"),
("Curiosité","explorer un changement à votre rythme"),
("Harmonie","prendre soin du lien et de vos limites"),
("Réflexion","chercher les informations qui vous manquent"),
("Responsabilité","organiser vos ressources de façon réfléchie"),
("Transmission","faire le tri entre ce qui doit continuer et ce qui peut finir"),
)
def reduce_number(n):
    while n>9:n=sum(map(int,str(n)))
    return n
def birth_date(value):
    dt=datetime.strptime(value.strip(),"%d/%m/%Y").date()
    if not 1900<=dt.year<=2100:raise ValueError("Date hors de la plage 1900–2100.")
    return dt
def life_path(dt):
    return reduce_number(sum(map(int,dt.strftime("%d%m%Y"))))
def name_number(name):
    letters="".join(c for c in unicodedata.normalize("NFKD",name.upper()) if "A"<=c<="Z")
    return reduce_number(sum((ord(c)-65)%9+1 for c in letters)) if letters else None
def numerology(value,name="",year=None):
    dt=birth_date(value); year=year or date.today().year
    life=life_path(dt); personal=reduce_number(sum(map(int,dt.strftime("%d%m")+str(year))))
    parts=[f"CHEMIN DE VIE · {life} — {THEMES[life-1][0]}",
           "Une invitation à "+THEMES[life-1][1]+".",
           f"ANNÉE PERSONNELLE {year} · {personal} — {THEMES[personal-1][0]}",
           "Une piste pour cette année : "+THEMES[personal-1][1]+"."]
    n=name_number(name)
    if n:parts.extend([f"NOMBRE DU PRÉNOM · {n} — {THEMES[n-1][0]}","Selon la correspondance pythagoricienne A=1… I=9, puis répétition."])
    parts.append("Calcul par réduction des chiffres à 1–9. La numérologie est une tradition symbolique.")
    return "\n\n".join(parts)
def compatibility(first,second):
    a,b=birth_date(first),birth_date(second)
    # Date only: deliberately no fabricated ascendant, houses or scores.
    n,m=life_path(a),life_path(b)
    def sun(dt):
        c=o.chart(dt.strftime("%d/%m/%Y"),"","UTC","","")
        return o.SIGNS[o.sign(c["positions"]["Soleil"])]
    return (f"Deux univers · {sun(a)} / {sun(b)} (Soleils indicatifs au midi UTC)\n\n"
            f"Chemins de vie : {n} — {THEMES[n-1][0]} / {m} — {THEMES[m-1][0]}.\n\n"
            f"Premier profil : {THEMES[n-1][1]}.\nSecond profil : {THEMES[m-1][1]}.\n\n"
            "Question à explorer ensemble : qu'est-ce qui vous rapproche, et quelles différences aimeriez-vous mieux comprendre ?\n\n"
            "Lecture par dates seules, sans synastrie complète ni pourcentage de compatibilité. Une relation ne se réduit pas aux signes.")
def natal_text(c):
    sun=o.sign(c["positions"]["Soleil"]); moon=o.sign(c["positions"]["Lune"])
    element={"Feu":"élan, audace et créativité","Terre":"concret, patience et stabilité","Air":"curiosité, dialogue et idées","Eau":"sensibilité, intuition et imagination"}
    parts=[f"Soleil en {o.SIGNS[sun]} : dans la tradition astrologique, l'identité et l'élan vital. Son élément évoque {element[o.ELEMENTS[sun]]}.",
           f"Lune en {o.SIGNS[moon]} : un symbole de la vie intérieure et des besoins affectifs, associé à {element[o.ELEMENTS[moon]]}."]
    if c["asc"] is not None:
        asc=o.sign(c["asc"]);parts.append(f"Ascendant {o.SIGNS[asc]} : la façon symbolique d'entrer en relation avec le monde, ici liée à {element[o.ELEMENTS[asc]]}.")
    else:parts.append("Heure inconnue : Lune indicative, ascendant et maisons non calculés.")
    return "\n\n".join(parts)
