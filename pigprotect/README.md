# pigProtect 0.1.0
Antivirus local natif GTK 3, distinct de pigAntivirus (satire).
Analyses à la demande de fichiers ou dossiers, via ClamAV officiel. Pas de
surveillance temps réel, pas de suppression ni de quarantaine automatiques.
Les alertes de limites heuristiques ne sont pas forcément des malwares.
Les fichiers non lisibles, signatures absentes/périmées et analyses interrompues
ne doivent jamais être présentés comme une analyse réussie.

Freshclam actualise les signatures. Le timer système pigprotect-update.timer
met à jour clamav, clamav-freshclam et pigprotect via les sources APT déjà
configurées et vérifiées. Il ne contourne ni signatures ni blocages APT.
La diffusion des nouvelles versions de pigProtect nécessite le dépôt APT stable
signé (et son amorçage de confiance), pas encore activé. Cette version est pilote.

Tests : python3 -m unittest discover -s tests
Construction : sh build-deb.sh /chemin/de/sortie
