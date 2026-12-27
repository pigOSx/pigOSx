# pigOSx 1.0 « Couenne » — plan ISO

## Le principe

Une image installable et essayable en mode live, construite à partir d'une image officielle propre de Linux Mint Cinnamon. Le bureau, les thèmes, les applications et leurs réglages par défaut sont apportés par une couche pigOSx. Le mécanisme officiel de mise à jour de Linux Mint reste intact. Le projet n'est pas un fork du noyau ni des dépôts Linux Mint.

## Étapes de réalisation

- [ ] Inventorier uniquement les éléments publics à récupérer du poste de référence : thèmes, logos, fonds, lanceurs et code des applications pig. Exclure les courriels, comptes, historiques, identifiants, clés et paramètres personnels.
- [ ] Choisir une version officielle de Linux Mint encore prise en charge, documenter sa référence et vérifier la signature et l'empreinte de l'image d'origine.
- [ ] Construire la couche pigOSx sous forme de composants installables, avec versions, dépendances, licences et procédures de retrait.
- [ ] Intégrer pigProfil afin de proposer un choix de profil au premier démarrage après installation ; vérifier le changement de profil ultérieur sans suppression ni réinstallation des applications.
- [ ] Installer ces composants sur une machine virtuelle issue de l'image officielle, sans modifier les dépôts ou le gestionnaire de mises à jour de Mint.
- [ ] Automatiser la construction de l'image personnalisée dans un environnement isolé et reproductible. Vérifier les licences et règles d'usage des marques avant redistribution.
- [ ] Vérifier le démarrage UEFI et, lorsque pris en charge, le BIOS hérité ; documenter les limites et tester sur plusieurs configurations Intel/AMD.
- [ ] Vérifier en machine virtuelle le mode live, l'installation sur disque vierge, le redémarrage, la mise à jour Linux Mint et la mise à jour des paquets pigOSx.
- [ ] Tester sur matériel physique et vérifier notamment Wi-Fi, son, écran, mise en veille, périphériques et accès aux données personnelles uniquement après choix explicite de l'utilisateur.
- [ ] Publier une version de test clairement identifiée, accompagnée des sommes de contrôle, instructions de vérification, prérequis, avertissements de sauvegarde et notes de compatibilité.
- [ ] Publier une version stable uniquement après validation.

## Parcours utilisateur

Un utilisateur Windows télécharge l'image ISO officielle du projet, vérifie son intégrité, prépare une clé USB, démarre dessus et essaie pigOSx. Il choisit ensuite de conserver son système ou de procéder à l'installation après sauvegarde, sans effacement automatique.

Les détenteurs d'un Linux Mint compatible peuvent installer la couche pigOSx séparément. La compatibilité ne sera annoncée que pour les configurations effectivement vérifiées.

## État actuel

La structure de distribution et le catalogue des projets existent. L'image ISO n'est pas encore construite et aucun téléchargement de système n'est proposé.
