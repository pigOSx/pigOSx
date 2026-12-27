"""Fictional, locally generated absurd reports. No real-world instructions."""
import hashlib
import random

SECTORS = {
    "laboratoire": "Laboratoire nucléaire et porcin",
    "antenne": "Antenne intergalactique",
    "terrain": "Patrouille rurale",
    "bureau": "Administration présipautaire",
    "cantine": "Cantine et hygiène douteuse",
}
# Each category has its own objects, symptoms and consequences.
# Keep the new fiction distinct from the historical canon.
BANK = {
"laboratoire": {
"objects": ["un cochon phosphorescent de 3 grammes", "une crotte en forme de planète Saturne", "un bocal de morilles syndiquées", "un intestin capable de prédire le loto des cochons", "un réacteur de pâté à l'antimatière imaginaire", "un squelette de dindon à trois nombrils", "un groin qui parle couramment le gascon", "un microscope avec un trou du cul à la place de l'oculaire"],
"symptoms": ["a exigé un certificat de non-porcinité", "a pondu un bulletin de salaire et six œufs mous", "a fait fondre un diplôme de physique par la seule pensée", "a inversé le haut et le bas des toilettes du personnel", "a développé une allergie au mot 'youpie'", "a transpiré de la moutarde et de la mauvaise foi", "a émis un pet de couleur juridiquement indéterminée", "a reconnu son père dans une tranche de jambon"],
"findings": ["Les mesures sont en kilogrammes de connerie par seconde.", "Le témoin de contrôle a lui-même déposé un préavis de grève.", "Le test est concluant à condition de lire le graphique à l'envers.", "Le Nobel a refusé de venir, prétextant une odeur suspecte.", "Le phénomène défie les lois de la physique et du bon goût.", "Le résultat est tellement nul qu'il devient scientifiquement remarquable."],
"actions": [("Interroger le spécimen", "Le spécimen exige une indemnité kilométrique en tranches de saucisson."), ("Appliquer le protocole fictif 32-B", "Le dossier se reproduit spontanément dans l'armoire des archives."), ("Saisir le Conseil scientifique", "Les chercheurs concluent à un déficit aigu de bon sens."), ("Déclarer la découverte historique", "Une plaque de bronze apparaît sur la cuvette des WC.")],
},
"antenne": {
"objects": ["une soucoupe volante à pédales", "un Martien muni de trois cartes Vitale", "un message codé dans un prout cosmique", "une ambassade extraterrestre gonflable", "un satellite qui diffuse uniquement la météo des bouses", "une planète en forme de culotte", "un diplomate de la galaxie du Cassoulet", "une sonde à fromage frais"],
"symptoms": ["a réclamé une place de parking réservée aux cornichons", "a voulu épouser le rond-point", "a répondu 'merde' à toutes les fréquences", "a déposé une demande de nationalité dans une boîte à œufs", "a pris la mairie pour une borne de recharge à chiasse", "a déclaré la Terre trop conne pour être envahie", "a transmis le bruit d'une chasse d'eau en 87 langues", "a envoyé une réclamation à la Lune pour tapage nocturne"],
"findings": ["Le traducteur martien ne connaît que les jurons et les noms de charcuterie.", "Le radar ne détecte que des trucs qui n'existent pas.", "L'ambassade spatiale a provisoirement été déplacée dans un pot de chambre.", "La négociation intergalactique est suspendue pour cause de digestif.", "L'objet a franchi la vitesse de la honte.", "La galaxie demande le remboursement de son billet retour."],
"actions": [("Ouvrir le canal diplomatique", "La réponse est : 'Votre interlocuteur est actuellement aux chiottes.'"), ("Envoyer un ambassadeur fictif", "Le protocole d'accueil prévoit désormais deux groins par personne."), ("Traduire le signal", "Le message est une recette de lasagnes pour habitants de Neptune."), ("Classer secret cosmique", "Le dossier est si secret que le placard nie son existence.")],
},
"terrain": {
"objects": ["un escabeau sauvage en rut administratif", "une colonie de gambas en pantoufles", "un morse du Gers à béret traditionnel", "une bouse avec GPS intégré", "une brouette qui fait des dépressions saisonnières", "un clocher qui miaule en occitan", "un canard sans permis de canarder", "une vache qui se prend pour un parcmètre"],
"symptoms": ["a traversé la rue à reculons en chantant", "a demandé le droit de vote aux vers de terre", "a séquestré un formulaire de stationnement", "a distribué des PV à des nuages", "a organisé un bal clandestin de limaces", "a sonné les cloches avec son nombril", "a réclamé un abonnement illimité aux chiottes publiques", "a considéré la boue comme une monnaie officielle"],
"findings": ["Trois témoins ont vu le phénomène, dont un qui n'était pas né.", "Le GPS indique que Caussens se situe désormais derrière le frigo.", "La patrouille a retrouvé un indice dans un ancien pot de cornichons.", "Les pigeons refusent toute déclaration sans leur avocat.", "L'enquête a été interrompue par une panne générale de neurones.", "L'analyse du terrain révèle une forte concentration de n'importe quoi."],
"actions": [("Envoyer une patrouille imaginaire", "Elle revient avec un escabeau en laisse et des nouvelles de Mars."), ("Recueillir un témoignage", "Le seul témoin fiable est une vieille poule qui n'a rien vu."), ("Mettre un panneau", "Le panneau réclame une prime de pénibilité."), ("Déclarer la zone protégée", "La zone protégée demande à être protégée de sa protection.")],
},
"bureau": {
"objects": ["un formulaire Cerfa à 111 pages", "un tampon présipautaire qui tamponne tout seul", "un décret rédigé par un intestin de porc savant", "une chaise de réunion en arrêt de travail", "un ordinateur qui calcule la TVA sur les pets", "un dossier dont le contenu s'est mis en slip", "une agrafeuse titulaire du baccalauréat", "un budget imprimé sur du papier toilette"],
"symptoms": ["a déposé plainte contre une virgule", "a demandé quatre autorisations pour aller pisser", "a déclaré dimanche jour ouvrable sur Pluton", "a refusé une signature parce qu'elle sentait le camembert", "a créé un ministère du foutage de gueule", "a viré sa propre page de garde", "a été élu à l'unanimité par les trombones", "a rendu obligatoire le port du caleçon par les photocopieuses"],
"findings": ["Le document est conforme, sauf aux lois, à la grammaire et à la réalité.", "Une réunion de trois heures a permis de décider d'une prochaine réunion.", "La commission approuve le vide intersidéral à la majorité absolue.", "Le formulaire n'a été validé qu'après avoir été retourné par son anus métaphorique.", "Le service juridique confirme qu'il ne comprend rien mais que c'est légal dans le jeu.", "Le dossier sera traité dès que le dossier de traitement aura été traité."],
"actions": [("Convoquer une commission", "Elle crée une sous-commission chargée de choisir ses chaises."), ("Tamponner le dossier", "Le tampon réclame une prime pour travail odorant."), ("Signer un décret imaginaire", "La loi est entrée en vigueur dans une dimension parallèle."), ("Archiver dans la corbeille", "La corbeille a déposé un recours hiérarchique.")],
},
"cantine": {
"objects": ["un flan aux crottes de licorne imaginaires", "une soupe de chaussettes de Martien", "un boudin qui appelle sa mère", "un yaourt à l'arôme de vestiaire oublié", "une assiette de morilles qui insultent le serveur", "un gâteau d'anniversaire pour le caca du Président", "une huître synthétique à la voix de ténor", "un jambon sans jambes, sans bon et sans avenir"],
"symptoms": ["a revendiqué son diplôme de gastro-entérologie", "a dansé sur la table avant d'être servi", "a donné une conférence sur la diarrhée quantique", "a exigé d'être déclaré légume d'utilité publique", "a rédigé son propre menu et refusé de se manger", "a provoqué une manifestation de nappes en papier", "a demandé un remboursement en papier hygiénique", "a changé d'odeur à chaque compliment"],
"findings": ["Le chef distingue quatre saveurs : salé, sucré, amer et 'putain mais c'est quoi ?'.", "L'inspecteur a attribué une étoile Michelin à l'éponge, pas au repas.", "La cantine affirme que le goût est un concept bourgeois.", "La recette est fictive, même l'assiette n'en veut pas.", "Un échantillon a demandé un changement de famille biologique.", "Le menu a été classé dans la catégorie 'on aurait préféré ne pas savoir'."],
"actions": [("Convoquer le jury gastronomique", "Le jury décerne le Grand Prix du Dégoût Présipautaire."), ("Appeler le service d'hygiène fictif", "Le laboratoire réclame un dessert pour faire passer l'enquête."), ("Retirer le menu imaginaire", "Le menu s'est caché derrière le mot 'végétarien'."), ("Publier le résultat culinaire", "Le critique martien demande la recette de l'extincteur à nausées, objet entièrement inventé.")],
}}
PLACES = ["la grand-rue de Caussens", "le Présimarché", "le Centre de Recherche", "la cantine présipautaire", "la sortie vers Condom", "le PrésiBazar", "la Zone 32", "le local technique d'Energipoue", "la salle des fêtes", "le porte-avions sans mer", "le rond-point imaginaire", "l'ancien local de la météo universelle"]
RANKS = ["CROTTE ALPHA", "PANNE DE BON SENS", "GRAVITÉ LICENCIEUSE", "MARTIEN HUMIDE", "INCLASSABLE MAIS TAMPONNÉ", "GROIN ROUGE", "NUISANCE DIPLOMATIQUE"]
NEW_STAFF = ["Gustave Pétarou, expert fictif en flatulométrie", "Odette Cracamel, cheffe fictive des dossiers collants", "Boris de la Soucoupe, assistant martien", "Zblort-32, stagiaire venu d'une lune inconnue", "Josiane Pissefroid, inspectrice fictive du ridicule", "Norbert Croûton, technicien des fréquences à la graisse"]
SAFE_WITNESSES = ["Firmin Blasquette", "Fulbert Caniveau", "Pr Éléonore Brésin", "Kévin Dubail", "Augustine", "Ginette", "Marcel Vopillo", "Bérangère Lamoule", "Momo Bercier", "La mère Lapluche", "Raymonde Lefort", "Jean-Fifi Delatruie", "Gwenaël Vinci-Leborgne"]
def seed_rng(seed):
    return random.Random(int.from_bytes(hashlib.sha256(str(seed).encode()).digest()[:16], "big"))

def generate(day, sector=None, nonce="jour", canon=None):
    rng=seed_rng(f"zone32-2026-v1|{day}|{sector}|{nonce}")
    sector=sector if sector in BANK else rng.choice(list(BANK))
    b=BANK[sector]
    obj=rng.choice(b["objects"])
    symptom=rng.choice(b["symptoms"])
    place=rng.choice(PLACES)
    witness=rng.choice(SAFE_WITNESSES+NEW_STAFF)
    finding=rng.choice(b["findings"])
    ident=hashlib.sha256(f"{day}|{sector}|{nonce}".encode()).hexdigest()[:14]
    chosen=rng.sample(b["actions"],3)
    context=""
    if canon:
        events=canon.get("events",[])
        characters=canon.get("characters",[])
        if events:
            # Give recent additions more chances of returning in future fiction.
            e=rng.choice(events+events[-min(5,len(events)):])
            context+="\n\nArchive officielle consultée : « "+e["title"]+" ». Le Centre tente un rapprochement fictif avec ce dossier."
        if characters:
            c=rng.choice(characters+characters[-min(5,len(characters)):])
            context+="\nPersonnage du registre en liaison : "+c["name"]+" ("+c["role"]+")."
    return {
        "id":"z32-"+ident,"date":str(day),"sector":sector,"level":rng.choice(RANKS),
        "title":obj.capitalize()+" "+symptom,
        "location":place,"witness":witness,
        "report":f"Signalement reçu — secteur : {place}. Selon le scénario fictif du jour, {obj} {symptom}. {finding}\n\nResponsable de permanence : {witness}. Le bureau du Président attend une décision, de préférence avant l'apparition d'un deuxième problème encore plus con."+context,
        "choices":[{"label":a,"result":r} for a,r in chosen]
    }
