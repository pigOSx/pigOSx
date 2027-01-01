"""100% fictional diagnoses and fictional remedies: no system inspection."""
import random
from datetime import date

# Each entry pairs an imaginary anomaly with a matching absurd, harmless remedy.
# All locations, distances, names, observations and scores are fabricated.
ZONES={
"Ordinateur": [
("Cheval de Troie à bascule","Il refuse de démarrer tant qu'on ne lui donne pas du foin numérique.","Lui imprimer un bon de sortie pour le musée du jouet."),
("Souris syndiquée","Votre souris réclame cinq heures de pause et un fromage de fonction.","Nommer le clavier médiateur de la crise et lui remettre un badge miniature."),
("Octet de trop","Un bit solitaire s'est incrusté dans une photo de vacances imaginaire.","Lui aménager un studio de 8 bits avec coin cuisine."),
("Ver de terre numérique","Le disque dur imaginaire a produit son propre compost.","Attribuer au ver un numéro de parcelle et une pelle en carton."),
("Fenêtre mal élevée","Une fenêtre virtuelle claque les portes sans dire bonjour.","Rédiger un règlement de politesse à destination des pixels."),
("Écran atteint de presbytie","Il ne distingue plus un 0 d'un O malgré ses 1 080 lignes imaginaires.","Lui fournir deux lunettes de pixels et un livre en caractères géants."),
("Clavier en pleine crise de foi","Les touches F1 à F12 exigent leur propre chapelle.","Organiser un scrutin pour élire la touche la plus pieuse."),
("Puce électronique en dépression administrative","Elle a reçu un formulaire de 112 pages pour demander un congé de 3 secondes.","Lui offrir un séjour virtuel à la plage du BIOS."),
("Dossier en roue libre","Un dossier présipautaire a rangé ses sous-dossiers par taux de mauvaise foi.","Nommer un classeur ministre de l'Ordre alphabétique."),
("Mot de passe mégalomane","Un mot de passe imaginaire se fait appeler Votre Excellence.","Lui remettre une couronne en papier et une minuscule carte d'identité."),
("Bug de courtoisie terminale","Le terminal imaginaire dit merci à chaque point-virgule.","Lui délivrer une dispense de savoir-vivre en trois exemplaires."),
("Pixels de contrebande","Quarante-deux pixels ont traversé la frontière sans visa pictural.","Les répertorier au ministère de la résolution d'écran."),
],
"Cuisine & frigo": [
("Yaourt au bord du putsch","Un yaourt présipautaire s'autoproclame président du rayon frais.","Lui remettre une écharpe tricolore en carton et convoquer le camembert."),
("Virus de la passoire","Un fantôme de spaghetti a revendiqué les trous de la passoire.","Lui délivrer un permis de circulation circulaire."),
("Concombre non conforme","Il présente une courbure contraire au décret caussensois sur les légumineuses ambitieuses.","Lui attribuer un diplôme d'architecture végétale."),
("Miette mutante","Une miette a développé un projet de micro-État entre deux coussins imaginaires.","Lui reconnaître un territoire de trois millimètres carrés."),
("Œuf de la Zone 32","L'œuf de pigCoucou prétend provenir d'une poule extraterrestre.","Le nommer citoyen d'honneur sans lui demander de justificatif de ponte."),
("Frigo narcissique","Il estime être la personnalité la plus fraîche de la maison.","Lui décerner le prix du meilleur second rôle réfrigéré."),
("Fourchette en arrêt diplomatique","Ses quatre dents ne se parlent plus depuis le dernier repas.","Mandater un petit traité de paix entre les dents 2 et 3."),
("Pot de moutarde nostalgique","Il réclame les années 1980 et refuse de reconnaître 2026.","Lui fabriquer une pochette de cassette et une carte de discothèque."),
("Théière clandestine","Elle fabrique, en imagination, des décrets au lieu du thé.","Lui offrir un tampon en mousse et un carnet de fausses lois."),
("Fromage à QI démesuré","Un camembert présipautaire a gagné la finale des chiffres et des lettres.","Lui remettre le diplôme de docteur en moisissures appliquées."),
("Chocolatine en rébellion","Elle exige un statut de monument historique et deux gardes en pâte feuilletée.","Lui attribuer un musée miniature avec audioguide pour miettes."),
("Glaçon à l'heure d'été","Il refuse de fondre tant que l'administration n'a pas validé son formulaire horaire.","Lui présenter une horloge en papier à deux aiguilles non contractuelles."),
],
"Maison & objets": [
("Coussin sous couverture","Il accumule des missions secrètes depuis le dernier ménage présipautaire.","Le nommer agent spécial du canapé."),
("Réveil à tendance dictatoriale","Il ne respecte aucune grasse matinée, même les jours fériés imaginaires.","Lui remettre le code du travail des oreillers."),
("Pantoufle en cavale","La gauche a demandé l'asile au royaume des chaussettes orphelines.","Organiser un sommet diplomatique sur le tapis."),
("Chaussette pleine de secrets","Un pied imaginaire a caché son testament dans la doublure.","Confier l'affaire au notaire des sous-vêtements."),
("Plante verte influenceuse","Elle publie des selfies de photosynthèse et exige du placement de produit.","Lui proposer un filtre « chlorophylle premium » présipautaire."),
("Aspirateur philosophe","Il s'interroge sur le vide et refuse de comprendre pourquoi son sac en contient.","Lui remettre le prix de métaphysique ménagère."),
("Miroir trop franc","Il a répondu à la question « qui est le plus beau ? » par un silence embarrassant.","Lui apprendre à mentir diplomatiquement avec élégance."),
("Porte de placard procédurière","Elle présente une requête pour vice de charnière et atteinte à sa liberté de fermeture.","Nommer le tiroir juge de paix."),
("Télécommande en grève","Elle réclame le droit de changer elle-même de propriétaire.","Organiser un référendum entre le canapé et la table basse."),
("Brosse à dents rétroactive","Elle exige des indemnités pour 40 ans d'haleine historique présipautaire.","Créer une caisse de retraite miniature pour poils usagés."),
("Rideau théâtral","Il refuse de s'ouvrir avant trois applaudissements et un bouquet.","Lui écrire un programme de spectacle en quatre actes."),
("Lampe de bureau illuminée","Elle a découvert le sens de la vie mais ne veut pas le divulguer à l'interrupteur.","Lui décerner un Nobel présipautaire d'électricité existentielle."),
],
"Voisinage": [
("Clôture trop curieuse","Une clôture imaginaire a demandé un abonnement aux potins du quartier.","Lui envoyer le journal officiel des choses qui ne la regardent pas."),
("Nain de jardin espion","Il détient un dossier de 8 pages sur la croissance mystérieuse des géraniums présipautaires.","Lui délivrer un badge d'agent double en papier."),
("Chien titulaire d'un doctorat","Le chien imaginaire du voisin soutient une thèse sur les chaussettes abandonnées.","Inviter le jury des coussins à assister à la soutenance."),
("Barbecue diplomatique","Un barbecue présipautaire réclame l'ouverture d'une ambassade de la merguez.","Lui reconnaître une immunité grillatoire symbolique."),
("Syndicat des tondeuses","Les tondeuses imaginaires exigent des vacances au mois d'août.","Déclarer la pelouse fonctionnaire stagiaire."),
("Boîte aux lettres mystique","Elle prédit le prochain prospectus circulant dans un rayon de six centimètres.","L'engager comme oracle du service des timbres."),
("Râteau en pleine crise de confiance","Il est persuadé d'être un balai et en souffre administrativement.","Lui délivrer un certificat de polyvalence paysagère."),
("Pot de fleurs surqualifié","Il possède une maîtrise présipautaire de gestion des racines.","Le nommer adjoint au maire des géraniums."),
("Cloche de voisinage non homologuée","Elle sonne en imaginant que quelqu'un a enfin compris son existence.","Lui remettre un agenda des sonneries inutiles."),
("Hérisson candidat aux municipales","Son programme prévoit 45 nouvelles épines budgétaires.","Lui donner une urne à la taille d'un escargot."),
("Palette de bois prétentieuse","Elle refuse le statut de mobilier de jardin sans diplôme de design.","La faire siéger au comité présipautaire de l'art contemporain."),
("Pigeon en télétravail","Il réclame le remboursement de ses déplacements entre deux tuiles imaginaires.","Lui faire remplir une note de frais de miettes."),
],
"Presse & médias": [
("Canard journalistique littéral","Un canard présipautaire a signé un éditorial avec ses pattes mouillées.","Lui attribuer la carte de presse du bassin municipal."),
("Titre en état de grandiloquence","Il comporte sept points d'exclamation et une promesse de fin du monde à midi.","Lui remettre un petit fauteuil et une tisane typographique imaginaire."),
("Publicité qui s'écoute parler","Une réclame présipautaire se félicite elle-même de son pouvoir d'achat.","Lui offrir un miroir publicitaire en carton."),
("Point météo en panne de météo","Un présentateur imaginaire annonce une pluie de formulaires sur le Gers.","Lui fournir un parapluie administratif en papier."),
("Journal de 20 h en avance","Il prétend raconter les nouvelles d'après-demain, avec les excuses de la semaine dernière.","Lui remettre un calendrier à cases interchangeables."),
("Opinion non déclarée en douane","Une rumeur imaginaire transporte trois certitudes et aucun justificatif.","Lui délivrer un visa provisoire pour le royaume du n'importe quoi."),
("Télé-achat atteint de mégalomanie","Une éplucheuse imaginaire prétend résoudre la dette nationale.","Lui offrir un brevet de grille-pain diplomatique."),
("Magazine de chiens savants","Un abonné présipautaire a demandé un supplément spécial croquettes quantiques.","Lui imprimer le sommaire de la revue Galopin et Particules."),
("Mots croisés transdimensionnels","La définition 4 horizontale mène au ministère du vide.","Distribuer gratuitement un alphabet de secours présipautaire."),
("Horoscope fonctionnaire","Il annonce 42 jours ouvrés pour accomplir la destinée du Bélier.","Lui demander un formulaire de réclamation astrale."),
("Bulletin municipal de 800 pages","Il explique très longuement pourquoi rien n'a changé.","Lui attribuer le label « silence administrativement enrichi »."),
("Présentateur en mode pause","Il est resté figé sur un sourire de satisfaction personnelle imaginaire.","Lui offrir un petit miroir et un dictionnaire de l'humilité."),
],
"Bureau & administration": [
("Agrafeuse à tendances féodales","Elle réclame le titre de duchesse du papier perforé.","Rédiger son acte de noblesse au nom de l'agrafe suprême."),
("Tampon officiel non motivé","Il a approuvé un formulaire encore vierge, par flemme d'y réfléchir.","Créer une commission d'étude du vide administratif."),
("Réunion fantôme","Elle possède un compte rendu de 43 pages alors que personne n'est venu.","La déclarer réunion de l'année au grand prix de la productivité nulle."),
("Stagiaire Kévin Dubail en orbite","Son rapport présipautaire a été rendu depuis un satellite qui n'existe pas.","Lui rembourser symboliquement un ticket de métro lunaire."),
("Trombones en grève tournante","Ils n'acceptent de tenir les feuilles qu'un mardi sur quatre.","Leur accorder des vacances en forme de spirale."),
("Formulaire de formulaire","Il demande un formulaire pour obtenir le formulaire qui le justifie.","Créer au ministère du non-sens une dérogation à la dérogation."),
("Calculatrice à trous noirs","Elle soustrait automatiquement les congés imaginaires du budget du café.","Lui remettre une médaille de contabilité absurde."),
("Imprimante en retraite anticipée","Elle a produit trois pages présipautaires et revendique quarante annuités.","Lui décerner une chaise longue en origami."),
("Gobelet de café anobli","Il exige qu'on l'appelle Comte de la Cafetière.","Rédiger son arbre généalogique de grains torréfiés imaginaires."),
("Note de service sans service","Elle interdit formellement de ne pas respecter une interdiction inexistante.","L'archiver au rayon des obligations facultatives."),
("Ascenseur hiérarchique bloqué","Il dessert le 2e sous-sol du classement des bonnes intentions.","Inviter la moquette à passer un entretien de promotion."),
("Dossier à combustion bureaucratique","Il porte 88 tampons imaginaires et n'a toujours pas reçu de réponse.","Lui offrir un petit hamac en papier recyclé."),
],
"Présipauté & Zone 32": [
("Directive du groin inversé","Firmin Blasquette a classé le recto d'un décret présipautaire au verso de son groin.","Former un jury composé de deux enveloppes et d'un trombone."),
("Cochon nucléaire trop brillant","Il émet une lumière de décoration imaginaire et réclame des droits d'auteur.","Le déclarer lampadaire honorifique de la grand-rue."),
("Missive secrète de Zone 32","Une enveloppe présipautaire contient une enveloppe qui contient un doute.","Lui remettre un tampon confidentiel en mousse rose."),
("Raymond de la soucoupe bloquée","Le véhicule de Raymond n'a plus de monnaie présipautaire pour le parking orbital.","Lui attribuer un abonnement intergalactique réservé aux vélos."),
("Décret introuvable","Le ministère de la Contradiction nie officiellement l'existence de sa propre signature.","Publier un communiqué niant le communiqué précédent."),
("Groin tricolore non réglementaire","Il a inversé la droite et la gauche selon une procédure administrative imaginaire.","Convoquer la commission de colorimétrie porcine."),
("Présimarché en surcharge d'humour","La caisse imaginaire accepte les chèques de mauvaise foi.","Lui ouvrir un compte en banque de chocolat virtuel."),
("Borne météo de Kévin","Elle annonce un mois de juin à l'intérieur d'un lundi de décembre.","Appeler le conseil des calendriers qui prennent des vacances."),
("Fuite de secret imaginaire","Le rapport classé secret défense a révélé le nom d'un coussin.","Le promouvoir au grade de colonel de la décoration."),
("Sceau présidentiel en congé","Il refuse de tamponner les après-midi de pluie présipautaire.","Nommer une pomme de terre cachet suppléant."),
("Panne de gravité au CRPN","Un formulaire de rendez-vous imaginaire flotte à 2 cm du bureau.","Lui délivrer un parachute en papier et une médaille de l'air."),
("Présipautaire de mauvaise foi niveau 9","Un décret s'est auto-voté en cachette de l'Académie.","Lui demander de se présenter devant le tribunal des enveloppes."),
],
"Monde lointain": [
("Élevage de glaçons incontrôlé","Des glaçons présipautaires de l'Antarctique ont ouvert une pension pour congélateurs.","Leur attribuer un abonnement imaginaire à la piscine chauffée."),
("Touriste de l'océan profond","Un poulpe présipautaire réclame huit passeports pour huit bras.","Lui fabriquer un carnet de timbres à ventouses."),
("Pingouin surqualifié","Une communauté imaginaire de pingouins a inventé un diplôme en contemplation d'icebergs.","Le faire présider un colloque sur la glissade bureaucratique."),
("Tigre en télétravail","Un tigre présipautaire déclare son rugissement en frais professionnels.","Lui remettre un casque de réunion en carton."),
("Montagne atteinte de modestie","Un sommet lointain imaginaire souhaite être considéré comme un simple tabouret.","Lui décerner la médaille de l'altitude humble."),
("Désert en crise hydraulique administrative","Une dune présipautaire demande un devis pour une baignoire.","Lui offrir un catalogue de piscines intégralement en papier."),
("Bananier en mission d'audit","Il refuse de reconnaître la notion de peau glissante.","Lui attribuer une mission de contrôle de la géométrie des fruits."),
("Bateau de croisière de mouches","Une mouche imaginaire exige une cabine avec vue sur les miettes.","Lui délivrer une mini-carte d'embarquement pour une table présipautaire."),
("Horloge internationale en désaccord","Elle prétend être en avance sur son propre retard.","Lui envoyer un calendrier de rattrapage des secondes perdues."),
("Geyser émancipé","Un geyser présipautaire annonce qu'il ne jaillira plus sans contrat d'artiste.","Lui réserver une scène en papier dans le catalogue national du spectacle."),
("Réverbère en plein Pacifique présipautaire","Il réclame le droit d'éclairer un poisson qui n'a rien demandé.","Le nommer inspecteur honoraire de l'obscurité."),
("Cimetière de stylos-bille","À l'autre bout du monde, mille stylos imaginaires reposent sans capuchon.","Organiser une minute de silence rédactionnel aux frais de l'encrier."),
],
"Cosmos & extraterrestres": [
("Alien enrhumé de l'espace","Un visiteur présipautaire a confondu la voie lactée avec une brioche.","Lui délivrer une licence de pâtisserie orbitale."),
("Soucoupe en infraction de stationnement","Elle occupe deux places virtuelles sur la Lune.","Lui dresser un PV en papier d'aluminium symbolique."),
("Trou noir trop gourmand","Il a avalé le budget présipautaire du service intergalactique de la mauvaise foi.","Lui ouvrir un compte au restaurant de l'antimatière."),
("Mars en déficit de bonne humeur","Une autorité martienne imaginaire demande une livraison urgente de blagues.","Lui transmettre un dictionnaire de grognements rigolos présipautaires."),
("Robot de Saturne dépressif de formulaire","Il a rempli 87 cases pour déclarer une vis mal vissée.","Lui accorder le droit imaginaire de ne rien cocher."),
("Météorite narcissique","Elle exige qu'on l'appelle influenceuse du vide sidéral.","Lui remettre un trophée de gravité en pâte à sel présipautaire."),
("Hologramme de cochon en surchauffe","L'équation du groin a perdu une parenthèse imaginaire.","Nommer le professeur Germain Bique chef du comité des parenthèses."),
("Lune sous surveillance de fromage","Une lune présipautaire est persuadée d'être du brie de luxe.","Lui délivrer une AOP interstellaire provisoire."),
("Poussière cosmique procédurière","Elle demande un acte de naissance pour chacun de ses grains imaginaires.","Lui envoyer un registre d'état civil de 9 milliards de lignes virtuelles."),
("Antenne extraterrestre capte le téléshopping","Un alien présipautaire croit qu'un presse-ail est un artefact sacré.","Le nommer grand prêtre honoraire du presse-ail."),
("Univers parallèle à court de slips","La commission interdimensionnelle des sous-vêtements a égaré son règlement présipautaire.","Lui créer une carte de fidélité au néant, taille universelle."),
("Vaisseau à propulsion de mauvaise foi","Il avance à onze excuses par seconde et recule en réunion.","Lui imposer un contrôle technique fait par une cuillère en bois."),
],
}
PLACES={
 "Ordinateur":["Clavier présipautaire","Bureau virtuel","Sous-dossier imaginaire","Mémoire de mauvaise foi","Centre de calcul inventé"],
 "Cuisine & frigo":["Étage supérieur du frigo imaginaire","Cuisine de démonstration","Fausse arrière-cuisine","Tiroir présipautaire à couverts"],
 "Maison & objets":["Salon de carton","Chambre imaginaire","Placard existentiel","Couloir de démonstration"],
 "Voisinage":["Voisinage présipautaire, rue des Tontons-Potins","Jardin imaginaire de Marcel Vopillo","Lotissement présipautaire des Nains","Maison inventée à deux haies d'ici"],
 "Presse & médias":["Gazette du Groin","Télévision imaginaire de la Présipauté","Journal présipautaire du Vendredi","Édition spéciale inventée"],
 "Bureau & administration":["Bureau présipautaire 32-B","Ministère du Formulaire Inutile","Secrétariat des Grandes Choses Ridicules","Salle de réunion imaginaire"],
 "Présipauté & Zone 32":["Zone 32 · secteur présipautaire","CRPN · service imaginaire","Ministère du Grand N'importe Quoi","Archives présipautaires imaginaires"],
 "Monde lointain":["Antarctique · station présipautaire − 13 800 km","Pacifique · île imaginaire − 11 700 km","Patagonie · village présipautaire − 12 300 km","Japon · station inventée − 9 900 km","Sahara · bureau présipautaire − 2 900 km","Nouvelle-Zélande · port inventé − 19 200 km","Océan Indien · station présipautaire − 8 400 km"],
 "Cosmos & extraterrestres":["Lune · cratère imaginaire − 384 000 km","Mars · laboratoire présipautaire − 225 millions de km","Saturne · service des anneaux − 1,4 milliard de km","Zone 32B · distance non homologuée","Galaxie d'Andromède · secteur présipautaire − 2,5 millions d'années-lumière"],
}
METHODS=["Spectro-groinoscopie","Analyse par mauvaise foi différentielle","Contrôle quantique des absurdités",
         "Baromètre du bon sens inversé","Écho-ridiculométrie","Audit présipautaire de niveau 7",
         "Test du pif algorithmique","Cartographie intersidérale présipautaire","Sondage au tampon électronique",
         "Mesure du ronchonmètre","Auscultation de l'inutile","Méthode Blasquette révisée"]
SCOLDS=[
    "NON MAIS ALLÔ ! Je vous l'avais déjà signalé. On lit les rapports, oui ou non ?",
    "Encore ça ?! Je me tue à faire semblant de travailler et vous, vous recommencez !",
    "Le retour de cette ânerie… J'avais pourtant mis du rouge et tout.",
    "On va y arriver, un jour ? Ce problème avait déjà son propre formulaire !",
    "Je vous préviens : à la prochaine récidive, j'ouvre une commission d'enquête sur votre mug.",
    "ALLEZ, C'EST REPARTI. Quelle belle journée pour râler en silence !",
    "Mais vous avez signé quoi, la dernière fois ? Le bon de commande pour le même problème ?",
    "C'est la {n}e fois ! Mon groin demande une prime de pénibilité.",
    "Je vous avais dit qu'on n'était pas sortis de l'auberge. Voilà le certificat.",
    "Ce n'est plus un bug, c'est un abonnement !",
]
COMMENTS=["Bon, ça n'avance pas, mais au moins ça scanne.","J'en étais sûr. Enfin, presque.","Quelle époque formidable pour un antivirus sans compétence.",
          "Personne n'a demandé ça. Je l'ai trouvé quand même.","Firmin Blasquette décline toute responsabilité imaginaire.",
          "Je note. Je râle. Je classe. Dans cet ordre.","Mince alors, le ridicule atteint une échelle logarithmique.",
          "Attention, j'ai les oreilles qui chauffent.","Le ministère du N'importe Quoi est officiellement prévenu."]
OUTCOMES=["Solution enregistrée au Bureau des conneries.","Une médaille présipautaire a été remise au problème vaincu.",
          "Dossier transmis officiellement au ministère du Classement Définitif.","Tout est réparé, sauf mon caractère.",
          "Correction déclarée conforme par trois experts qui n'existent pas.","Le problème a accepté de ne plus exister pendant au moins une minute.",
          "Remède enregistré sous réserve de la bonne volonté des extraterrestres."]

from catalogue import SCOPES, PATTERNS, SPECIALS
from zlib import crc32

ALL_SCOPE = "Partout, absolument partout"
DEFAULT_SCOPE = "Cet ordinateur"
SCOPE_NAMES = [DEFAULT_SCOPE, ALL_SCOPE] + [name for key,name,_,_ in SCOPES if key != "pc"]
OLD_SCOPE_MAP = dict(zip(ZONES, ["pc","fridge","attic","neighbor","paper","pres","z32","antarctic","mars"]))
NAMES = {key:name for key,name,_,_ in SCOPES}

# Préserver les 108 identifiants historiques et ajouter les nouveaux, sans effacer les récidives.
CATALOGUE=[]
for i,(zone,items) in enumerate(ZONES.items()):
    for j,item in enumerate(items):
        key=f"{i}:{j}"
        places=PLACES[zone]
        CATALOGUE.append((key,OLD_SCOPE_MAP[zone],item,places[crc32(key.encode())%len(places)]))
for scope,name,group,subjects in SCOPES:
    for j,subject in enumerate(subjects):
        for k,(motif,description,solution) in enumerate(PATTERNS[group]):
            ident=f"v2:{scope}:{j}:{k}"
            title=f"{motif} : {subject[0].lower()+subject[1:]}"
            CATALOGUE.append((ident,scope,(title,f"{subject} {description}",solution),name+" (simulation)"))
    for j,item in enumerate(SPECIALS.get(scope,[])):
        CATALOGUE.append((f"v2:{scope}:special:{j}",scope,item,name+" (simulation)"))
ALL_IDS={entry[0] for entry in CATALOGUE}

VERDICTS={
    "Modéré":["Ça passe","C'est bon","Pas glorieux","On survivra","Ridicule mais toléré","RAS, presque","Sans importance","Acceptable","Peut mieux faire","On laisse passer","Bon pour la casse morale","Moche mais légal","À oublier"],
    "Majeur":["À corriger","Nul","Pas terrible","Ça craint","Très moyen","Du grand n'importe quoi","Travail bâclé","Faut se reprendre","Franchement bof","Pas réglementaire","On se moque de qui ?","Bis repetita","Groin contrarié"],
    "Critique":["Catastrophe","On est mal !","Honte intersidérale","ALERTE AU GROIN","Scandale !","Cas désespéré","C'est du lourd","Au secours !","Inadmissible","Grand n'importe quoi","Couenne en péril","Groin en alerte","On touche le fond"],
}
SUMMARY={
    "green": ["Ça passe. De justesse !","Rien de bien sérieux…","C'est bon. Presque normal.","Groin satisfait, pour une fois."],
    "amber": ["Nul. À revoir !","Du boulot en perspective…","Bon, on se reprend !","Un sérieux manque de sérieux."],
    "red": ["CATASTROPHE PRÉSIPAUTAIRE !","ON EST MAL, PATRON !","Niveau de bêtise critique !","La couenne est en alerte !"],
}
SCOLDS += [
    "MAIS BON SANG ! C'est encore vous ? On ne va pas y passer la semaine !",
    "Je l'avais signalé, j'avais même mis une couleur. Vous préférez que je le chante ?",
    "J'ai l'impression de travailler pour les archives du n'importe quoi.",
    "La fois dernière, on avait dit que c'était fini. Vous et la notion de progrès…",
    "Pour la {n}e fois : je ne suis pas un distributeur automatique de patience !",
    "Je vais finir par rédiger mes rapports en lettres de deux mètres.",
    "À ce rythme-là, même le chat va demander une mutation.",
    "Je vous avais fait un joli diagnostic. C'était pour décorer ?",
    "Vous le faites exprès ? Mon ressort de bonne humeur est en train de lâcher.",
    "La présidence exige des explications. Moi aussi, mais je suis un cochon."
]
COMMENTS += [
    "J'annonce ça avec toute la gravité que mon groin peut se permettre.",
    "Je ne sais pas qui a fait ça, mais je lui retire son diplôme imaginaire.",
    "Nul ne peut être partout à la fois. Sauf moi, manifestement.",
    "Le service des absurdités se déclare totalement dépassé.",
    "Bon sang, même le Ministère du Bon Sens a fermé à midi.",
    "On aurait mieux fait de rester couchés, tous les deux.",
    "L'expert a soufflé dans son café. Conclusions formelles.",
    "Le ministère a ouvert une enquête sur sa propre enquête."
]

def grade(results):
    if not results:return "green"
    n=len(results);critical=sum(r["level"]=="Critique" for r in results);major=sum(r["level"]=="Majeur" for r in results)
    if critical/n>=.30:return "red"
    if critical or major/n>=.40:return "amber"
    return "green"

def generate(scope, history, rng=None):
    rng=rng or random.SystemRandom()
    allowed={key for key,name,_,_ in SCOPES if name==scope}
    if scope in (ALL_SCOPE,"Tout l'univers"):allowed=set(NAMES)
    if not allowed:allowed={OLD_SCOPE_MAP.get(scope,"pc")}
    pool=[v for v in CATALOGUE if v[1] in allowed]
    seen=[v for v in pool if history.get(v[0],0)>0]
    new=[v for v in pool if history.get(v[0],0)==0]
    count=min(len(pool),rng.randint(12,16))
    selected=rng.sample(seen,min(len(seen),rng.randint(1,2),count))
    selected+=rng.sample(new,min(len(new),count-len(selected)))
    if len(selected)<count:
        selected+=rng.sample([v for v in pool if v not in selected],count-len(selected))
    rng.shuffle(selected)
    # Trois ambiances de gravité, pour obtenir aussi de vrais bilans verts et orange.
    profile=rng.choices(("good","middle","bad"),weights=(30,43,27))[0]
    weights={"good":(0,20,80),"middle":(9,65,26),"bad":(57,30,13)}[profile]
    results=[]
    for ident,key,(title,why,solution),place in selected:
        visits=int(history.get(ident,0))
        level=rng.choices(("Critique","Majeur","Modéré"),weights=weights)[0]
        results.append(dict(id=ident,zone=NAMES[key],title=title,why=why,solution=solution,place=place,
                            method=rng.choice(METHODS),level=level,verdict=rng.choice(VERDICTS[level]),
                            visits=visits,repeat=bool(visits),
                            comment=rng.choice(SCOLDS).format(n=min(visits+1,9999)) if visits else rng.choice(COMMENTS),
                            code=f"PG-{date.today().strftime('%y%m%d')}-{rng.randint(100,999)}",result=rng.choice(OUTCOMES),fixed=False))
    return results
