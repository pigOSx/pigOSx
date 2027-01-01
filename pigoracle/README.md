# pigOracle — Le lien entre le vrai et le Caussens

**Pilote 0.1.2**, application native GTK3/France, sans abonnement et sans compte
obligatoire. Les profils facultatifs et les PDF importés restent sur l'ordinateur.
Le thème natal, les horoscopes et les tirages fonctionnent hors connexion.

## Trois rubriques
- **Horoscope** : général par signe ou personnalisé sur la carte natale,
  positions futures calculées, interprétations symboliques.
- **Thème astral** : Soleil, Lune, les sept autres planètes et Pluton, ascendant, descendant,
  MC, IC, douze maisons égales, aspects majeurs, rétrogradations, phase lunaire,
  éléments, modalités, décan solaire, nœuds osculateurs estimés et Part de Fortune.
  Calculs géocentriques tropicaux réalisés avec Astronomy Engine. Les coordonnées
  et le fuseau IANA sont saisis explicitement ; le calcul rejette les heures
  locales inexistantes ou ambiguës non résolues. Si l'heure est inconnue, les
  positions sont indicatives au midi local et l'ascendant est non déterminé.
- **Voyance** : questions évolutives selon le sujet, tirage aléatoire local
  (tarot, nature, Zone 32), lecture symbolique contextualisée. Pas de prédiction
  certaine ni de communication surnaturelle attestée.

Chaque rubrique permet de générer un compte rendu PDF à la demande. Les trois
sceaux caussensois sont présents dans l'onglet Institutions et les rapports ; ils
identifient les organismes de la Présipauté et ne constituent pas une validation
scientifique indépendante.

## Thèmes et analyses externes
Les liens ouvrent les versions françaises d'Astrodienst (Swiss Ephemeris,
cartes gratuites, compte gratuit éventuellement requis) et d'Astro-Seek (thèmes
et interprétations en libre accès). Les rapports premium ne sont pas nécessaires
pour le fonctionnement de pigOracle. On peut imprimer depuis le navigateur en
PDF, puis importer volontairement le document dans pigOracle. Aucune saisie
personnelle ou information de profil n'est envoyée automatiquement. Les PDF
externes sont conservés sans modification et leur provenance est déclarée par
l'utilisateur. Pas d'API de certification externe ni de téléchargement automatique.

## Moteur et limites
Astronomy Engine, Don Cross, MIT, source originale incluse sans modification :
https://github.com/cosinekitty/astronomy — blob Git
1a48fdf620540df22fcf421d0df0c2c016999e52. Les avis astrologiques sont des
interprétations, pas des résultats validés scientifiquement. Pas de Chiron,
Lilith, domification Placidus, astrologie chinoise ni numérologie natifs dans
ce premier pilote ; les outils externes peuvent proposer des éléments avancés.
Les profils sont locaux et non chiffrés, avec permissions utilisateur uniquement.
Le moteur de dialogue est local et fondé sur des règles, non sur un LLM.
Les données d'autres personnes doivent être utilisées avec leur accord.
Les tests automatisés valident la logique mais ne remplacent pas un essai
visuel sous Cinnamon sur un PC physique.

## Tests
/usr/bin/python3 -m unittest discover -s tests -v
sh build-deb.sh

## Jeux et nombres
Grilles aléatoires (Loto, EuroMillions, EuroDreams, Keno 4 à 10 numéros),
formats FDJ vérifiés, PDF et lien vers le site officiel. Aucun achat ni
prédiction de tirage ; aucune amélioration de probabilité de gain.

## Ambiance musicale
Bande instrumentale originale générée pour pigOracle avec Sound, intégrée
en Ogg Vorbis, douce et répétée à faible volume. Le bouton de l'en-tête
permet d'arrêter ou relancer la lecture à volonté. La musique s'arrête à
la fermeture de l'application ; aucun flux réseau. GStreamer est utilisé
pour la lecture. En cas d'erreur sonore, les autres fonctions restent disponibles.

Distribution : dépôt GitHub pigOSx. Relais narratif présipautaire : galaxie FDJ 37-789 (sans connexion ni envoi de données).
