# pigOSx — Couenne

<img src="branding/pigOSx.png" alt="Logo officiel pigOSx" width="132" />

Un environnement de bureau et d'applications pour Linux Mint, avec une identité propre et une ambition simple : rendre Linux plus agréable, accessible et pratique.

**État : projet en construction.** Ni l'image ISO ni les installateurs publics ne sont encore disponibles.

## Linux Mint reste Linux Mint

pigOSx ne remplace ni le noyau, ni les dépôts officiels, ni le gestionnaire de mises à jour de Linux Mint. Il ajoute une identité graphique, des personnalisations et des applications complémentaires, en préservant les mises à jour officielles du système, des pilotes et de sécurité.

Deux parcours sont prévus :

- **Depuis Windows** (ou un autre système) : télécharger une image ISO pigOSx basée sur une édition prise en charge de Linux Mint Cinnamon, démarrer sur une clé USB, essayer l'environnement puis choisir de l'installer. Toute installation sur le disque doit rester volontaire et être précédée d'une sauvegarde.
- **Depuis Linux Mint** : installer la couche pigOSx sur une version compatible, sans réinstaller tout le système.

Le socle initial cible les PC Intel et AMD 64 bits. La compatibilité de chaque version sera documentée selon les essais effectivement réalisés. Les configurations ARM et les autres architectures ne sont pas promises à ce stade.

## Les applications

- **[pigProfil](pigprofil/README.md)** : assistant de profil modifiable à tout moment (pilote disponible pour test, non stable).
- **[pigSpeed](pigspeed/README.md)** : mesures animées du débit Internet et historique local (pilote 2.1.0 Turbo).
- **[pigVPN](pigvpn/README.md)** : client VPN multifournisseur, mode gratuit sans compte par défaut et suivi des versions communes (pilote Globe Trotter 0.2.3).
- **pigZone32** : projet d'application satirique et fictive du centre de recherche caussensois.
- **pigHub** : catalogue et accès aux applications.
- **pigUpdate** : gestion des mises à jour propres à pigOSx.
- **pigRepair** : diagnostic, sauvegarde et restauration avant intervention.
- **pigStyle** : personnalisation de l'environnement.
- **pigFirefox** : navigateur Firefox personnalisé pigOSx, prévu par défaut sur les nouvelles installations de Couenne.
- **Vivaldi** : navigateur secondaire préinstallé et personnalisé pigOSx, pouvant devenir le navigateur par défaut au choix de l'utilisateur.
- **pigMail**, **pigWord**, **pigChronos** et les autres applications de l'écosystème.

## Informations techniques

- [pigInstall : installer Linux Mint et pigOSx ensemble](docs/piginstall.md)
- [pigInstall : pilote matériel et construction d’un fichier d’essai unique](piginstall/README.md)
- [Plan de construction de l'image ISO](docs/iso.md)
- [Automatisation de la maintenance](docs/automation.md)
- [Catalogue des applications](catalogue.json) (sans téléchargement actif)
- [Architecture de distribution](docs/distribution.md)
- [Versions publiées](https://github.com/pigOSx/pigOSx/releases)

La distribution publique sera ouverte progressivement après vérification des licences et marques, des dépendances, de la sécurité et de la compatibilité. Les données privées, comptes, mots de passe et configurations des utilisateurs ne doivent jamais être publiés ici.

## Vérification du catalogue

Depuis la racine du dépôt, avec Python 3 :

```bash
python3 tools/validate_catalogue.py
python3 -m unittest discover -s tests -v
```

Le catalogue n'est pas une source de confiance pour exécuter des programmes. Les futures mises à jour s'appuieront sur des paquets et métadonnées APT authentifiés.

## Versions et mises à jour des applications

- [Norme commune de toutes les applications pig](docs/application-standard.md)
- [pigHub Central — pilote](pighub/README.md)
- [Catalogue des constructions validées](versions.json), généré par GitHub Actions après les tests.

## Univers de la Présipauté

- [pigZone32 — pilote interactif](pigzone32/README.md)
- [Registre des personnages et faits](pigzone32/content/canon.json)
- [Édition narrative hebdomadaire](pigzone32/content/live.json)

