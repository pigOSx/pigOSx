# pigVPN · Globe Trotter 0.2.0 (pilote)

## Accès direct : aucun compte

Le mode par défaut est **RiseupVPN**, gratuit et sans inscription. Le paquet Debian recommande `riseup-vpn` de la distribution. Si absent, cliquer Installation pour l'installer via APT dans la console intégrée ; aucun dépôt tiers n'est ajouté. Le bouton principal lance uniquement à la demande `riseup-vpn --start-vpn on` sans activer son autostart ni son WebAPI. Le bouton Déconnecter envoie SIGTERM **au processus Riseup lancé par pigVPN uniquement** ; le code Qt officiel appelle alors Quit(), puis arrête le VPN et les helpers. Aucun kill forcé. La présence de routes IPv4 via une interface tunnel est une indication, pas une preuve de protection intégrale : état orange. L'icône officielle Riseup permet de consulter son état et choisir l'emplacement parmi ceux proposés par le fournisseur. pigVPN ne simule aucun choix de pays dans ce premier pilote. La détection automatique du pays est facultative et demande l'accord avant de contacter ipwho.is. La version installée de Riseup et le fonctionnement réel des routes, firewall, IPv6 et reboot sur Mint sont à vérifier.

## Fournisseurs

Le bouton Fournisseurs ouvre les offres gratuites avec compte et premium. Pour chaque offre : page officielle d'inscription, espace client, guide Linux et méthode de pilotage. NordVPN (y compris un abonnement déjà existant) et Windscribe sont pilotés par leurs CLI officiels ; NordVPN désactive l'autoconnect à la demande de connexion, contrôle le résultat dans settings, puis appelle connect/disconnect. Les paramètres de sécurité NordVPN restent gérés par le client officiel. Le pays est celui annoncé par NordVPN lorsqu'il est disponible. Les destinations Windscribe intégrées sont celles du plan gratuit ; les autres destinations ne sont pas promises. Proton VPN, Mullvad et Surfshark utilisent les profils WireGuard autorisés par le compte ; ce mode requiert import/configuration initiale via NetworkManager, et ne fournit pas de kill switch pigVPN. Le fournisseur déclaré peut être affiché dans la session, sans prétendre l'authentifier depuis un profil. ExpressVPN et hide.me : guide uniquement, pilotage non validé, bouton d'utilisation désactivé.

Le fichier `src/providers.json` contient des données uniquement, séparées des adaptateurs : collecte depuis GitHub à l’ouverture du sélecteur (cache sept jours), validation des champs et domaines HTTPS autorisés, repli local hors ligne. Aucun script ni commande distante n'est exécuté ; les nouveaux adaptateurs exigent une version logicielle. La date de revue est affichée. Les prix/promotions et l'accès au streaming varient ; pas de garantie.

## Installer le pilote

Télécharger `install/pigVPN-0.2.0.py` puis :
```bash
/usr/bin/python3 "$(xdg-user-dir DOWNLOAD)/pigVPN-0.2.0.py"
```

Fermer l'ancienne instance de pigVPN au préalable (déconnecter son éventuel tunnel). Aucun tunnel n'est démarré par l'installateur ou au boot. Le test automatisé vérifie les adaptateurs avec des commandes simulées, **pas** un VPN réel sur le PC de l'utilisateur.

## Mode Windscribe (compte facultatif)

1. Cliquer **Installer / préparer le VPN** pour installer le CLI officiel Windscribe si absent. La console VTE intégrée affiche la progression et les demandes d’APT ; elle reste ouverte après succès ou erreur. Cette étape utilise le paquet .deb livré via HTTPS par Windscribe, dont nom/architecture sont contrôlés, sans hachage ou signature indépendante du paquet éditeur. On peut aussi le télécharger soi-même depuis le site officiel. Ne pas installer le CLI et l'application graphique Windscribe côte à côte sans vérifier leur compatibilité.
2. Après installation réussie, fermer la console intégrée : pigVPN prépare le mode session. Déconnecter NordVPN ou tout autre VPN avant cette étape, qui sauvegarde la configuration Windscribe puis applique le mode session : autoconnect désactivé, split tunneling désactivé, DNS du fournisseur, firewall automatique avant connexion. Un firewall permanent existant n'est pas écrasé. Si la connexion automatique de NordVPN est active, la désactiver dans NordVPN ; pigVPN ne modifie pas les autres clients.
3. L’assistant propose **Compte** après préparation ; créer ou utiliser un compte Windscribe gratuit puis s'authentifier dans le CLI officiel (mot de passe et double authentification non interceptés). Valider l'adresse e-mail pour le quota de 10 Go/mois au lieu de 2 Go.
4. Sélectionner un pays puis cliquer **C'est parti !**. WireGuard est demandé, `Connect state` et `Firewall state` sont lus. Une connexion non confirmée n'est jamais présentée comme protégée. La sélection « Serveur le plus rapide » utilise le choix par latence de Windscribe, pas une mesure fictive de débit. Les tests de vitesse avec pigSpeed consomment le quota et ne sont lancés qu'à la demande.

Au démarrage, pigVPN affiche seulement l'indicateur Cinnamon, sans ordre de connexion. Une fermeture de fenêtre la masque si la zone de notification est disponible. La déconnexion explicite est conseillée avant de quitter ; l'état effectif du moteur reste visible. Si le réseau est bloqué par le firewall, consulter Windscribe avant d'en modifier le réglage. Le bouton État du moteur ouvre une console de diagnostic. Le programme ne désactive pas automatiquement un firewall non confirmé, ne modifie pas les règles système lui-même et ne touche pas aux autres VPN. Une modification ultérieure des préférences par un autre client peut invalider le mode session. Le retour au réseau normal au reboot doit être testé sur la machine cible.

## Profils WireGuard et autres fournisseurs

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
