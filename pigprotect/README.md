# pigProtect 0.2.0
Centre de sécurité GTK 3, distinct de pigAnticons (satire, anciennement pigAntivirus).

- Tableau de bord, analyses, historique, mises à jour.
- Analyse machine : racine et volumes locaux détectés par findmnt, sans franchir
  automatiquement les montages, sans suivre les liens ni analyser /proc, /sys,
  /dev et /run. Aucun privilège administrateur : les fichiers réservés à root
  ne sont pas garantis analysés. Les partages réseau ne sont pas inclus.
- Analyse rapide des dossiers Téléchargements/Bureau, programme et démarrage
  utilisateur ; analyses du dossier personnel, d'un fichier ou d'un dossier.
- Les erreurs, signatures périmées, interruptions et limites de scan ne sont
  jamais annoncées comme une machine saine. Pas de suppression/quarantaine
  automatique, ni de surveillance en temps réel.
- Historique des bilans (sans noms de fichiers), privé et local. Rapport
  détaillé dans l'interface et export uniquement à la demande.
- Freshclam actualise les signatures. Le timer système pigprotect-update.timer
  met à jour clamav, clamav-freshclam et pigprotect via les sources APT déjà
  configurées et vérifiées. La présence d'un service actif ne prouve pas à
  elle seule qu'une base récente est présente.
- Les nouvelles versions automatiques de pigProtect nécessitent le dépôt APT
  stable signé et son amorçage de confiance, pas encore activé. Pilote.

Tests : python3 -m unittest discover -s tests
Construction : sh build-deb.sh /chemin/de/sortie
