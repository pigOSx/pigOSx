# pigStyle 3.4.2 — Collection Signature (pilote)

Quatre fonds d’écran originaux pigOSx : Glass, Midnight, Pearl et Fusion. JPEG 3840 × 2160 issus de visuels générés puis agrandis. Le menu Fonds d’écran choisit un fond fixe, automatique ou personnel. Le mode automatique suit les changements de thème, y compris les thèmes futurs. Noël conserve son image dédiée lorsqu’elle existe et Fusion correspond à Réveillon.

La 3.4.2 force les noms des icônes du bureau en blanc légèrement renforcé, avec une ombre sombre, pour rester lisibles sur chaque fond. Les fenêtres ordinaires de Nemo ne sont pas concernées. La syntaxe CSS est validée ; le contraste sur le PC de contrôle reste à confirmer.

La 3.4.1 ajoute une règle GTK3 ciblée pour empêcher la fenêtre de bureau Nemo de masquer le papier peint avec un fond opaque. Elle préserve l’apparence de l’explorateur normal et redémarre uniquement le processus des icônes de bureau. Ce correctif répond au symptôme observé sur le PC de contrôle ; la validation visuelle sur ce PC reste à faire.

## Mise à jour locale

Prérequis : pigStyle installé (3.2, 3.3, 3.4 ou 3.4.1), session graphique Linux Mint Cinnamon, Python 3, GTK3/Gio. Le correctif conserve les thèmes, les comptes et les applications existantes. Une version différente n’est acceptée que si les points d’intégration sont reconnus.

- [Installateur autonome 3.4.2](releases/pigStyle-3.4.2-Fonds.py) — dernière version pilote.
- [Installateur 3.4.1](releases/pigStyle-3.4.1-Fonds.py) — historique, transparence sans correction de contraste.
- [Installateur 3.4](releases/pigStyle-3.4-Fonds.py) — historique, possible bureau opaque ; utiliser 3.4.2.
- [Sommes SHA-256](SHA256SUMS).

Après téléchargement, lancer sans sudo :

```bash
/usr/bin/python3 "$(xdg-user-dir DOWNLOAD)/pigStyle-3.4.2-Fonds.py"
```

Retour arrière de la dernière installation :

```bash
/usr/bin/python3 "$(xdg-user-dir DOWNLOAD)/pigStyle-3.4.2-Fonds.py" --rollback
```

## Sources et actifs

- [pigstyle](src/pigstyle) : source intégrale de pigStyle 3.4.2.
- [pigwallpapers.py](src/pigwallpapers.py) : sélection et GSettings.
- [patchstyle.py](src/patchstyle.py) : modification ciblée et règle de transparence.
- [installer.py](src/installer.py) : installateur et sauvegardes.
- [Fonds d’écran](wallpapers/) : les quatre fichiers JPEG autonomes.
- [build_installer.py](build_installer.py) : construction de l’installateur à partir des sources.
- [Tests](tests/) : schémas de test et vérifications GSettings isolées.

Depuis ce dossier :

```bash
python3 build_installer.py
/usr/bin/python3 build/pigStyle-3.4.2-Fonds.py --self-test
glib-compile-schemas tests
GSETTINGS_SCHEMA_DIR="$PWD/tests" GSETTINGS_BACKEND=memory /usr/bin/python3 tests/test_wallpapers.py
```

Tests réalisés : intégrité des quatre JPEG, compilation Python, parsing GTK3, GSettings simulé (un et deux écrans), choix fixe et automatique, installation et retour arrière avec restauration exacte du CSS. L’installateur a été reconstruit à l’identique depuis ces sources.

## Explorateur adaptatif (3.3, conservé)

Surcouche d’icônes ambre et ardoise pour Nemo, avec variantes claire et sombre et héritage du thème d’icônes existant. Les anciennes icônes de dossiers appliquées par pigOSx sont reconnues par leur URI et leur nom exact ; leurs métadonnées sont journalisées avant modification et restaurées lorsque l’option est désactivée. Les icônes personnelles non reconnues restent intactes.

Dans pigStyle → Explorateur : Automatique, Toujours clair, Toujours sombre, Icônes et apparence d’origine. Le thème des décorations système reste géré par Cinnamon ; rouvrir les fenêtres Nemo si nécessaire.

L’installateur cumulatif pigMail/pigStyle est conservé dans le dépôt privé pigOSx/pigMail. Cette collection est un pilote, pas un paquet APT stable ni une ISO générale.
