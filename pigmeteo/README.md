# pigMétéo 0.1.5

<img src="assets/pigmeteo.png" width="100" alt="Logo pigMétéo" />

Application météo illustrée pour pigOSx / Linux Mint Cinnamon, avec la participation de l’Institut Présipautaire de Météorologie. Interface entièrement en français, thème clair/sombre et accent système si suffisamment contrasté, soleil, lune, nuages, pluie, neige et orages animés. Les animations respectent la préférence de réduction des mouvements exposée par le moteur graphique.

- Caussens au premier démarrage (lieu prédéfini, pas de géolocalisation).
- Recherche mondiale de villes ou codes postaux. Cliquez sur l'étoile pour enregistrer le lieu de démarrage.
- Conditions actuelles estimées par les modèles, température ressentie, vent, humidité, pression, probabilité de pluie.
- Prévisions par heure et sur 7, 14 ou 16 jours, sélection d'une journée, graphiques de température, pluie et vent, lever/coucher du soleil, UV et rafales.
- Actualisation toutes les 30 minutes pendant l'utilisation, cache privé et indication explicite lorsque les données ne sont plus à jour.
- Unités Celsius et km/h par défaut, modifiables dans les réglages.

- Éphéméride de la date sélectionnée : fête, repère biographique et court extrait Nominis, avec lien vers la notice. Cache local des jours consultés ; la météo reste indépendante en cas de panne. Seule la date est envoyée à Nominis.

- Raccourci sur le bureau créé une seule fois par utilisateur à la prochaine ouverture de session ou au premier lancement. Aucun raccourci existant n’est écrasé ; suppression volontaire respectée.

## Installation locale pilote

Télécharger le paquet, puis dans le terminal :

    sudo apt install "$(xdg-user-dir DOWNLOAD)/pigmeteo_0.1.5_all.deb"

Lancer pigMétéo depuis le menu des applications. APT installe les dépendances officielles GTK et WebKitGTK. Le lanceur déclare l'identifiant et la version pour la détection par pigHub. Aucun compte n'est nécessaire.

- Bandeau expérimental de vigilance départementale (France métropolitaine) pour aujourd’hui et demain. Alertes Météo-France via MeteoAlarm ; département identifié grâce à l’API Géo. Aucun compte. En cas d’erreur ou d’absence d’information, aucun statut vert n’est inventé. Vérifier systématiquement le bulletin officiel.

## Données et confidentialité

Prévisions Open-Meteo (https://open-meteo.com/), géocodage GeoNames / Open-Meteo, données sous CC BY 4.0. Le service gratuit est destiné à un usage non commercial et soumis à ses limites d'usage. La recherche et les coordonnées de la ville sélectionnée sont envoyées aux services concernés ; aucune géolocalisation GPS ni télémétrie pigOSx. Réglages et dernières données sont conservés localement dans les dossiers XDG. Les prévisions à échéance longue sont moins fiables. L'application n'est pas un système officiel de vigilance météo.

## Construction et vérifications

    python3 -m unittest discover -s tests -v
    node --check src/app.js
    sh build-deb.sh

Les tests unitaires simulent les services réseau et vérifient les réglages, la validation, la mise en cache, la gestion des erreurs et le serveur local. La recherche et les 16 jours de prévisions ont également été vérifiés auprès de l'API réelle pour Caussens. Le rendu GTK/WebKit et l'intégration sur une installation Mint réelle restent à valider avant promotion stable.

Version pilote : aucun remplacement de composants système, aucune mise à jour automatique ajoutée au système.
