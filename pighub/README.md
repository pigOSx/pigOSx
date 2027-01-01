# pigHub Central 0.1.3 — pilote

Tableau de versions complémentaire à pigHub. Il ne remplace ni son catalogue local, ni ses favoris, ni les logiciels installés. Il affiche les versions de paquets installés, les déclarations X-PigOSx-Version des lanceurs, et les constructions annoncées dans versions.json. Les versions legacy non déclarées ne sont pas inventées.

Sur Linux Mint, installer le paquet pilote .deb avec le gestionnaire de paquets. Lancer `pighub-central` ou l'entrée « Versions et mises à jour — pigHub ». Pour ajouter le bouton dans un pigHub 1.4.4 compatible, lancer une fois `pighub-central --integrate`, sans sudo, puis relancer pigHub. Cette opération vérifie la structure Python et sauvegarde le fichier local ; elle refuse de modifier une structure non reconnue. Le menu indépendant reste accessible dans ce cas. Pour revenir en arrière, restaurer le fichier sauvegardé indiqué par la commande.

Le pilote ne configure aucun dépôt, ne fait aucune installation automatique, et ne modifie pas Timeshift. Le dépôt signé de production reste à réaliser. Conçu pour GTK 3 sous Cinnamon.

La version 0.1.1 ajoute une recherche des icônes explicites des paquets installés dans /usr/share/icons/hicolor et /usr/local/share/icons/hicolor, après la banque Signature locale mais avant le logo générique. Relancer pighub-central --integrate pour mettre à niveau l'intégration déjà réalisée.

La version 0.1.2 fige le catalogue hors ligne dans `catalogue-bootstrap.json`. Le catalogue distant reste actualisé régulièrement ; les nouvelles applications ne changent plus les octets d'une version de pigHub déjà publiée.

La version 0.1.3 adopte le logo Signature approuvé : cochon rose, groin à quatre carrés arrondis, fond transparent. Le paquet conserve le même identifiant d’icône et le même lanceur : menu, fenêtre et barre des tâches utiliseront la nouvelle identité après actualisation de leur cache. Les préférences ne changent pas. Les anciennes installations pigHub personnalisées peuvent nécessiter une migration de leurs ressources locales.

La version 0.1.4 actualise les ressources graphiques locales du Hub, sauvegarde les anciennes et notifie une seule fois par démarrage si /run/reboot-required existe. La migration fonctionne avec le compte de l’utilisateur, sans sudo.


La version 0.1.6 privilégie le logo du raccourci associé et les images propres aux applications installées, avant les anciennes banques embarquées. Les logos de pigAnticons, pigMétéo et des nouvelles applications sont détectés sans liste fixe. La synchronisation périodique préserve l'identité volontairement choisie après intégration du nouveau résolveur. Pour corriger un pigHub local existant, fermer le Hub puis exécuter `python3 install/pigHub-Icones-2.0.py` sans sudo. Cette correction sauvegarde le code et les raccourcis concernés ; elle peut être annulée avec `--retour`.

### 0.1.7 — synchronisation des icônes

La migration de pigHub historique 1.4.x est désormais livrée dans le paquet. Le timer de session lance le correctif à chaque connexion puis toutes les 15 minutes tant que la migration reste nécessaire. Si le Hub est ouvert, elle est différée sans l’arrêter. Les raccourcis concernés et le code original sont sauvegardés ; les versions non reconnues sont laissées intactes. L’artwork provient des applications installées, les anciennes banques servent de secours. La mise à jour des caches ne redémarre pas Cinnamon. Les icônes volontairement personnalisées hors de ces migrations ne sont pas remplacées.

Sur un poste déjà inscrit au canal APT signé, lancer dans la session habituelle :

```bash
sudo systemctl start pigosx-suite-sync.service && systemctl --user daemon-reload && systemctl --user start pighub-icon.timer pighub-icon.service
```

Fermer pigHub avant cette commande pour voir la migration immédiatement, puis le rouvrir ; les fenêtres déjà ouvertes peuvent conserver leur ancienne icône jusqu’à leur prochaine ouverture.

### 0.1.8 — banque commune

La banque Signature validée du parcours complet est livrée par APT. Les logos des paquets installés sont prioritaires, les applications historiques disposent d’une banque commune. Le service utilisateur actualise les raccourcis locaux et du bureau pour les identifiants reconnus, les ressources historiques du Hub et les fichiers existants dans les thèmes pigOSx/hicolor. Le thème actif, les favoris et les commandes des lanceurs restent inchangés. Les sauvegardes avant chaque intervention se trouvent dans ~/.local/state/pigosx-icons. Les fenêtres déjà ouvertes peuvent nécessiter une réouverture ; les applications externes ne sont pas modifiées.

### 0.1.9 — date réelle de pigCalendar

Le calendrier rose et son cochon affichent le jour et le mois français de la date locale. Le service utilisateur génère une icône SVG datée et une version PNG, actualise les lanceurs (y compris les copies privées de la barre Cinnamon), la banque locale de pigHub et les thèmes gérés sans changer les favoris ni les commandes de lancement. La vérification a lieu à la connexion, à minuit (heure locale) et toutes les 15 minutes ; après une veille ou une extinction, la date est recalculée au prochain passage. Aucun accès réseau n'est nécessaire. Une fenêtre ou une barre des tâches conservant une image en mémoire peut nécessiter un rafraîchissement propre à l'environnement de bureau.


### 0.1.10 — choix du logo pigFirefox

La réconciliation des icônes respecte désormais la variante explicitement choisie par chaque utilisateur dans Personnaliser pigFirefox.


## Canal stable et ouverture
Le catalogue des constructions GitHub est informatif. Le Hub affiche séparément les versions trouvées dans l’index APT local de la flotte (URL stable pigOSx exacte), ainsi que le résultat de la dernière exécution locale du service de synchronisation. Pas de remontée de données à un serveur. Le bouton Ouvrir utilise un lanceur .desktop local installé et visible.
