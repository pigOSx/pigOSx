# pigInstall — installateur complet

Objectif : permettre à quelqu'un utilisant Windows de passer sur Linux Mint + pigOSx via un parcours unique, depuis le dépôt officiel, sans installation séparée manuelle des modules pig.

## Produit prévu

Une image ISO officielle de pigOSx basée sur une version prise en charge de Linux Mint Cinnamon, intégrant la couche pigOSx, pigProfil et les applications validées. En mode live, l'utilisateur peut essayer le système avant de l'installer. L'installateur graphique issu du socle Mint doit proposer explicitement le choix du disque et de la méthode d'installation, avec sauvegarde préalable.

L'image cible d'abord les PC Intel/AMD 64 bits. Ni l'effacement automatique du disque Windows ni la compatibilité universelle ne sont promis.

Le système conserve les dépôts, pilotes et mécanismes de mises à jour Linux Mint. pigOSx ajoute ses propres paquets signés et le catalogue central. Une fois la publication signée active, le premier démarrage proposera l'activation des mises à jour automatiques, selon les modalités et précautions documentées.

## État

La chaîne de construction des composants applicatifs est en préparation. L'image ISO, son installateur graphique intégré et son téléchargement public ne sont pas encore réalisés. La sélection du socle propre, l'intégration de la couche pigOSx, les essais en machine virtuelle et sur matériel réel, puis la vérification des licences et marques sont nécessaires avant diffusion.

Voir [le plan ISO](iso.md) et [l'automatisation de maintenance](automation.md).

## Étape exécutable : navigateur et orthographe

Le parcours d'installation complet doit appeler le point d'entrée [pigfirefox/install.py](../pigfirefox/install.py) sur la session utilisateur Mint, une fois Firefox natif installé et son profil initial créé (premier lancement et fermeture normale). Transmettre la langue choisie dans l'installateur, par exemple :

```bash
python3 pigfirefox/install.py --langue fr_FR
```

Cette étape configure pigFirefox comme navigateur par défaut, le thème Smart Glass, l'identité et le dictionnaire français Mozilla lorsque la langue choisie est le français. La phase dictionnaire peut également être exécutée seule avec `--dictionnaire-seul` avant tout lancement Firefox. Les autres langues ne se voient pas imposer le français. Vivaldi reste prévu comme navigateur alternatif. Les mises à jour officielles restent intactes.

Cette étape existe et est testable indépendamment ; l'orchestrateur global et l'ISO complète ne sont pas encore réalisés.

## Synchronisation des icônes et du dépôt signé (révision 0.2.6)

Le parcours complet est corrigé dans la [source de distribution 0.1.12](https://github.com/pigOSx/pigOSx/tree/fleet-source-icons-0.1.12/piginstall/full). Il utilise le correctif fourni par pigHub Central 0.1.7 et non l’ancien script d’icônes embarqué. Lors d’une installation neuve, l'inscription au canal APT signé demande une fois l'empreinte publique vérifiée indépendamment ; passer `--empreinte-fleet` pour la fournir à l’installateur. Le timer de synchronisation est ensuite activé, et la migration des icônes s’effectue dans la session utilisateur.

La reconstruction monofichier contenant les composants privés reste une opération de construction distincte ; cette modification ne prétend pas avoir republié cette archive.

## Suite bureautique officielle

pigWord, pigExcel, pigSlides et pigPDF sont les applications par défaut de pigOSx.
Les paquets validés sont intégrés dans le canal APT signé et deviennent automatiquement
des dépendances de `pigosx-suite`. Ne pas ajouter les pilotes au canal stable avant
validation. pigWord historiquement installé dans le compte utilisateur peut aussi être détecté
sans réinstallation. pigPDF attend le paquet stable 1.3.0 pour l’ouverture directe.

À la première ouverture de session après livraison de la politique, les associations
sont adoptées une fois par type de fichier, uniquement lorsqu'un lanceur fonctionnel
annonce le type concerné. Les préférences précédentes sont sauvegardées dans
`~/.local/state/pigosx/office-defaults/backups`. Les changements de logiciel effectués
ensuite par l'utilisateur sont conservés. Une application absente n'est pas choisie.
Les PDF ouverts depuis le gestionnaire de fichiers démarrent en mode édition; le
lancement sans document conserve l'atelier pigPDF et ses outils.
