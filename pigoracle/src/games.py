"""Grilles aléatoires de format FDJ, sans prédiction ni mise."""
from secrets import SystemRandom
GAMES = {
    "Loto": (5,49,1,10,"Chance"),
    "EuroMillions": (5,50,2,12,"Étoiles"),
    "EuroDreams": (6,40,1,5,"Dream"),
    "Keno": (6,56,0,0,""),
}
NOTICE = ("Grille générée au hasard, sans pouvoir prédictif. Toutes les combinaisons "
          "valides d'un même format sont équiprobables. Aucun gain n'est garanti. "
          "Jeux d'argent réservés aux adultes ; risques de pertes et de dépendance.")
def generate(game, keno_count=6):
    n, maximum, b, bmax, label = GAMES[game]
    if game == "Keno":
        if not 4 <= keno_count <= 10: raise ValueError("Keno : 4 à 10 numéros.")
        n = keno_count
    rng=SystemRandom()
    return sorted(rng.sample(range(1,maximum+1),n)), sorted(rng.sample(range(1,bmax+1),b)), label
def summary(game, numbers, bonus, label):
    return game+" — grille aléatoire\nNuméros : "+", ".join(map(str,numbers))+("\n"+label+" : "+", ".join(map(str,bonus)) if bonus else "")+"\n\n"+NOTICE
