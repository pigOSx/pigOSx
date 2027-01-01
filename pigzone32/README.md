# pigZone32 — 0.3.1 pilote

Le Centre de Recherche Nucléaire et d’Insémination Porcine de la Présipauté de Caussens. Une application de l’univers de la Présipauté : dossiers, registre et documents institutionnels. Aucun pilotage d’équipement scientifique.

- Poste de contrôle lunaire bleu nuit, alertes ambre, dialogues détachés et lisibles, boutons à texte repliable, références aux archives dépliables.
- Feuilletons vécus, dialogues ruraux, cinq services, 50 scènes originales à variantes et décisions aux conséquences absurdes. Une décision peut ouvrir une nouvelle scène dans le même secteur.
- Incidents générés localement, même hors connexion. Chaque décision peut être enregistrée dans les archives locales.
- Registre officiel (habitants, faits) distinct des dossiers locaux. Le point de départ vient des archives narratives connues ; ce n'est pas une collecte exhaustive de Facebook.
- Calendrier de sept rapports renouvelé par GitHub le lundi (horaire indicatif). Le client vérifie les données à son ouverture et toutes les heures pendant son fonctionnement ; il renouvelle localement le rapport du jour même si GitHub est indisponible.
- Mises à jour de contenu strictement limitées à des données JSON validées ; aucune commande de l'édition distante n'est exécutée.
- Logo Signature et numéro de version visibles ; paquet Debian, lanceur et intégration automatique au catalogue pigHub.

## Ajouter une publication

Jean publie la plupart des articles préparés dans ChatGPT par copier-coller dans son groupe Facebook. Lorsqu'une publication est **validée**, reporter son contenu et les nouveaux personnages dans le registre commun `content/canon.json` (ou utiliser `tools/zone32_record_post.py`).

Le groupe d'origine est https://www.facebook.com/groups/182669237891358 . L'API Groups historique de Meta a été supprimée en 2024 : aucun collecteur Facebook, aucune authentification Facebook ou récupération automatique des messages du groupe n'est installé. Ne jamais prétendre avoir vérifié une publication qui n'a pas été fournie.

Exemple de fichier à préparer pour un nouveau fait (données d'illustration, pas un fait officiel):

```json
{"event":{"id":"exemple-fait","title":"Titre validé","date":"2026-12-27","summary":"Résumé exact de la publication validée.","characters":["kevin"],"source":"Article validé par Jean"},"new_characters":[]}
```

`python3 tools/zone32_record_post.py fichier.json` ajoute la fiche et incrémente la révision, sans modifier les faits précédents. Nouveaux personnages : liste d'objets `id,name,role,note`. Les fiches historiques peuvent avoir une date inconnue (chaîne vide). Le workflow de contenu se déclenche sur la modification du registre sur main ; il reconstruit le flux narratif. Le prochain contrôle de pigZone32 rapatrie l'édition. Les nouveaux faits et personnages sont ensuite sélectionnés comme liaisons narratives par le moteur local.

## Installation et mise à jour

Installer le paquet pilote .deb avec APT sur Linux Mint. Lancer `pigzone32` depuis le menu ou pigHub. `pigzone32 --rapport` affiche le rapport en terminal ; `pigzone32 --version` donne la version.

La distribution des **nouvelles versions du programme** reste pilote, en attendant le dépôt APT de production signé. Les nouvelles **histoires et fiches du registre** sont déjà renouvelées indépendamment du paquet. Aucune modification du système, aucun accès root à l'exécution, aucune transmission des archives privées. Le fichier bootstrap.json est figé pour cette version du paquet ; les éditions distantes ne changent pas le binaire du paquet.

La version 0.3.1 intègre la publication automatique du paquet pilote par le circuit commun. Elle ne modifie ni les histoires ni les archives utilisateur.


## Registre permanent des habitants (2027)

La Présipauté compte officiellement **700 habitants**. Le registre ne recense que les
personnages de l’actualité et des récits, anciens et nouveaux ; les autres membres
des familles seront ajoutés lorsqu’ils feront leur apparition. Le Président a
validé l’ensemble des renseignements au 1er janvier 2027. Le cochon aux lauriers
verts demeure l’emblème officiel.

À chaque création validée ou demandée par Jean, ajouter la fiche à
`pigzone32/content/canon.json` sans remplacer ni supprimer les identifiants
historiques. Les fiches portent `id,name,role,note` ; le champ note contient
les trois lignes `Âge : …`, `Rubrique : …`, `Notice : …`. Âge inconnu :
« Non renseigné ». Pour ajouter un personnage sans événement :
`python3 tools/zone32_register_character.py nouvelles-fiches.json` avec une
liste d'objets `id,name,age,section,role,note`. La révision doit augmenter ;
la validation refuse les doublons.

Le workflow de GitHub reconstruit le PDF à partir de cette seule source au
changement du canon. Le flux JSON et le registre PDF sont distribués en
lecture seule. Dans pigZone32, « Registre officiel » affiche les habitants et
faits, avec le bouton « Ouvrir le registre PDF ». Le PDF téléchargé, ou celui
fourni avec le paquet si le réseau est indisponible, s'ouvre dans le lecteur local.
Les habitants des dossiers générés localement ne deviennent pas officiels
sans décision éditoriale ; aucune donnée locale n'est envoyée à GitHub.

## CERFA officiels (0.3.3)

Les dossiers du jour et des archives disposent d’un bouton de génération
de CERFA présipautaire. Le bureau « CERFA officiels » propose aussi des modèles
indépendants des histoires. Choisir le remplissage dans pigZone32 ou
l’ouverture d’un PDF vierge à imprimer. Les PDF vierges sont interactifs
dans les lecteurs compatibles ; on peut donc les remplir et les enregistrer
numériquement, ou les imprimer pour une saisie manuscrite.

Chaque création reçoit une référence unique. Le PDF et son index SQLite
restent dans le dossier XDG local de pigZone32 / cerfa, sans purge ni limite
logicielle (hors espace disque). La recherche et les pages ne limitent pas
la taille de l'archive. Remplir une copie préserve le document antérieur.
Aucune donnée de formulaire n’est envoyée sur GitHub ou Internet.
Le registre des habitants est paginé afin de ne pas créer des centaines
de cartes GTK dans un unique viewport.

## Catalogues d’État (0.3.6)

Le nouveau menu « Catalogues d’État » propose les cinq magasins : Présimarché,
Pigloo, Pigazar, La PrésiBazar et PIGOUJOU. Chaque enseigne dispose d'un
assortiment propre et d'éditions PDF avec trois offres variables. Chaque création
possède une référence unique et reste dans le dossier XDG local `pigzone32/catalogues`.
Aucune purge automatique : rechercher par enseigne et parcourir les pages
permet d'ouvrir et d'imprimer toutes les éditions. Les catalogues sont générés
hors connexion ; ils ne sont pas envoyés à GitHub et ne sont pas synchronisés
entre les machines. Les deux PC reçoivent le même programme de génération.
