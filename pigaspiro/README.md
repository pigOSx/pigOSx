# pigAspiro 0.1.0 — pilote
Centrale d'aspiration locale GTK 3 / Cinnamon. Analyse automatique au lancement, confirmation explicite, indicateurs réels, animation et arrêt possible. Lanceur **pigaspiro**, sans sudo. Compatible thèmes GTK clair/sombre.

## Périmètre volontairement fermé
- Miniatures Freedesktop âgées d'au moins 7 jours : seul un PNG structurellement reconnu avec métadonnée Thumb::URI correspondant au MD5 du nom de fichier.
- Caches fontconfig valides âgés d'au moins 30 jours : signature, taille et version vérifiées.
- Autres caches navigateurs, GPU, pip/uv : observation limitée, en lecture seule. Pas de nettoyage automatique.
- Jamais de documents, profils navigateurs, historiques, mots de passe, paquets installés, corbeille, doublons, configuration, sauvegardes ni fichiers système. Aucun accès réseau, aucune télémétrie, aucune règle personnalisée dangereuse.
- Le seuil s'applique à la dernière modification et au dernier accès. Les liens symboliques, liens physiques multiples, volumes étrangers, fichiers spéciaux et chemins modifiables par un autre utilisateur sont exclus.
- Vérification exacte avant renommage atomique dans un dossier de sécurité privé, contrôle après déplacement et suppression uniquement du fichier confirmé. En cas de changement, restauration sans écrasement ou conservation dans le dossier de sécurité signalé. En cas d'arrêt brutal pendant un déplacement, un fichier peut rester dans ~/.cache/.pigaspiro-securite-* ; ne pas effacer ces dossiers automatiquement.
- L'espace affiché mesure les blocs alloués des fichiers candidats, non une garantie d'espace libre réellement retrouvé (instantanés, fichiers ouverts, etc.). Même une stratégie prudente ne garantit pas zéro risque ; tester sur un environnement réel avant diffusion générale.

## Test et construction
```bash
python3 -m unittest discover -s tests -v
sh build-deb.sh
```
Installer localement le paquet pilote avec APT ; ne jamais lancer l'application en root. Le diagnostic non destructif `pigaspiro --scan-only` n'affiche aucun nom de fichier. `pigaspiro --version` affiche la version.
