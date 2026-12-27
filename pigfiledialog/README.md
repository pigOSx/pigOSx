# pigFileDialog — 0.1.1 pilote

Sélecteur de fichiers de pigOSx, indépendant de Nemo. Grille avec miniatures d'images, liste simple, détails, tri, recherche dans le dossier, aperçu, favoris, fichiers cachés et mémorisation de l'affichage. Le logo Signature est installé avec le lanceur. Le thème GTK actif est respecté.

## Mise en route sur Linux Mint Cinnamon

Installer le paquet .deb pilote. Lanceur « pigFileDialog » : démonstration autonome, sans modification ni envoi de fichier.

Activer pour **le compte utilisateur** (ne pas utiliser sudo) :

    pigfiledialog --enable

Se déconnecter de Cinnamon puis se reconnecter : le portail XDG doit redémarrer et les applications doivent récupérer le nouvel environnement.

    pigfiledialog --test-portal

La commande demande une ouverture à l'interface publique du portail. Vérifier visuellement que c'est bien pigFileDialog qui apparaît. Tester ensuite l'ouverture/enregistrement dans les applications utilisées, y compris le navigateur. Les versions et modes d'intégration diffèrent d'un logiciel à l'autre.

    pigfiledialog --status
    pigfiledialog --disable

La désactivation restaure les fichiers sauvegardés ; déconnexion/reconnexion nécessaire. Désactiver avant de désinstaller le paquet. Si un fichier modifié par l'activation a changé entre-temps, la restauration automatique est suspendue plutôt que d'effacer le changement.

## Périmètre du pilote

- Le service implémente `org.freedesktop.impl.portal.FileChooser` (ouverture de fichiers/dossiers, choix multiples, enregistrement simple/multiple, filtres, choix, refus d'écrasement par défaut, annulation et fermeture D-Bus).
- `portals.conf` sélectionne seulement le portail Fichier ; les autres règles du fichier effectif sont conservées et le précédent backend reste dans les choix de secours. `GTK_USE_PORTAL=1` est ajouté à l'environnement de session pour les versions GTK qui le reconnaissent ; cela peut aussi activer d'autres interfaces natives du portail, dont les backends restent inchangés. Tous les changements sont locaux au compte, sauvegardés et réversibles.
- Les logiciels qui passent par le portail XDG utilisent ce sélecteur. Les dialogues dessinés directement dans une application (notamment `GtkFileChooserDialog`, certains Qt/Java, LibreOffice et applications propriétaires selon leur configuration) n'utilisent pas automatiquement ce portail. Il n'existe pas de substitution universelle fiable sans changer les applications/bibliothèques. Ne pas remplacer GTK, intercepter les appels système ou injecter de bibliothèque. Pour les nouvelles applications pig, privilégier `GtkFileChooserNative`/API du portail, avec un test d'intégration; migrer les anciennes individuellement.
- Le sélecteur gère les fichiers locaux et les volumes déjà montés. Les services réseau non montés, l'historique des documents récents, la prévisualisation PDF et le parent Wayland externe ne sont pas inclus dans ce pilote. Sous X11, le parent du dialogue est attaché lorsqu'il est disponible. Les miniatures sont décodées par lots autour de la portion visible de la grille ; limite de taille pour les images volumineuses. Les fichiers non ordinaires ne sont pas proposés. Les noms non UTF-8 sont convertis sans perte pour les URI.
- Les fichiers choisis sont retournés par URI à l'application demandeuse. Le portail vérifie que l'appel provient du frontend officiel ; aucune transmission à GitHub, aucun lancement des fichiers. Les aperçus et préférences sont locaux. Aucun fichier sélectionné n'est écrit ou écrasé par le sélecteur ; celui-ci permet explicitement de créer un dossier et demande confirmation avant de renvoyer un chemin de fichier existant en mode Enregistrer.
- Le catalogue GitHub et la construction CI sont automatiques. Le paquet reste **pilote**, pas une mise à jour système APT signée de production. La mise en service d'un dépôt APT signé avec une clé officielle reste nécessaire avant d'autoriser les mises à niveau automatiques sans intervention.

Tests : `python3 -m unittest discover -s pigfiledialog/tests -v`, puis dans une session de test GTK `xvfb-run -a /usr/bin/python3 pigfiledialog/src/main.py --smoke-test` et `xvfb-run -a dbus-run-session -- /usr/bin/python3 pigfiledialog/src/portal_smoke.py`. Ces tests graphiques utilisent un profil temporaire et un bus de session isolé.


## Intégration directe : pigMail et futures applications pig

Le sélecteur GTK intégré dans pigMail 0.6.4 contournait le portail. Pour raccorder
la fonction d’ouverture et d’enregistrement à pigFileDialog, fermer complètement pigMail puis :

    pigfiledialog --integrate-pigmail

Ce correctif utilisateur vérifie l'empreinte de la fonction reconnue et ne touche
qu'au code de cette fonction. Une copie privée permet le retour arrière :

    pigfiledialog --restore-pigmail

Le portail n'est pas nécessaire pour cette intégration. Pour les prochaines applications GTK3 :

    from pigfiledialog_ui.api import choose
    path = choose(parent, "Ouvrir un fichier")

La sélection native prend aussi les paramètres save, name, folder, directory et
multiple. L'annulation rend None. La connexion directe de pigMail couvre ses
appels au sélecteur commun (pièces jointes, ouverture et enregistrement) ; le bouton
de dossier intégré aux préférences et les applications externes ne sont pas
automatiquement réécrits. Un changement de version de pigMail qui remplace son code
peut nécessiter une nouvelle intégration. Aucun compte, mot de passe ni message
ne fait partie du correctif.
