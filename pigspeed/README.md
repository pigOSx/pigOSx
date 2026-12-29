# pigSpeed 2.0.0 — Fusion

<img src="assets/128x128/pigspeed.png" width="100" alt="Logo pigSpeed" />

Tableau de bord réseau natif pour Linux Mint Cinnamon/pigOSx. Deux compteurs animés, latence, gigue, trafic réseau et historique local avec export CSV. Les tests sont exécutés avec LibreSpeed CLI (LGPL-3.0), installé par le gestionnaire de paquets. Le téléchargement et l’envoi mesurés sont en Mbit/s. Pendant le test, les cadrans présentent **le trafic instantané de l’interface réseau**, toutes les applications confondues ; le résultat final est fourni par LibreSpeed et ne doit pas être confondu avec ce trafic. Lorsqu’aucun compteur local n’est disponible, le mouvement des cadrans indique simplement l’activité du test.

Interface compacte, thème sombre par défaut, bascule clair/sombre et historique dans un onglet. Aucun défilement de la page Mesure. L’application n’effectue aucune mesure sans action explicite et ne demande pas le partage de résultats ; les serveurs de test voient nécessairement l’IP de la connexion. Un test consomme potentiellement beaucoup de données. Le mode complet est plus long. Le ping est une latence HTTP, pas ICMP.

## Installation pilote (compte utilisateur)

Télécharger l’installateur `install/pigSpeed-2.0.0.py` puis :

    /usr/bin/python3 "$(xdg-user-dir DOWNLOAD)/pigSpeed-2.0.0.py"

L’installateur sauvegarde les anciens fichiers du programme, sans écraser `~/.local/share/pigspeed/historique.json`. Il installe des icônes de 32, 48, 64, 128 et 256 px, un lanceur Cinnamon, et le moteur via les dépôts de la distribution si nécessaire. Il demande le mot de passe système uniquement pour les dépendances. Il est compatible avec le mode utilisateur de pigSpeed 1.0.0.

À terme, utiliser le paquet de la chaîne de construction pilote. Le paquet système ne remplace pas un ancien lanceur utilisateur : désinstaller le programme utilisateur avec l’option `--uninstall` de son installateur (l’historique est conservé) avant de passer au .deb.

## Construction

    python3 -m unittest discover -s tests -v
    sh build-deb.sh
    xvfb-run -a /usr/bin/python3 src/main.py --smoke-test

Ce pilote n’est pas un dépôt APT de production. Les tests n’effectuent pas de trafic Internet réel. Les fonctions de navigation et de streaming spécialisés nPerf ne sont pas incluses. Le code de pigSpeed est distinct de nPerf.
