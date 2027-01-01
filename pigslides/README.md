# pigSlides 0.1.0 — présentation et diaporama, édition pilote

Dérivé de DeckCraft v0.21.0, projet libre (MIT/Apache-2.0) https://github.com/storytold/deckcraft. Le moteur, les outils de création et les fonctions existantes de présentation restent intacts. Le programme charge la source officielle avec un SHA-256 fixé et applique l'identité originale pigOSx, sans prétendre reproduire l'interface propriétaire de Microsoft. Les licences et crédits d'origine sont conservés.

Le pilote Linux Mint compile le code Rust puis installe un .deb local. Exécuter `python3 pigSlides-0.1.0-Pilote.zip`. Prévoir Internet, Rust 1.95 ou récent, et 20 Go d'espace. Désinstallation : `sudo apt remove pigslides`. Les documents et associations par défaut ne sont pas modifiés. Les préférences, la récupération et le dictionnaire pigSlides sont isolés de DeckCraft.

DeckCraft est en alpha : vérifier le rendu et la compatibilité des fichiers PPTX complexes sur des copies. Les mises à jour automatiques de l'amont sont désactivées; la publication pigOSx sera décidée après validation. La compilation et le test de l'interface graphique exigent une machine Rust/Linux; les tests locaux ne vérifient que l'overlay et le paquetage.
