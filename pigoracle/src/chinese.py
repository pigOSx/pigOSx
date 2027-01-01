"""Traditional Chinese zodiac by Lunar New Year, not Jan 1 or Li Chun.
New-year dates 1901–2100 from ChineseZodiac.com, CC BY 4.0,
https://chinesezodiac.com/data/chinese-calendar (version 1.0.0).
Only factual dates retained, encoded as MMDD below; French interpretations original.
1900-01-31: Greater China Factbook (2007), calendar table.
"""
from datetime import date
from bisect import bisect_right

_YEARS = ("0131 "+" ".join("""0219 0208 0129 0216 0204 0125 0213 0202 0122 0210 0130 0218 0206 0126 0214 0203 0123 0211 0201 0220 0208 0128 0216 0205 0124 0213 0202 0123 0210 0130 0217 0206 0126 0214 0204 0124 0211 0131 0219 0208 0127 0215 0205 0125 0213 0202 0122 0210 0129 0217 0206 0127 0214 0203 0124 0212 0131 0218 0208 0128 0215 0205 0125 0213 0202 0121 0209 0130 0217 0206 0127 0215 0203 0123 0211 0131 0218 0207 0128 0216 0205 0125 0213 0202 0220 0209 0129 0217 0206 0127 0215 0204 0123 0210 0131 0219 0207 0128 0216 0205 0124 0212 0201 0122 0209 0129 0218 0207 0126 0214 0203 0123 0210 0131 0219 0208 0128 0216 0205 0125 0212 0201 0122 0210 0129 0217 0206 0126 0213 0203 0123 0211 0131 0219 0208 0128 0215 0204 0124 0212 0201 0122 0210 0130 0217 0206 0126 0214 0202 0123 0211 0201 0219 0208 0128 0215 0204 0124 0212 0202 0121 0209 0129 0217 0205 0126 0214 0203 0123 0211 0131 0219 0207 0127 0215 0205 0124 0212 0202 0122 0209 0129 0217 0206 0126 0214 0203 0124 0210 0130 0218 0207 0127 0215 0205 0125 0212 0201 0121 0209""".split())).split()
STARTS=tuple(date(1900+i,int(md[:2]),int(md[2:])) for i,md in enumerate(_YEARS))
ANIMALS=("Rat","Buffle","Tigre","Lapin","Dragon","Serpent","Cheval","Chèvre","Singe","Coq","Chien","Cochon")
ELEMENTS=("Bois","Feu","Terre","Métal","Eau")
ANIMAL_TEXT=(
    "curiosité et sens de l'observation", "constance et patience", "élan et courage",
    "diplomatie et délicatesse", "ambition et imagination", "réflexion et discernement",
    "indépendance et dynamisme", "créativité et harmonie", "souplesse et ingéniosité",
    "franchise, précision et organisation", "loyauté et sens de la justice",
    "générosité, convivialité et recherche de paix",
)
ELEMENT_TEXT=(
    "croissance et capacité à faire évoluer les idées", "enthousiasme et expression",
    "stabilité, pragmatisme et ancrage", "structure, clarté et détermination",
    "écoute, adaptation et profondeur",
)
def zodiac(birth):
    if not date(1900,1,1)<=birth<=date(2100,12,31):
        raise ValueError("Calendrier chinois : dates de 1900 à 2100.")
    idx=bisect_right(STARTS,birth)-1
    year=1900+idx
    animal=(year-4)%12
    stem=(year-4)%10
    element=stem//2
    return {"year":year,"animal":ANIMALS[animal],"element":ELEMENTS[element],
            "polarity":"Yang" if stem%2==0 else "Yin",
            "animal_text":ANIMAL_TEXT[animal],"element_text":ELEMENT_TEXT[element],
            "new_year":STARTS[idx] if idx>=0 else None}

def reading(birth):
    z=zodiac(birth)
    return (f"Zodiaque chinois : {z['animal']} de {z['element']} · {z['polarity']}\n"
            f"Année lunaire {z['year']} (convention du Nouvel An chinois). "
            f"Le {z['animal']} symbolise {z['animal_text']}. L’élément {z['element']} évoque "
            f"{z['element_text']}. Cette association invite à réfléchir à la façon dont ces qualités "
            "peuvent se compléter ou s'équilibrer. Interprétation traditionnelle et symbolique, non prédictive.")

