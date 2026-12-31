# pigInstall — installateur complet

Objectif : permettre à quelqu'un utilisant Windows de passer sur Linux Mint + pigOSx via un parcours unique, depuis le dépôt officiel, sans installation séparée manuelle des modules pig.

## Produit prévu

Une image ISO officielle de pigOSx basée sur une version prise en charge de Linux Mint Cinnamon, intégrant la couche pigOSx, pigProfil et les applications validées. En mode live, l'utilisateur peut essayer le système avant de l'installer. L'installateur graphique issu du socle Mint doit proposer explicitement le choix du disque et de la méthode d'installation, avec sauvegarde préalable.

L'image cible d'abord les PC Intel/AMD 64 bits. Ni l'effacement automatique du disque Windows ni la compatibilité universelle ne sont promis.

Le système conserve les dépôts, pilotes et mécanismes de mises à jour Linux Mint. pigOSx ajoute ses propres paquets signés et le catalogue central. Une fois la publication signée active, le premier démarrage proposera l'activation des mises à jour automatiques, selon les modalités et précautions documentées.

## Navigateurs de Couenne

- **pigFirefox est le navigateur par défaut sur une installation neuve** : Firefox avec le thème, le logo et les personnalisations pigOSx, sans compromettre la sécurité ou les mises à jour du moteur.
- **Vivaldi reste préinstallé, personnalisé aux couleurs pigOSx**, disponible en navigateur secondaire. L'utilisateur peut le choisir comme navigateur par défaut, ou choisir un autre navigateur.
- Les mises à jour du navigateur et celles de sa personnalisation restent indépendantes. Les profils, favoris, extensions et données personnelles sont préservés.
- Sur une mise à niveau de pigOSx, respecter le navigateur déjà choisi par l'utilisateur ; ne pas réimposer pigFirefox à chaque démarrage ou mise à jour.
- Qualifier les liens HTTP/HTTPS et HTML ouverts depuis pigMail et les autres applications, ainsi que l'ajout d'un rendez-vous au calendrier Google depuis Doctolib, sans lancement forcé de Vivaldi ni multiplication de fenêtres par un lanceur mal configuré. Tester le changement de navigateur par défaut et la persistance après redémarrage.

Ces navigateurs et leur intégration ne sont pas encore inclus dans le bundle de six paquets pilotes.

## Calendrier et comptes en ligne

Le moteur de reconstruction Couenne (depuis 0.2.1) installe automatiquement `gnome-online-accounts-gtk` avant les applications. L’étape **Comptes en ligne** est relançable séparément ; elle respecte les comptes déjà configurés et ne demande jamais de jeton ou de mot de passe pendant l’installation. Dans pigCalendar, l’utilisateur ajoute explicitement son compte Google et autorise Calendrier. Les rendez-vous ajoutés depuis Doctolib dans Google Agenda apparaissent ensuite via la synchronisation, sous réserve de l’autorisation et du compte choisi. Cette procédure a été validée sur les deux postes Mint 27 de test. La dépendance est également prévue dans le pilote monofichier.

[Source du moteur de reconstruction](../piginstall/full/__main__.py) : le ZIP complet nécessite les ressources applicatives autorisées, dont certaines sont privées (pigMail). Aucun compte, secret, code de pigMail ni ZIP privé n’est publié dans ce dépôt public. L’installateur public complet reste à qualifier avant diffusion.

## Icônes de pigHub

Couenne 0.2.2 applique automatiquement le [correctif Signature validé](../piginstall/full/pigHub-Icones-1.0.py) après l’installation des applications. Les 18 icônes génériques approuvées sont intégrées à la banque de pigHub ; elle est prioritaire pour les applications correspondantes et le logo à quatre points remplace l’ancien dans l’en-tête. Les autres applications gardent leurs propres icônes. Les fichiers modifiés sont sauvegardés, la correction est idempotente et ne modifie ni les comptes ni le thème. Si pigHub est ouvert, fermer le Hub puis relancer uniquement l’étape `--only "Icônes pigHub"`. La banque ne contient aucune donnée personnelle ni configuration du poste de référence.

## pigMail : dépendances complètes et protection réelle

Depuis Couenne 0.2.3, l’étape `Dépendances pigMail` installe les bibliothèques nécessaires au client natif : GTK et Cairo, WebKitGTK, EDS et son interface OAuth, le trousseau Secret Service, les certificats, le rendu des images et PDF, ainsi que l’intégration au bureau. La vérification utilise le Python système et contrôle les imports et exécutables avant que pigMail puisse être installé. Les comptes existants demeurent locaux ; aucune autorisation chez un fournisseur n’est effectuée automatiquement. L’étape est relançable séparément avec `--only "Dépendances pigMail"` et l’installation de pigMail la vérifie aussi. Les options Grammalecte, DKIM, détection MX, sons et partage KDE Connect sont préparées si nécessaires et disponibles dans les dépôts actifs ; leur absence est signalée sans empêcher la messagerie de démarrer. Aucune source APT supplémentaire n’est ajoutée et aucun paquet supprimé.

L’étape distincte `Antivirus réel ClamAV` installe `clamav` et `clamav-freshclam`, vérifie l’outil d’analyse et démarre le service de mise à jour des signatures. La première base doit être téléchargée avant de pouvoir analyser. Le scanner est utilisable à la demande ; il ne s’agit pas d’une protection en temps réel ni d’une garantie de sécurité. Aucune suppression, quarantaine ou modification de compte n’est automatisée. pigMail peut utiliser ce moteur comme complément lorsque l’utilisateur active l’option correspondante. Le logiciel satirique pigAntivirus reste distinct. L’interface graphique de gestion d’un antivirus réel n’est pas encore incluse.

## Pilote matériel et installation monofichier

Un [premier pilote technique pigInstall](../piginstall/README.md) existe sur la branche de développement : diagnostic matériel sans modification par défaut, profil d’affichage conseillé, et construction d’un fichier Python intégrant les six paquets pilotes disponibles. Ce pilote ne contient pas encore toute la suite et ne remplace ni l’ISO, ni l’installateur de Mint, ni le futur dépôt APT signé.

## État de l’ISO

La chaîne de construction des composants applicatifs est en préparation. L'image ISO, son installateur graphique intégré et son téléchargement public ne sont pas encore réalisés. La sélection du socle propre, l'intégration de la couche pigOSx, les essais en machine virtuelle et sur matériel réel, puis la vérification des licences et marques sont nécessaires avant diffusion.

Voir [le plan ISO](iso.md) et [l'automatisation de maintenance](automation.md).

