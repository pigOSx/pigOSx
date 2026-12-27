# Règle commune des applications pigOSx

Chaque application existante ou future adopte le même contrat au moment de sa migration :
- Identifiant stable `pig<nom>`, nom affiché, logo Signature propre, éditeur pigOSx.
- Version unique (source, paquet, fenêtre À propos) et date de version.
- Journal des changements, consultation des versions dans pigHub.
- Lanceur .desktop avec `X-PigOSx-Version` (ne pas confondre avec `Version=1.0` du format desktop).
- Recette de construction, tests, fiche `application.json` et inscription dans `packages.json`.
- Une application plus récente apparaît dans le catalogue généré sans modifier le code de pigHub.

Le catalogue public `versions.json` est généré après construction reproductible et signature APT de test par GitHub Actions. Il ne contient pas de commandes d'installation et distingue les constructions pilotes des versions destinées au canal stable. Il ne constitue pas un dépôt de paquets signé. Aucune construction n'est promue ou installée automatiquement par ce catalogue.

Les applications locales sont détectées même avant leur migration ; leur version reste inconnue si aucun numéro fiable n'est déclaré. La version d'un composant complémentaire (ex. pigHub Central) n'est pas celle de l'application principale.

Le service de production utilisera un dépôt APT signé, distinct du canal pilote. Mint conserve ses propres mécanismes de mises à jour ; les changements de majeure, dépôts tiers et Flatpak doivent être gérés par leur mécanisme de confiance respectif. Ne jamais exécuter des scripts téléchargés sans contrôle ; ne jamais désactiver la vérification des signatures ni supprimer les sauvegardes Timeshift.

Le pilote pigHub Central vérifie GitHub à son ouverture et toutes les 15 minutes tant qu'il est ouvert. Il conserve le dernier catalogue lu pour le mode hors connexion. Aucun inventaire local ni donnée personnelle n'est envoyé à GitHub. Les anciennes applications ne sont pas modifiées par ce pilote. L'intégration au pigHub local est explicite et sauvegarde son fichier avant ajout du bouton.
