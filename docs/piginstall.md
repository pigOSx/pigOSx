# pigInstall — installateur complet

Objectif : permettre à quelqu'un utilisant Windows de passer sur Linux Mint + pigOSx via un parcours unique, depuis le dépôt officiel, sans installation séparée manuelle des modules pig.

## Produit prévu

Une image ISO officielle de pigOSx basée sur une version prise en charge de Linux Mint Cinnamon, intégrant la couche pigOSx, pigProfil et les applications validées. En mode live, l'utilisateur peut essayer le système avant de l'installer. L'installateur graphique issu du socle Mint doit proposer explicitement le choix du disque et de la méthode d'installation, avec sauvegarde préalable.

L'image cible d'abord les PC Intel/AMD 64 bits. Ni l'effacement automatique du disque Windows ni la compatibilité universelle ne sont promis.

Le système conserve les dépôts, pilotes et mécanismes de mises à jour Linux Mint. pigOSx ajoute ses propres paquets signés et le catalogue central. Une fois la publication signée active, le premier démarrage proposera l'activation des mises à jour automatiques, selon les modalités et précautions documentées.

## Pilote matériel et installation monofichier

Un [premier pilote technique pigInstall](../piginstall/README.md) existe sur la branche de développement : diagnostic matériel sans modification par défaut, profil d’affichage conseillé, et construction d’un fichier Python intégrant les six paquets pilotes disponibles. Ce pilote ne contient pas encore toute la suite et ne remplace ni l’ISO, ni l’installateur de Mint, ni le futur dépôt APT signé.

## État de l’ISO

La chaîne de construction des composants applicatifs est en préparation. L'image ISO, son installateur graphique intégré et son téléchargement public ne sont pas encore réalisés. La sélection du socle propre, l'intégration de la couche pigOSx, les essais en machine virtuelle et sur matériel réel, puis la vérification des licences et marques sont nécessaires avant diffusion.

Voir [le plan ISO](iso.md) et [l'automatisation de maintenance](automation.md).

