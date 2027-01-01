# pigOracle — Le lien entre le vrai et le Caussens

**Portail 0.2.3**, application native GTK3/France, sans abonnement et sans compte
obligatoire. Les profils facultatifs et les PDF importés restent sur l'ordinateur.
Le thème natal, les horoscopes et les tirages fonctionnent hors connexion.

## Les univers de consultation
- **Horoscope** : général par signe ou personnalisé sur la carte natale,
  positions futures calculées, interprétations symboliques. Huit rubriques détaillées,
  conseils renouvelés chaque jour, symboles et affinités, aspects par domaine et
  PDF structuré. Horizons semaine, mois, trimestre et année : panorama
  d’aspects échantillonnés et lecture détaillée à la date finale. La lecture
  quotidienne est stable à midi local.
- **Thème astral** : Soleil, Lune, les sept autres planètes et Pluton, ascendant, descendant,
  MC, IC, douze maisons égales, aspects majeurs, rétrogradations, phase lunaire,
  éléments, modalités, décan solaire, nœuds osculateurs estimés et Part de Fortune.
  Calculs géocentriques tropicaux réalisés avec Astronomy Engine. Les coordonnées et le fuseau IANA se remplissent après choix d'une ville ;
  le réglage manuel demeure disponible. Le calcul rejette les heures
  locales inexistantes ou ambiguës non résolues. Si l'heure est inconnue, les
  positions sont indicatives au midi local et l'ascendant est non déterminé.
- **Voyance** : questions évolutives selon le sujet, tirage aléatoire local
  (tarot, nature, Zone 32), lecture symbolique contextualisée. Pas de prédiction
  certaine ni de communication surnaturelle attestée.

Le portail accueille le visiteur avec onze portes, dont une étude symbolique de
numérologie, une lecture d’affinités par deux dates, et des ressources externes.
Les trois oracles ont des jeux de cartes distincts ; tarot à 22 arcanes majeurs.
Chaque consultation permet de générer et d'ouvrir immédiatement un compte rendu PDF
privé (pigPDF si installé, lecteur système sinon), sans dialogue Enregistrer sous. Les trois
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
Lilith, domification Placidus ni synastrie complète native ; les outils externes peuvent proposer des éléments avancés.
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
permet d'arrêter ou de relancer la lecture à volonté. L'ambiance démarre à l'ouverture, comme dans la version précédente. La musique s'arrête à
la fermeture de l'application ; aucun flux réseau. GStreamer est utilisé
pour la lecture. En cas d'erreur sonore, les autres fonctions restent disponibles.

Distribution : dépôt GitHub pigOSx. Relais narratif présipautaire : galaxie FDJ 37-789 (sans connexion ni envoi de données).


## Recherche de villes et confidentialité
Une petite liste locale est disponible sans Internet. La recherche facultative en ligne
interroge Open-Meteo Geocoding (données GeoNames, usage gratuit non commercial),
uniquement avec le nom de la ville à la demande de l’utilisateur. Ne transmet ni nom,
ni date, ni heure de naissance, ni contenu de consultation. Le résultat désigne le
centre de ville ; l’utilisateur doit choisir le lieu correspondant. En cas d’échec,
utiliser la liste locale ou le réglage avancé.

La piste originale de 45 secondes contient une ambiance de clochettes pastorales
et a été générée avec Sound ; elle est encodée en Ogg Vorbis avec fondus.

Accès libre : aucune consultation pigOracle ne demande de compte, de paiement ou d'abonnement.
Les services externes restent facultatifs et peuvent proposer leurs propres options payantes,
qui ne sont ni nécessaires ni intégrées à pigOracle. Le tirage immédiat permet une lecture
symbolique de trois cartes sans profil ni questionnaire.

## Centre CRAACNPC — cartes et consultations
Le Centre de Recherche Astrologique Alien Catholique Nucléaire et Porcin de Caussens adopte son nouveau blason bleu et or dans l’en-tête, l’accueil, les institutions, l’icône et chaque PDF interne. Adhésion volontaire et gratuite : ouvrir ou créer un profil, cocher l’adhésion, enregistrer, puis ouvrir sa carte de membre PDF (85,6 × 54 mm sur A4). Identifiant propre au profil, conservé localement, pas de registre central. Les données et fichiers personnels restent sur l’ordinateur ; seules les versions du logiciel sont distribuées aux autres PC. Les anciens PDF ne sont pas modifiés. Les rapports générés peuvent être ouverts immédiatement, enregistrés ou archivés explicitement dans le profil.

Zodiaque chinois : limites du Nouvel An lunaire 1900–2100, données ChineseZodiac.com v1.0.0, CC BY 4.0 (https://chinesezodiac.com/data/chinese-calendar), 1900 : Greater China Factbook. Biorythmes traditionnels : cycles sinusoïdaux de 23, 28 et 33 jours, sans valeur médicale ou prédictive. Les rapports de bilan intègrent le portrait et les courbes symboliques.

## Éphéméride quotidienne
La date du jour, le saint ou la fête et une courte notice apparaissent à l’accueil. Source Nominis (Conférence des évêques de France), lien vers la fiche, requête limitée à la date du jour. Cache local partagé en lecture avec pigMétéo ; notices originales pour quelques fêtes fixes, dont le 1er janvier. Sans Internet ni cache, la date reste visible et l’indisponibilité est signalée. Actualisation au changement de jour sans relancer l’application.

La Porte de l’infini : texte original de réflexion quotidienne, sceau symbolique déterminé uniquement par la date, dévoilement animé et PDF à la demande. Aucun message surnaturel attesté. Fond cosmique original créé pour l’application.

