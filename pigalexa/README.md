# pigAlexa — pilote local 0.4.0

**État :** pilote local testé avec l'utilisateur, pas de publication stable ni de téléchargement GitHub actif. Application indépendante, non affiliée à Amazon.

## Fonctions

- Reprise de session locale à partir des jetons mémorisés (pas de stockage du mot de passe ni du code 2FA).
- Pièces, groupes audio et appareils individuels ; mixeur de volume individuel et harmonisation des enceintes en ligne.
- Marche/arrêt individuel des prises et équipements dont les fonctions électriques sont identifiées ; commandes de groupe.
- Consultation, création, modification et annulation des alarmes lorsque l'API du compte le permet.
- Interface native GTK 3 suivant les couleurs du thème Cinnamon, avec identité visuelle pigAlexa.

## Validation du 30 décembre 2026

- Installateur local : `pigAlexa-0.4.0.py`, SHA-256 `92eab9d3915a7740e97790ba7fcc9cb132f1f90426f1a34c935ecb321ef65201`.
- Archive et syntaxe vérifiées, 24 tests simulés réussis ; ressources graphiques et CSS GTK chargées.
- Retour utilisateur positif sur le pilote local, sans validation exhaustive du matériel, des régions et des comptes.
- Aucune identification, configuration personnelle, donnée Alexa ou jeton d'authentification n'est inclus dans ce dépôt public.

## Avant distribution

- Préserver la version 0.4.0 locale et ses données de session ; vérifier les migrations, le retour arrière et l'installation sur un second poste.
- Rapatrier le code et l'installateur dans un espace de développement privé ; ne pas assimiler un installateur Python à un code source confidentiel (son contenu est extractible).
- Vérifier les licences des dépendances, les règles d'utilisation des services et des marques Amazon, et les fonctions selon le matériel.
- Préparer la recette Debian et les tests selon la [norme pigOSx](../docs/application-standard.md) ; intégrer ensuite à la chaîne de construction et au catalogue de versions généré.
- Ne pas activer les mises à jour automatiques tant que la distribution APT signée et les vérifications ne sont pas prêtes.

## Compatibilité du pilote local

Linux Mint/Cinnamon avec Python 3.13 ou supérieur, GTK 3 et environnement Python isolé. Le moteur Alexa est épinglé à `aioamazondevices==18.6.0`. L'accès Amazon est nécessaire ; le fonctionnement dépend des services et des capacités exposées par le compte.
