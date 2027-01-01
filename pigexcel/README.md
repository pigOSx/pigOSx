# pigExcel 0.1.0 — édition pilote pigOSx

Tableur natif dérivé de GridCraft v0.20.0 (MIT/Apache-2.0), issu de https://github.com/storytold/gridcraft. Le moteur, les formules et les fonctions existantes sont conservés. Les fichiers d'origine sont téléchargés avec un SHA-256 fixé; le script de rebranding applique une surcouche stricte et le paquet Debian est produit par compilation. Les licences et crédits d'origine sont conservés. L'icône pigExcel dérive du logo pigWord de Jean, générée pour pigOSx.

Installation sur Linux Mint : exécuter `python3 pigExcel-0.1.0-Pilote.zip`. Le terminal propose l'installation des dépendances et la compilation. Prévoir une connexion Internet, Rust 1.95 ou récent et 20 Go libres. Le paquet final ne modifie aucun document ni association de fichiers par défaut. Désinstallation : `sudo apt remove pigexcel`. Les préférences sont séparées ( ~/.config/pigexcel ).

Le pilote désactive le mécanisme de mise à jour GridCraft pour éviter tout retour au branding d'origine. Le dépôt signé pigOSx pourra gérer les mises à jour après validation, pas avant. Traduction française native là où disponible; les formules localisées ne sont pas promises. Les fichiers Excel complexes, macros et fonctions spécifiques doivent être testés sur des copies.

La compilation et l'interface graphique doivent être vérifiées sur une machine disposant de Rust. Le script de rebranding, le paquetage et la syntaxe shell peuvent être testés sans compilation.
