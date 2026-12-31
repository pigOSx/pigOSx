# pigInstall — Couenne 0.1.0, pilote technique

**Objectif final : un seul fichier ISO amorçable**, utilisable sur PC Intel/AMD
et iMac Intel compatibles, avec Linux Mint Cinnamon, identité, applications et
assistant matériel pigOSx. Cette étape n'est pas cette ISO.

## Ce qui existe maintenant

- Un moteur Python 3 sans bibliothèque tierce. Par défaut, il inspecte le matériel
  local sans élévation de privilèges, ni téléchargement, ni changement de réglage.
- Détection du fabricant/modèle DMI, architecture, mode EFI, mémoire, batterie,
  GPU/pilote PCI, disque SSD/HDD (indication seulement), audio, Wi-Fi et écrans.
  XRandR est interrogé dans une session X11 ; sinon DRM fournit une indication
  des connecteurs et résolutions préférées, pas la géométrie effective de Cinnamon.
- Profil recommandé : iMac/Apple/portable/poste fixe, mono/multi-écrans,
  performance standard/légère et suggestion de mise à l'échelle par écran.
  Aucun DPI, mode vidéo, pilote, réglage de panneau ou effet graphique n'est imposé.
- Constructeur d'un seul fichier Python contenant les **six paquets pilotes
  actuellement validés** : pigProfil, pigHub Central, pigFileDialog, pigSpeed,
  pigVPN et pigZone32. Le bundle peut être contrôlé hors ligne.
- Installation volontaire sur un Linux Mint Cinnamon x86_64 **déjà installé**.
  Le script compare les versions installées, refuse les suppressions, simule APT,
  demande une confirmation explicite, journalise la configuration Cinnamon et les
  versions des paquets, puis laisse APT gérer les dépendances. Aucun dépôt tiers
  n'est ajouté. Un paquet déjà installé, de même version ou plus récent, est conservé.
- Le profil matériel initial est enregistré après une installation réussie, à part
  des préférences utilisateur, et jamais écrasé ; il reste consultatif.
- Aucun compte, clé privée, numéro de série, adresse MAC ou contenu de documents
  n'est collecté. Le rapport reste sur la machine sauf partage manuel.

## Construire et vérifier

Depuis la racine du dépôt :

```bash
python3 -m unittest discover -s tests -p test_piginstall.py -v
python3 tools/build_piginstall.py --output dist/pigInstall-Couenne-0.1.0-pilot.py
python3 dist/pigInstall-Couenne-0.1.0-pilot.py --verify-bundle
```

Le constructeur vérifie les SHA-256 du répertoire `validated-packages/pilot`.
Ces empreintes sont un contrôle d'intégrité et non une signature de publication.
Le fichier produit est un artefact expérimental : ne pas le présenter comme une
release stable ou un remplacement du futur dépôt APT signé.

### Sur le poste de test

Après sauvegarde, dans un Mint Cinnamon installé, ouvrir un terminal dans le
dossier contenant le fichier unique généré :

```bash
/usr/bin/python3 pigInstall-Couenne-0.1.0-pilot.py
```

Le diagnostic seul n'installe rien ; ajouter `--json` pour afficher le rapport
structuré et `--verify-bundle` pour vérifier les six paquets intégrés.
L'option `--install-pilot` est réservée à une machine de laboratoire sauvegardée
et nécessite de saisir la confirmation après la simulation APT. Les dépendances
peuvent nécessiter Internet. La trace d'avant installation n'est ni une image
du disque ni une garantie de retour automatique ; créer une sauvegarde externe
des fichiers et un instantané système avant les essais.

## Contrats de sécurité pour l'ISO à venir

- Amorçage live et diagnostic matériel **avant** toute écriture sur un disque.
- Le programme d'installation de Mint doit rester responsable des choix de disque,
  de partitionnement, de chiffrement, d'installation à côté ou de remplacement.
- Démarrage UEFI et BIOS hérité lorsque le socle le prend en charge ; ne jamais
  modifier les paramètres Secure Boot ni les protections Apple automatiquement.
- Aucun changement DPI/panneau irréversible : aperçu, confirmation, restauration.
  Respecter la disposition des écrans et le thème existants en mode mise à jour.
- Séparer l'identité visuelle commune, le profil matériel et le profil utilisateur.
  Le moteur de profil matériel ne doit ni écraser les préférences ni désinstaller
  des applications quand un écran, une station d'accueil ou un périphérique change.
- Utiliser exclusivement des réglages et des pilotes compatibles avec le socle
  Mint retenu ; aucune installation automatique de pilotes propriétaires à l'aveugle.
- Les mises à jour Linux Mint restent indépendantes ; versions pig stables et
  mises à jour automatiques uniquement après la mise en place d'APT signé.
- Pas de copie du dossier personnel du HP de référence ; seulement les composants
  publics, les valeurs par défaut et les ressources visuelles autorisées.

## Parcours de qualification

| Poste | Cas à vérifier en live, puis installation sur disque de test |
|---|---|
| HP Pavilion Intel, écran interne | Wi-Fi, son, webcam, luminosité, pavé tactile, batterie, veille, reprise, affichage, panneau |
| iMac Intel 27 pouces (année/modèle à préciser) | EFI, clavier Apple, Wi-Fi/Bluetooth, son intégré, vidéo, luminosité, 2560×1440 ou 5K selon modèle ; test sans modification de macOS |
| PC Windows Intel/AMD à deux écrans | UEFI/BIOS selon modèle, GPU, chaque écran et ses dimensions, ordre, écran principal, résolutions différentes, déplacements de fenêtres, débranchement/rebranchement ; test sans modification de Windows |
| Machine virtuelle | UEFI/BIOS, démarrage live, disque vierge, installation, redémarrage, mises à jour, accès au système de secours |
| Machine peu puissante | 4 Go de RAM/ancien disque : réactivité, réglage léger, pas de dégradation du panneau ou du login |

Le diagnostic a des tests sur données simulées, notamment iMac 5K et deux écrans
de densités différentes. **Ces configurations ne sont pas encore validées en réel.**

## Étapes restant à livrer

1. Finaliser l'inventaire public de pigOSx et emballer le thème, les fonds,
   les icônes, Vivaldi et tous les composants système/applications manquants.
2. Intégrer le profil matériel à pigProfil, fournir un aperçu graphique et une
   application réversible des choix d'écran et de performances.
3. Construire de manière reproductible une image live à partir d'une version
   prise en charge de Mint Cinnamon et authentifiée. Vérifier licences/marques.
4. Essayer l'installation complète en VM, puis sur les trois machines ci-dessus.
5. Mettre à disposition une ISO de test, son empreinte et ses instructions ;
   publier une version stable seulement après qualification.
