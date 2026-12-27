# pigProfil 0.1.3 — pilote

![Logo de pigProfil](assets/pigprofil.png)

La version 0.1.3 conserve le logo Signature approuvé et donne au lanceur et à la fenêtre un chemin absolu vers son fichier PNG. Après installation, exécuter `pigprofil --repair-logo` **sans sudo** pour réparer les raccourcis personnels existants et la tuile de l’ancien pigHub ; les anciens fichiers sont sauvegardés et les autres applications ne sont pas modifiées. La banque Signature04 et la fonction historique de résolution des icônes de pigHub donnent désormais la priorité au logo officiel de pigProfil, uniquement pour cette application. Une réparation idempotente est déclenchée à l’ouverture de pigProfil et lors de son autodémarrage. Les profils enregistrés sont conservés.

Assistant de sélection des profils pigOSx. Cette version pilote est destinée aux tests sous Linux Mint Cinnamon 64 bits. Elle ne constitue pas encore une version stable ni une installation complète de pigOSx.

## Fonctionnement

- Douze profils, de l'usage général aux administrations, commerces, artisans, professions libérales, activités indépendantes confidentielles (y compris les métiers du sexe), agriculture, défense, enseignement, études, création et quotidien simplifié.
- Un premier choix à la prochaine ouverture de session après installation du paquet, grâce à l'autodémarrage XDG. Si aucun choix n'est enregistré, l'assistant reste disponible à la prochaine connexion.
- Une entrée pigProfil dans le menu des applications, pour changer de profil à tout moment.
- Recommandations et repérage local des applications pig par leur exécutable. Une application non détectée n'est pas nécessairement absente du poste.
- Enregistrement local dans `~/.config/pigosx/profile.json` (ou XDG_CONFIG_HOME), avec permissions privées. Aucune télémétrie, aucune communication réseau.
- Aucun logiciel n'est installé ou désinstallé lorsqu'on change de profil. Le choix ne modifie pas encore le thème, les menus ni les données utilisateur. L'intégration à l'installateur ISO, à pigHub et au gestionnaire de mises à jour viendra dans une étape suivante.

## Tester le paquet pilote

Le [paquet .deb pilote](pilot/pigprofil_0.1.3_all.deb) et sa [somme SHA-256](pilot/SHA256SUMS) sont disponibles ici. Ce paquet n'est pas encore distribué par notre futur dépôt APT signé.

Sur une machine de test Linux Mint compatible, vérifiez l'empreinte du fichier, puis ouvrez le paquet dans le gestionnaire de paquets. Il nécessite Python 3 et GTK 3 via les dépendances indiquées dans le paquet. Le premier lancement graphique sur Cinnamon reste à valider.

Après installation, ouvrez **pigProfil** depuis le menu. Le paquet n'exécute pas de scripts d'installation personnalisés. Sa désinstallation conserve le profil enregistré dans le dossier utilisateur.

## Construction et tests

```bash
python3 -m unittest discover -s tests -v
sh build-deb.sh
```

Le paquet reproductible est créé dans `build/`. Les fichiers de menu et d'autodémarrage peuvent être vérifiés avec `desktop-file-validate packaging/*.desktop`.

L'interface graphique est native GTK 3 et suit le thème de la session. Le moteur, les commandes, les permissions et le paquet ont été testés sans session graphique. L'affichage réel et l'intégration complète dans Linux Mint restent à tester.

## Mises à jour

Toutes les applications pig, y compris pigProfil, doivent à terme être distribuées dans un canal stable central et mises à jour automatiquement après activation volontaire. Le profil ne doit pas limiter les mises à jour d'une application déjà installée. Les mises à jour officielles Linux Mint restent indépendantes.
