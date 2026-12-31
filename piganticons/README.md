# pigAnticons
Anciennement pigAntivirus : simulation de la Présipauté, sans analyse réelle ni
protection antivirus. PigProtect est une application distincte et réelle.
La migration utilisateur intervient au premier lancement ou à la prochaine
connexion Cinnamon. Elle sauvegarde les anciens lanceurs, copie l'historique
fictif s'il n'existe pas déjà, transfère les identifiants de favoris connus et
ne supprime ni les anciens réglages ni les fichiers d'application sources.
Aucun privilège n'est utilisé pour la migration. Les autres applications ne
sont pas modifiées.
Tests : python3 -m unittest discover -s tests
Construction : sh build-deb.sh /chemin/de/sortie
