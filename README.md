# pigOSx

Centre officiel de distribution, d'installation et de mise à jour de pigOSx pour Linux.

**État : infrastructure en construction.** Aucun installateur public ni paquet stable n'est encore disponible. Ne téléchargez pas de prétendu installateur pigOSx depuis un site tiers.

## Ambition

pigOSx est un projet d'environnement de bureau et d'applications pour Linux Mint, développé progressivement en français. Le premier objectif est une installation reproductible et une mise à jour sûre, sans réinstaller les applications à la main.

- **pigHub** : catalogue et accès aux applications.
- **pigUpdate** : gestion des mises à jour stables et état des installations.
- **pigRepair** : diagnostic, sauvegarde et restauration avant intervention.
- **pigStyle** : personnalisation de l'environnement.
- **pigMail**, **pigWord**, **pigChronos** et les autres applications de l'écosystème.

## Informations techniques

- [Catalogue des applications](catalogue.json) : liste informative, sans téléchargement actif.
- [Architecture de distribution](docs/distribution.md) : projet d'installation, publication et mise à jour.
- [Versions publiées](https://github.com/pigOSx/pigOSx/releases) : les installateurs validés seront publiés ici.

La distribution publique sera ouverte progressivement après vérification des licences, des dépendances, de la sécurité et de la compatibilité. Les données privées, comptes, mots de passe et configurations des utilisateurs ne doivent jamais être publiés ici.

## Vérification du catalogue

Depuis la racine du dépôt, avec Python 3 :

```bash
python3 tools/validate_catalogue.py
python3 -m unittest discover -s tests -v
```

Le catalogue n'est pas une source de confiance pour exécuter des programmes. Les futures mises à jour s'appuieront sur des paquets et métadonnées APT authentifiés.
