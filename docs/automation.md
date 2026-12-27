# Automatisation de maintenance

## Objectif

Toutes les applications maintenues dans pigOSx doivent recevoir leurs nouvelles versions stables automatiquement, quel que soit le profil de l'utilisateur. Linux Mint et les logiciels de ses dépôts officiels conservent leurs propres mécanismes de maintenance. Les applications Flatpak et les logiciels installés depuis des dépôts tiers approuvés devront également être pris en compte par leur gestionnaire natif.

La vérification sera régulière ; elle ne peut pas garantir une installation à la seconde même de publication si le poste est éteint, hors ligne, occupé, ou si des dépendances sont temporairement indisponibles.

## Infrastructure GitHub

- Le registre `packages.json` énumère uniquement les applications ayant une recette de construction et des tests.
- `tools/build_packages.py` teste et construit deux fois chaque paquet pour vérifier sa reproductibilité. Les paquets de test et stables sont séparés.
- Le workflow `Construction et tests pigOSx` déclenche la construction sur chaque modification et conserve les paquets produits comme artefacts temporaires.
- `tools/build_apt_repo.py` produit un dépôt signé, ses index et une clé publique à partir d'une clé de publication préexistante choisie par son empreinte complète. Sans clé privée et sans paquet dans le canal sélectionné, aucune publication n'est possible.
- Le registre contient pour le moment uniquement pigProfil, canal pilote. Aucun paquet stable n'est encore admissible.

## Mise en service restante

1. Vérifier le paquet pilote sur Linux Mint, puis préparer les recettes des autres applications.
2. Configurer une clé de signature dédiée et son stockage sécurisé, sans la publier dans le dépôt, ni l'envoyer dans une conversation.
3. Configurer l'hébergement HTTPS des archives APT et la publication du canal stable après les tests ; renouveler les métadonnées signées avant leur expiration.
4. Mettre en place un installateur initial qui vérifie la clé de confiance et utilise une source APT dédiée (Signed-By).
5. Sur le poste utilisateur, activer explicitement les mises à jour automatiques, adaptées au gestionnaire officiel de Linux Mint et à l'origine pigOSx. Maintenir les mises à jour officielles et la configuration habituelle de Mint.
6. Intégrer le suivi de versions à pigHub et pigUpdate ; vérifier la compatibilité des applications et préserver les données de l'utilisateur.

## Sauvegardes et changements sensibles

Conserver Timeshift pour les instantanés système. Les données utilisateur doivent être sauvegardées séparément lorsque Timeshift ne les couvre pas. Aucun système de mise à jour ne remplace la vérification des sauvegardes.

Les mises à jour ordinaires des canaux stables peuvent être automatiques. Ne pas engager automatiquement une migration majeure de Linux Mint, remplacer un pilote critique par une série expérimentale, contourner une mise en attente ou imposer un redémarrage sans une politique décidée par l'utilisateur.

Les logiciels autonomes non rattachés à un gestionnaire de paquets devront être migrés ou disposer d'un mécanisme de mise à jour fiable ; ils ne sont pas automatiquement couverts par ce chantier.
