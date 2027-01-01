"""One original symbolic reflection per civil day; no supernatural prediction."""
import hashlib
from datetime import date

DOORS=(
 ("La lumière","Dans les heures obscures, même une petite lumière a son importance.","Accorde aujourd’hui un geste de gratitude à quelqu’un."),
 ("La paix","Le silence n’est pas vide : il offre de la place à nos pensées.","Prends un instant de calme, sans écran ni précipitation."),
 ("L’étoile","Ce que l’on cherche très loin commence parfois tout près de soi.","Écris une chose qui te donne de l’espoir."),
 ("La fraternité","La bonté se propage souvent sans que l’on en mesure la portée.","Prends des nouvelles de quelqu’un qui compte."),
 ("Le courage","Chaque chemin se découvre en avançant un pas après l’autre.","Choisis un petit objectif réalisable aujourd’hui."),
 ("L’harmonie","Il existe une beauté dans les choses imparfaites et sincères.","Autorise-toi à apprécier une chose ordinaire."),
 ("La connaissance","Une question honnête ouvre davantage de portes qu’une certitude hâtive.","Apprends un fait nouveau, puis partage-le."),
 ("La joie","Le rire est parfois la clochette qui rappelle que la vie est précieuse.","Fais sourire quelqu’un, y compris toi-même."),
 ("L’infini","Le ciel étoilé nous rappelle combien le monde dépasse notre quotidien.","Observe le ciel, même à travers une fenêtre."),
 ("La patience","Les saisons ne se pressent pas, et pourtant elles avancent.","Laisse mûrir une décision qui peut attendre."),
 ("La liberté","La curiosité est un chemin, jamais une obligation de croire.","Accorde-toi la liberté de changer d’avis."),
 ("L’espérance","Il n’est pas nécessaire de connaître tout le chemin pour commencer.","Imagine une petite amélioration pour demain."),
 ("Le pardon","Le passé ne peut être changé, mais la façon de le porter peut évoluer.","Sois indulgent avec toi-même et les autres."),
 ("Le discernement","Une idée peut séduire sans être une vérité. Gardons le cœur ouvert et l’esprit éveillé.","Prends le temps de vérifier ce qui t’interroge."),
 ("Le partage","Les plus beaux dons ne se comptent pas toujours en objets.","Offre un peu de temps ou d’écoute."),
 ("La clochette","Quelque part à Caussens, une petite cloche réveille la joie des questions.","Accorde une place à l’humour et à la tendresse."),
 ("Les chemins","Les rencontres ne racontent pas toutes la même histoire.","Écoute un point de vue différent du tien."),
 ("L’attention","Un instant pleinement vécu est un trésor que nul ne peut emporter.","Respire tranquillement et remarque trois choses autour de toi."),
)

def reading(day):
    digest=hashlib.sha256(("pigOracle-Caussens-2027|"+day.isoformat()).encode()).digest()
    title,thought,action=DOORS[int.from_bytes(digest[:4],"big")%len(DOORS)]
    return {"title":title,"thought":thought,"action":action,"seal":digest[4:8].hex().upper()}
