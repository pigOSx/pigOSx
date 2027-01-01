# Distribution pigOSx — règle de projet 2027

## Objectif
GitHub est la source de référence des versions, des recettes, des tests et des
paquets. Aucun nouveau logiciel ou correctif pigOSx ne doit être considéré comme
livré tant que sa publication et son canal de mise à jour n'ont pas été préparés.

La distribution des logiciels publics sélectionnés se fait via un dépôt Debian
APT signé. Le paquet collectif `pigosx-suite` dépend des versions minimales du
catalogue approuvé : une nouvelle dépendance installe la nouvelle application.
Les postes inscrits exécutent le timer système toutes les deux heures environ
et rattrapent un contrôle manqué après redémarrage. L'inscription initiale est
une opération d'administration nécessaire une seule fois par machine.

## Règles de livraison
1. Conserver les sources ou l'archive de référence dans le dépôt adapté.
2. Incrémenter la version du paquet pour toute modification de son contenu.
3. Vérifier les dépendances, les tests, les installations et les migrations.
4. Mettre à jour `packages.json` et, après validation, `fleet-release.json`
   avec le commit immuable et la nouvelle version du paquet collectif.
5. Le workflow `publish-fleet.yml` construit et signe le dépôt avec la clé dédiée,
   distincte des comptes utilisateurs. Le client APT vérifie les signatures.
6. Ne jamais demander au propriétaire de recopier manuellement les mêmes
   correctifs sur ses deux machines après leur inscription.

Les données, réglages d'écran, résolution, DPI, panneaux, périphériques,
profils réseau, comptes, favoris, trousseaux et jetons restent locaux.
Les modifications spécifiques au matériel sont détectées et traitées
localement ; la synchronisation ne remplace jamais aveuglément ces réglages.
Le code privé, les clés de signature et les identifiants ne sont pas publiés
dans le dépôt public.

## État au 1er janvier 2027
- Catalogue public 0.1.2 préparé : pigProfil, pigHub Central, pigZone32,
  pigFileDialog, pigSpeed, pigVPN, pigProtect, pigAnticons, pigBoot,
  pigCalendar et pigTV. Les deux derniers sont des archives existantes
  vérifiées et conservées sans modification (tests statiques et intégrité,
  pas de retest matériel complet).
- pigMail : sources Linux 0.6.6 dans son dépôt GitHub privé.
- pigContinuity : dépôt GitHub privé pour le projet Android. APK signé public
  dans le chemin de distribution dédié ; distribution PC à finaliser.
- Les autres composants historiques issus de l'installateur Couenne
  (pigStyle, pigRepair, pigFirefox, pigHub complet, thèmes, pigAlexa, pigWord,
  pigArchive, pigPDF, pigOffice, pigChronos, pigCadeaux, pigCoucou, pigEasyInstall,
  pigMusic, pigSpotify, pigCast et outils système) restent à intégrer ou valider
  dans un catalogue de mises à jour adapté. Ne pas les annoncer comme gérés
  automatiquement tant que leur recette et leur migration ne sont pas testées.
- Publication signée : workflow et scripts d'activation présents ; la
  configuration de la clé de publication et l'inscription des deux PC
  restent à confirmer. Ce document n'atteste pas que le canal est opérationnel.

## Dépôts privés
Conserver les sources pigMail et pigContinuity dans leurs dépôts privés.
Un canal de distribution privé doit utiliser une authentification de lecture
et des artefacts vérifiés ; ne jamais publier les paquets Python contenant
du code privé dans le catalogue public par commodité.

## Correctif icônes 0.1.12

Le canal signé 0.1.11 publiait pigHub Central 0.1.5 tandis que les icônes dynamiques 2.0 étaient encore sur la branche pilote. Le paquet 0.1.7 contient désormais le correctif avec migration locale automatique, sauvegardes et rattrapage à la connexion. Le paquet collectif 0.1.12 conserve la sélection des douze composants existants. Sur un poste déjà inscrit, fermer pigHub puis exécuter :

```bash
sudo systemctl start pigosx-suite-sync.service && systemctl --user daemon-reload && systemctl --user start pighub-icon.timer pighub-icon.service
```

La distribution dépend de la publication signée réussie. Vérifier `apt-cache policy pighub-central`, puis `systemctl --user status pighub-icon.service` et rouvrir le Hub. Les composants historiques non empaquetés ne bénéficient pas magiquement du canal APT.

## Correctif graphique global 0.1.13

Le paquet pigHub Central 0.1.8 fournit une banque graphique officielle issue du parcours complet, avec les fichiers pigMail/Nemo les plus récents du correctif de barre. Les véritables logos d'applications empaquetées sont prioritaires. Le timer de session réconcilie les raccourcis locaux et du bureau, les anciens fichiers du Hub et les icônes existantes des thèmes pigOSx/hicolor. Le thème actif, les favoris, les commandes des raccourcis et les écrans sont préservés ; toute modification est précédée d'une sauvegarde dans ~/.local/state/pigosx-icons. Les fenêtres déjà ouvertes peuvent nécessiter une nouvelle ouverture. Les ressources d'applications privées, tierces ou historiques absentes de la banque ne sont pas inventées.

pigAnticons 1.2.2 résout le conflit de deux constructions portant 1.2.1 ; il conserve les textes institutionnels du canal stable et reprend le nouveau dessin du commissaire de la branche pilote. pigMétéo 0.1.0 est ajouté aux dépendances de pigosx-suite, avec son logo et son entrée de catalogue, pour les postes inscrits. Tests automatisés et construction reproductible validés ; rendu graphique sur Mint à confirmer.
