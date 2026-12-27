# Architecture de distribution

## Situation actuelle

Ce dépôt public centralise les informations de distribution. Il ne contient pas de version stable installable et ne configure aucun poste automatiquement.

Les dépôts des applications peuvent rester privés le temps du développement. Ne jamais copier le dossier personnel, les courriels, les clés ou les configurations utilisateurs dans GitHub.

## Indépendance des mises à jour

Linux Mint reste le socle officiel : conserver ses sources de paquets, son gestionnaire de mises à jour, les pilotes, le noyau et les mises à jour de sécurité. pigOSx ajoute ses propres paquets et une source APT dédiée, sans remplacer ni désactiver les mécanismes de maintenance du système. Les mises à niveau majeures de Linux Mint nécessiteront une vérification de compatibilité de la couche pigOSx.

La livraison vise une image ISO essayable depuis une clé USB ainsi qu'une installation séparée de la couche pigOSx pour les personnes déjà sous Linux Mint. Voir [le plan ISO](iso.md).

## Couverture de la maintenance

L'objectif est d'automatiser la maintenance de tous les logiciels gérés par le système (Linux Mint, paquets pig, Flatpak et dépôts tiers approuvés), dès que les versions stables sont proposées et que les conditions de mise à jour sont réunies. Timeshift reste un filet de sécurité système ; les données personnelles nécessitent leurs propres sauvegardes. Voir [le plan d'automatisation](automation.md).

## Circuit envisagé

1. Développer et tester chaque application sur une branche dédiée.
2. Construire un paquet Debian (.deb) reproductible pour une version donnée de Linux Mint et son architecture.
3. Vérifier les licences et dépendances, tester installation, migration, désinstallation et préservation des données.
4. Sauvegarder la version précédente et publier un paquet immuable avec ses métadonnées de version.
5. Intégrer le paquet dans un dépôt APT dont les métadonnées sont signées avec une clé de publication distincte.
6. Rendre la version stable visible dans le catalogue et dans les Releases.
7. Le poste utilisateur vérifie les mises à jour APT. L'installation automatique des paquets pigOSx nécessite l'activation explicite par l'utilisateur, et une configuration limitée à l'origine officielle pigOSx.

## Engagement de maintenance

Toutes les applications pig distribuées publiquement, quel que soit le profil choisi, devront rejoindre le mécanisme de mise à jour automatique des versions stables. Un utilisateur pourra suspendre l'automatisation. Les versions pilotes restent exclues ; aucune application installée ne doit cesser de recevoir ses mises à jour parce que le profil a changé. La publication d'une nouvelle version stable exige les vérifications, tests, métadonnées et signature nécessaires. Les mécanismes de maintenance Linux Mint restent indépendants et intacts.

## Sécurité et limites

- APT est la source de confiance pour l'authentification des paquets, pas le fichier JSON public.
- La clé de signature privée reste hors du dépôt et du poste client. La clé publique devra être distribuée et son empreinte vérifiée lors de l'installation initiale.
- Utiliser une source APT dédiée avec Signed-By ; ne pas relâcher les vérifications de signature.
- Aucun script téléchargé ne doit être exécuté aveuglément. L'installateur initial ne sera publié qu'après vérification.
- Le mécanisme de mise à jour ne doit pas modifier les données personnelles.
- Prévoir un retour à la version précédente lorsque la compatibilité des données le permet. Ne jamais annoncer une restauration automatique tant qu'elle n'a pas été testée.
- pigRepair, pigHub et pigUpdate devront interagir avec le gestionnaire de paquets sans modifier les règles générales de mise à jour Linux Mint.
- Un canal expérimental séparé ne sera créé qu'une fois le canal stable prêt.
- L'ISO complète est le chantier prioritaire ; sa publication doit respecter les licences, les marques et les limites de l'hébergement.

## Références techniques

- APT archive authentication : https://manpages.debian.org/testing/apt/apt-secure.8.en.html
- Mise à jour automatique Ubuntu : https://ubuntu.com/server/docs/how-to/software/automatic-updates/
- GitHub Releases : https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases
