# pigSpeed 2.1.0 — Turbo

<img src="assets/128x128/pigspeed.png" width="100" alt="Logo pigSpeed Turbo" />

Tableau de bord réseau natif pour Linux Mint Cinnamon / pigOSx. Cadrans animés, latence, gigue, volume transféré et historique local. **Aucun test, aucune mesure de trafic et aucun appel distant au lancement.** Le clic GO déclenche un test LibreSpeed CLI (LGPL-3.0). Les arcs animés pendant la mesure indiquent une activité, pas des valeurs fictives : les débits numériques ne sont affichés qu’après réception et vérification du résultat du moteur.

Le profil **Fibre** utilise 8 flux HTTP parallèles et 15 secondes pour chaque sens (réception/envoi) ; le profil Rapide utilise 4 flux et 8 secondes. Les valeurs sont exprimées en Mbit/s. Une vérification croise les résultats JSON et textuels lorsqu’ils sont disponibles et détecte certaines incohérences entre débit, volume et temps écoulé ; elle ne gonfle jamais une mesure. Le résultat varie selon le serveur, le réseau local et le trafic en cours ; choisir explicitement un autre serveur si le résultat est anormal. La latence est HTTP, pas ICMP.

La détection de l’opérateur utilise les informations de réseau publiées par le serveur de test, sans recherche indépendante. Un VPN peut modifier l’opérateur détecté. Aucun résultat n’est partagé par pigSpeed ; le serveur de test voit nécessairement l’IP de la connexion. Le profil Fibre peut consommer plusieurs gigaoctets.

## Installation pilote (compte utilisateur)

Télécharger `install/pigSpeed-2.1.0.py` puis :

    /usr/bin/python3 "$(xdg-user-dir DOWNLOAD)/pigSpeed-2.1.0.py"

L’installateur sauvegarde les anciens fichiers du programme, sans écraser `~/.local/share/pigspeed/historique.json`. Les thèmes et l’historique sont préservés. L’icône est installée à cinq résolutions, et le lanceur Cinnamon déclare la version. Le moteur provient des dépôts de la distribution. Fermer pigSpeed avant la mise à jour.

Pour migrer vers le futur paquet système APT, désinstaller le programme utilisateur au moyen de l’option `--uninstall` (les résultats restent locaux), car un lanceur utilisateur aurait autrement priorité.

## Construction

    python3 -m unittest discover -s tests -v
    sh build-deb.sh
    xvfb-run -a /usr/bin/python3 src/main.py --smoke-test

Le test graphique utilise un faux exécutable de mesure dans un dossier isolé, sans Internet. Il vérifie qu'aucune mesure ne commence avant GO et que les chiffres et l'opérateur du résultat contrôlé sont présentés sans transformation erronée. La construction est pilote, pas un dépôt APT de production. Les services de navigation et streaming spécialisés nPerf ne sont pas inclus ; le programme est indépendant.
