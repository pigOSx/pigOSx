# pigVPN · Globe Trotter 0.1.1 (pilote)

Interface GTK 3 native de pigOSx pour Linux Mint/Cinnamon. La fenêtre compacte affiche une carte animée, les dix pays gratuits Windscribe, le quota retourné par le moteur, le protocole et le vrai état de connexion. Le moteur, non pigVPN, réalise le chiffrement et les changements réseau.

## Installation

Télécharger `install/pigVPN-0.1.1.py` depuis ce dépôt puis exécuter comme utilisateur normal :

```bash
/usr/bin/python3 "$(xdg-user-dir DOWNLOAD)/pigVPN-0.1.1.py"
```

L'installateur contient le paquet Debian pigVPN, installe les dépendances depuis APT et peut demander le mot de passe système. Il ne connecte aucun VPN. Dans pigVPN :

1. Cliquer **Installer / préparer le VPN** pour installer le CLI officiel Windscribe si absent. La console VTE intégrée affiche la progression et les demandes d’APT ; elle reste ouverte après succès ou erreur. Cette étape utilise le paquet .deb livré via HTTPS par Windscribe, dont nom/architecture sont contrôlés, sans hachage ou signature indépendante du paquet éditeur. On peut aussi le télécharger soi-même depuis le site officiel. Ne pas installer le CLI et l'application graphique Windscribe côte à côte sans vérifier leur compatibilité.
2. Après installation réussie, fermer la console intégrée : pigVPN prépare le mode session. Déconnecter NordVPN ou tout autre VPN avant cette étape, qui sauvegarde la configuration Windscribe puis applique le mode session : autoconnect désactivé, split tunneling désactivé, DNS du fournisseur, firewall automatique avant connexion. Un firewall permanent existant n'est pas écrasé. Si la connexion automatique de NordVPN est active, la désactiver dans NordVPN ; pigVPN ne modifie pas les autres clients.
3. L’assistant propose **Compte** après préparation ; créer ou utiliser un compte Windscribe gratuit puis s'authentifier dans le CLI officiel (mot de passe et double authentification non interceptés). Valider l'adresse e-mail pour le quota de 10 Go/mois au lieu de 2 Go.
4. Sélectionner un pays puis cliquer **C'est parti !**. WireGuard est demandé, `Connect state` et `Firewall state` sont lus. Une connexion non confirmée n'est jamais présentée comme protégée. La sélection « Serveur le plus rapide » utilise le choix par latence de Windscribe, pas une mesure fictive de débit. Les tests de vitesse avec pigSpeed consomment le quota et ne sont lancés qu'à la demande.

Au démarrage, pigVPN affiche seulement l'indicateur Cinnamon, sans ordre de connexion. Une fermeture de fenêtre la masque si la zone de notification est disponible. La déconnexion explicite est conseillée avant de quitter ; l'état effectif du moteur reste visible. Si le réseau est bloqué par le firewall, consulter Windscribe avant d'en modifier le réglage. Le bouton État du moteur ouvre une console de diagnostic. Le programme ne désactive pas automatiquement un firewall non confirmé, ne modifie pas les règles système lui-même et ne touche pas aux autres VPN. Une modification ultérieure des préférences par un autre client peut invalider le mode session. Le retour au réseau normal au reboot doit être testé sur la machine cible.

## Autres fournisseurs

`Mes profils` pilote des profils **WireGuard existants** de NetworkManager (p. ex. Proton VPN, ou un fournisseur payant compatible), sans stocker leur clé privée ni leur mot de passe. Télécharger uniquement les fichiers autorisés par son compte et les importer par l'éditeur réseau. L'importation par NetworkManager peut activer un profil : le déconnecter ensuite et désactiver son autoconnect. pigVPN refuse le démarrage des profils configurés en autoconnect ou s'il détecte un autre tunnel. Il échantillonne les routes IPv4/IPv6 après activation et tente de déconnecter un profil en échec. Il ne fournit pas de kill switch pour ce mode, donc l'indicateur reste orange, même si les routes échantillonnées sont correctes. L'interface n'importe pas elle-même les secrets.

hide.me : accès au site officiel uniquement dans cette version ; intégration native à venir après validation de son service Linux. Aucun pays supplémentaire n'est activé sans profil compatible. Les offres gratuites sont dépendantes des fournisseurs et peuvent changer. Le déblocage de plateformes de streaming n'est pas garanti.

## Vérification de l'état

- La vérification IP est volontaire : la requête HTTPS vers `ipwho.is` révèle l'IP de sortie à ce service. Aucun résultat n'est mémorisé sur disque. Un seul contrôle IP ne prouve pas l'absence de fuite DNS/IPv6. Le nom de pays du tunnel Windscribe provient de la liste de destinations lorsque celle-ci permet de le résoudre sans ambiguïté ; sinon l'interface indique la ville effective ou attend une vérification d'IP.
- Aucun trafic de test, connexion ou géolocalisation externe à l'ouverture. Le CLI officiel peut lui-même communiquer avec son service pour maintenir le compte.
- pigVPN ne promet pas d'anonymat absolu, ni d'accès à tous les pays. Pas de proxies gratuits inconnus.
- La zone de notification repose sur le systray XEmbed de Cinnamon. La compatibilité et le cycle reboot réel doivent être vérifiés sur le HP de référence.
- Tests automatisés sans réseau : `python3 -m unittest discover -s tests -v`. Test GTK (simulation sans réseau) : `xvfb-run -a /usr/bin/python3 src/main.py --smoke-test`.
- Construction : `./build-deb.sh`. Paquet pilote, pas de promotion automatique vers le dépôt APT stable de pigOSx.
- Désinstallation : déconnecter d'abord, puis `sudo apt remove pigvpn`. Windscribe et les profils réseau restent en place. Ne jamais supprimer les configurations d'un autre VPN sans décision de l'utilisateur.

## Documentation officielle

- https://windscribe.com/knowledge-base/articles/how-to-use-windscribe-on-linux-cli-and-headless
- https://github.com/Windscribe/Desktop-App/wiki/Linux-CLI-configuration-file-reference
- https://windscribe.com/features/use-for-free
- https://protonvpn.com/support/wireguard-configurations
- https://protonvpn.com/support/wireguard-linux
- https://hide.me/en/software/linux
