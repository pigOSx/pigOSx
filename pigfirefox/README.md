# pigFirefox 3.4 — Smart Glass (31 décembre 2026)

Instantané du pilote personnalisé. Le logo simplifié approuvé est embarqué dans le script autoportant.

## Intégration retenue

- Firefox officiel reste le moteur et conserve les mises à jour de Linux Mint et de son canal de distribution. Pas de modification du binaire.
- pigFirefox est le navigateur par défaut de pigOSx. Vivaldi reste disponible et personnalisé, mais n'est plus le navigateur par défaut. Le choix de l'utilisateur doit rester possible.
- Identité pigFirefox commune (lanceurs, bureau, menu, panneau, pigHub lorsque les lanceurs sont utilisés).
- Smart Glass : couleurs claires et sombres selon le thème système, contraste et accent rose. La personnalisation locale reste dépendante des évolutions de Firefox.
- Synchronisation de l'identité et icône dynamique de pigCalendar affichant le jour du mois, selon les composants locaux disponibles.
- Toutes les applications pig doivent déléguer les liens externes au navigateur par défaut (xdg-open/Gio) ; ne pas coder Vivaldi en dur. pigTV conserve sa lecture intégrée. Cette règle est une exigence d'intégration, pas une certification de chaque application existante.
- La migration des favoris Vivaldi doit préserver la hiérarchie et la barre des favoris, sans doublons, avec sauvegarde avant remplacement et choix explicite. Elle n'est pas incluse dans ce pilote 3.4. Ne jamais transférer de données personnelles dans GitHub.

## Essai local

Sur Linux Mint Cinnamon avec Firefox installé, lancer Firefox une première fois et le quitter normalement. Télécharger le script et exécuter :

```bash
/usr/bin/python3 "$(xdg-user-dir DOWNLOAD)/pigFirefox-3.4.py"
```

SHA-256 : `6ffddc248d862d31c7319eb41d8a6db6ac56d20212ab3f2ec409059b49025225`

Les modifications d'identité et de thème sont locales. Le script ne constitue ni une ISO ni un installateur complet de pigOSx. Ne pas l'utiliser sous Windows. Validation sur un second PC et intégration au futur pigInstall restent à faire.

## Installation commune avec dictionnaire français (révision 3.4.1)

Sur une installation native de Firefox sous Linux Mint, ouvrir Firefox une première fois et le quitter normalement. Depuis la racine du dépôt :

```bash
python3 pigfirefox/install.py --langue fr_FR
```

Le point d'entrée commun prépare le dictionnaire français officiel du catalogue Mozilla (Algoo) via la politique Firefox Extensions.Install, puis exécute le pilote 3.4 inchangé. Le téléchargement signé se fait par Firefox au prochain démarrage connecté. Le français est ajouté comme préférence par défaut non verrouillée, sans écraser un choix explicite de l'utilisateur ni les politiques existantes. Aucun changement des mises à jour ou du moteur. Seul le module de politique système utilise sudo. Pour une langue autre que le français, l'étape du dictionnaire est ignorée. Si Firefox est déjà personnalisé, utiliser `--dictionnaire-seul` pour ne modifier que la politique linguistique.

L'installation se contrôle dans `about:policies` et dans le menu contextuel Langues. Le module couvre le paquet natif de Mint ; Snap et Flatpak ne sont pas traités. Une sauvegarde de la politique précédente est créée avant modification. Si un conflit de politiques est détecté, le module s'arrête au lieu d'écraser la configuration.

Tests de fusion, idempotence, conservation des préférences et sauvegarde réalisés hors Firefox. Le téléchargement réel par Firefox et la sélection automatique sur un profil neuf restent à valider sur matériel.
