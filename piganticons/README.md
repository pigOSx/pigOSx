# pigAnticons 1.2.1

<img src="assets/piganticons.png" width="100" alt="Emblème pigAnticons" />

Bureau présipautaire de détection des conneries. Nouveau logo : inspecteur porcin et interdiction du bonnet d'âne. Le programme conserve les fonctionnalités et les données de la version précédente. Il s'agit d'une simulation ludique et non d'un véritable logiciel antivirus ou de protection du système.

La version 1.2.1 installe un logo commun dans la fenêtre, le menu et les rapports. Le lanceur déclare un chemin absolu afin de ne pas subir le remplacement par un ancien thème.

## Construction pilote
```sh
python3 -m unittest discover -s tests -v
sh build-deb.sh
```

Le test vérifie les ressources et la cohérence de la version ; le paquet est destiné à être essayé sur Mint Cinnamon avant promotion stable. Les paramètres et l'historique utilisateur ne sont jamais joints à la distribution.
