# Automatisation de maintenance

## Objectif

Toutes les applications maintenues dans pigOSx doivent recevoir leurs nouvelles versions stables automatiquement, quel que soit le profil de l'utilisateur. Linux Mint et les logiciels de ses dépôts officiels conservent leurs propres mécanismes de maintenance. Les applications Flatpak et les logiciels installés depuis des dépôts tiers approuvés devront également être pris en compte par leur gestionnaire natif.

La vérification sera régulière ; elle ne peut pas garantir une installation à la seconde même de publication si le poste est éteint, hors ligne, occupé, ou si des dépendances sont temporairement indisponibles.

## Infrastructure GitHub

- Le registre `packages.json` énumère uniquement les applications ayant une recette de construction et des tests.
- `tools/build_packages.py` teste et construit deux fois chaque paquet pour vérifier sa reproductibilité. Les paquets de test et stables sont séparés.
- Le workflow `Construction et tests pigOSx` déclenche la construction sur chaque modification et conserve les paquets produits comme artefacts temporaires.
- `tools/build_apt_repo.py` produit un dépôt signé, ses index et une clé publique à partir d'une clé de publication préexistante choisie par son empreinte complète. Sans clé privée et sans paquet dans le canal sélectionné, aucune publication n'est possible.
- La liste des applications à construire et à publier en pilote provient uniquement de `packages.json` : aucune modification du workflow n'est nécessaire pour y ajouter une recette validée. Les paquets pilotes publiés sont immuables. Aucun paquet stable n'est encore admissible au 29 décembre 2026.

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

## Étendre à toutes les personnalisations

Le catalogue doit inclure aussi les paquets de thèmes, icônes, logos, fonds d'écran, menu, dialogues, notifications, écran de démarrage et intégrations de bureau. Un composant partagé peut livrer plusieurs éléments cohérents (par exemple pigStyle). Il n'est pas nécessaire de transformer chaque image en application.

Le suivi de migration est dans [le chantier de centralisation](https://github.com/pigOSx/pigOSx/issues/3). Chaque migration doit partir d'une source autorisée à jour, pas d'un ancien fichier supposé être la dernière version, et respecter les paramètres personnels. Les pilotes nécessitent encore une installation volontaire ; seul le futur canal stable authentifié pourra recevoir des installations automatiques.

## Budget

Garder le dépôt public pour les sources et paquets publiables, les runners Linux standard et les artefacts temporaires. Pas de service payant ni d'augmentation volontaire de quota ; vérifier l'espace avant de publier des ressources volumineuses. Les clés et données personnelles ne sont jamais publiques ; les composants dont le code est privé restent séparés.

## Installation commune sur tous les postes

Le paquet collectif `pigosx-suite` est généré par `tools/build_fleet_bundle.py` à partir de la liste des paquets stables effectivement construits. Chaque publication APT stable exige `--fleet-version X.Y.Z`, un numéro strictement supérieur à la dernière version publique. Le paquet collectif dépend de chaque application stable et de sa version minimale ; l'installation d'une nouvelle version entraîne donc l'installation des nouvelles applications comme leur mise à niveau. Aucun pilote ne peut entrer dans cette suite par ce mécanisme.

Après un amorçage unique et vérifié sur chaque poste (source `/etc/apt/sources.list.d/pigosx.sources` avec `Signed-By`, clé publique vérifiée et préférence APT dédiée au canal officiel), installer `pigosx-suite`. Son timer système vérifie environ toutes les deux heures, y compris si pigHub est fermé. Le service utilise APT, refuse les suppressions, conserve les fichiers de configuration modifiés et n'impose aucun redémarrage. L'utilisateur peut désactiver le timer. Le numéro de suite doit augmenter à chaque publication ; les métadonnées APT sont signées et renouvelées. Le dépôt signé de production et l'amorçage ne sont pas encore actifs.

Les périphériques, résolutions, DPI, disposition des écrans, pilotes, raccourcis propres au clavier et paramètres matériels restent locaux. Les données, identifiants, trousseaux et comptes ne transitent jamais dans ce catalogue. Une installation manuelle hors canal stable ne se réplique pas automatiquement. Les nouvelles applications communes sont installées par publication dans le canal stable, sans action supplémentaire sur chacun des PC.
