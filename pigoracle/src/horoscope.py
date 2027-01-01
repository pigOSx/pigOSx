"""Rich, original symbolic readings; no external service or predictive claims."""
import oracle as o
import hashlib

# Each sign has its own vocabulary, strengths, watchpoint and symbolic palette.
PORTRAITS = (
    ("l'élan et la franchise", "l'impatience", "rouge corail", "ouvrir un chemin plutôt que forcer une porte"),
    ("la constance et le sens du concret", "la résistance au changement", "vert mousse", "construire à votre rythme en laissant une place à la nouveauté"),
    ("la curiosité et la vivacité d'esprit", "la dispersion", "jaune ambre", "transformer une conversation en une idée réalisable"),
    ("l'écoute et le sens du foyer", "le repli sur soi", "argent nacré", "exprimer vos besoins avec autant de douceur que de clarté"),
    ("la générosité et la créativité", "le besoin de reconnaissance", "or solaire", "partager votre lumière sans attendre les applaudissements"),
    ("la précision et le discernement", "le perfectionnisme", "vert sauge", "privilégier ce qui est utile à ce qui est parfait"),
    ("la diplomatie et le sens de l'harmonie", "l'indécision", "rose poudré", "chercher un accord qui respecte aussi vos propres besoins"),
    ("la profondeur et la persévérance", "la méfiance", "grenat", "faire de votre intensité une force de transformation"),
    ("l'enthousiasme et l'ouverture", "les promesses trop rapides", "bleu indigo", "élargir vos horizons sans perdre de vue vos engagements"),
    ("la patience et l'ambition", "la rigidité", "brun cuivre", "laisser du temps aux projets qui comptent vraiment"),
    ("l'indépendance et l'inventivité", "la distance émotionnelle", "bleu électrique", "mettre une idée originale au service d'un projet commun"),
    ("l'imagination et l'empathie", "le manque de limites", "violet lavande", "donner une forme concrète à votre sensibilité"),
)

# Each domain has its own independent rotating collection of original texts.
# A real astronomical aspect is attached when one is present; these are reflections,
# not statements of future events or scores.
DOMAINS = (
    ("Amour et relations", ("Vénus", "Lune"), (
        "En couple, réservez un moment à deux, sans chercher à résoudre tous les désaccords. Si vous êtes célibataire, laissez une rencontre se développer sans vous imposer de scénario.",
        "Accueillez les petites attentions et dites ce que vous appréciez chez l'autre. Célibataire, réfléchissez aux qualités qui vous font vous sentir libre et respecté.",
        "Une discussion sincère peut donner du relief à votre vie affective. En couple, préférez une demande claire aux sous-entendus ; célibataire, gardez la curiosité sans brûler les étapes.",
        "Faites de la place à vos propres envies autant qu'à celles de l'autre. Que vous soyez en couple ou non, une relation équilibrée commence par des limites respectées.",
        "Misez sur la tendresse dans les gestes simples. Si vous cherchez à rencontrer quelqu'un, privilégiez les échanges qui vous ressemblent plutôt que la recherche de validation.",
    )),
    ("Travail et projets", ("Mercure", "Mars", "Saturne"), (
        "Choisissez une priorité réalisable et donnez-lui un créneau réservé. Un échange avec une personne de confiance peut aider à préciser la prochaine étape.",
        "Reprenez une tâche laissée en suspens : découpez-la en actions simples. Avant d'accepter un nouvel engagement, clarifiez ce qui est déjà attendu de vous.",
        "Une idée mérite d'être mise par écrit avant d'être discutée. Identifiez les moyens disponibles, les contraintes et la personne avec qui en parler.",
        "Accordez une place aux travaux de fond qui passent inaperçus. Sollicitez un retour concret plutôt que d'essayer de deviner les attentes de votre entourage professionnel.",
        "Si plusieurs projets vous attirent, distinguez ce qui est urgent de ce qui compte sur le long terme. Laissez-vous le droit de réviser votre organisation.",
    )),
    ("Argent et organisation", ("Jupiter", "Saturne", "Vénus"), (
        "Prenez le temps de relire vos engagements et de distinguer envies et besoins. Une décision financière mérite des informations vérifiables, indépendantes de l'horoscope.",
        "Un moment de recul permet de réfléchir à ce que vous souhaitez vraiment financer. Notez les questions à poser avant tout engagement important.",
        "Observez votre rapport aux achats impulsifs, sans culpabilité. Les symboles du jour peuvent servir à réfléchir à vos priorités, jamais à prévoir un gain.",
        "Faites l'inventaire des projets auxquels vous accordez de la valeur. Si une proposition vous paraît séduisante, laissez les faits et les conditions réelles guider votre jugement.",
        "Interrogez la place de l'argent dans vos objectifs : sécurité, liberté, plaisir ou partage. Gardez les décisions concrètes séparées de cette lecture symbolique.",
    )),
    ("Bien-être et équilibre", ("Lune", "Soleil", "Mars"), (
        "Ménagez un espace de respiration dans votre emploi du temps. Une activité qui vous plaît peut vous aider à retrouver un moment de calme.",
        "Écoutez votre besoin de solitude ou de compagnie, sans vous juger. Préservez une pause agréable au milieu des obligations.",
        "Accordez-vous le droit de ralentir et de ne pas tout résoudre aujourd'hui. Un moment créatif ou une promenade à votre rythme peut être une parenthèse bienvenue.",
        "Cherchez un équilibre entre les sollicitations extérieures et le temps choisi pour vous-même. Cette lecture n'évalue ni votre santé ni votre forme physique.",
        "Pensez aux gestes ordinaires qui vous procurent du réconfort : musique, lecture ou échange amical. Ne confondez pas humeur du moment et diagnostic.",
    )),
    ("Famille et vie sociale", ("Lune", "Mercure", "Vénus"), (
        "Prenez des nouvelles d'une personne à laquelle vous pensez. Écoutez son point de vue sans transformer l'échange en débat.",
        "Une attention discrète peut nourrir un lien déjà solide. Si des tensions existent, privilégiez des paroles précises et respectueuses.",
        "Laissez une place aux rencontres qui ne sont pas dictées par vos obligations. Vous pouvez aussi décliner une invitation sans vous justifier longuement.",
        "Les liens se cultivent dans les moments ordinaires. Proposez un échange ou une activité commune sans exiger une réponse immédiate.",
        "Identifiez les personnes auprès desquelles vous pouvez rester vous-même. Une différence d'opinion n'efface pas nécessairement les valeurs partagées.",
    )),
    ("Créativité et opportunités", ("Jupiter", "Uranus", "Mercure"), (
        "Explorez une idée différente de vos habitudes, à petite échelle. Une découverte se vérifie par l'expérience, pas par une promesse de chance.",
        "Donnez une seconde vie à une inspiration ancienne. Prenez plaisir à expérimenter sans vous imposer un résultat spectaculaire.",
        "Une question inhabituelle peut ouvrir un nouveau regard sur un sujet familier. Notez les pistes et choisissez celles qui tiennent compte de la réalité.",
        "Accueillez les imprévus avec souplesse, mais sans les prendre pour des signes certains du destin. Gardez un espace pour la curiosité.",
        "Imaginez une version plus simple d'un projet qui vous attire. Les idées se précisent souvent en les partageant et en les confrontant aux faits.",
    )),
    ("Conseil du jour", ("Soleil", "Saturne", "Neptune"), (
        "Avant de répondre à une sollicitation, demandez-vous quelle réponse serait fidèle à vos valeurs. Avancez par un geste choisi plutôt que par automatisme.",
        "Choisissez une petite chose à terminer et une autre que vous pouvez remettre à plus tard. Il n'est pas nécessaire de tout accomplir en même temps.",
        "Prenez un instant pour nommer ce qui vous anime et ce qui vous freine. Une question bien posée vaut parfois mieux qu'une réponse précipitée.",
        "Faites la différence entre ce que vous pouvez changer et ce qui ne dépend pas de vous. Consacrez votre attention à la première catégorie.",
        "À la fin de la journée, retenez une découverte, une gratitude et une intention. L'avenir se construit aussi avec des décisions modestes.",
    )),
)

def variant(day, sign_index, domain_index, natal=None):
    """Stable for a date and profile, with a different adjacent-day variant."""
    key = str(sign_index) + ":" + str(domain_index)
    if natal:
        key += ":" + "|".join(f"{k}:{v:.4f}" for k, v in sorted(natal["positions"].items()))
    # Alternate between two disjoint pools: no adjacent repeat, but dates do
    # not follow the same five-day sequence indefinitely.
    value = int.from_bytes(hashlib.sha256((key + ":" + day.isoformat()).encode()).digest()[:4], "big")
    return (0, 2, 4)[value % 3] if day.toordinal() % 2 == 0 else (1, 3)[value % 2]


def reading(sign_index, when, natal=None):
    if not 0 <= sign_index < len(o.SIGNS):
        raise ValueError("Signe inconnu.")
    if when.tzinfo is None:
        raise ValueError("Date et heure avec fuseau nécessaires.")
    day = when.date()
    t = o.astro_time(when)
    sky = o.positions(t)
    precise = natal is not None and not natal["approx"]
    ref = natal["positions"] if precise else {o.SIGNS[sign_index]:sign_index * 30 + 15}
    angular = o.aspects(sky, ref)
    strength, caution, colour, intention = PORTRAITS[sign_index]
    title = "Horoscope personnalisé" if precise else "Horoscope général"
    moon_phase, _ = o.lunar_phase(t)
    parts = [
        f"{title} — {o.SIGNS[sign_index]}\n{day:%d/%m/%Y} · {o.ELEMENTS[sign_index]} · {o.MODALITIES[sign_index]}",
        f"Ambiance générale\nLa tradition de votre signe met l'accent sur {strength}. Votre point de vigilance symbolique : {caution}. "
        f"Pour cette journée, une invitation : {intention}. La Lune se trouve en {o.SIGNS[o.sign(sky['Lune'])]} ({moon_phase.lower()}).",
    ]
    if precise:
        parts.append(f"Votre tonalité personnelle\nSoleil en {o.SIGNS[sign_index]}, Lune natale en {o.SIGNS[o.sign(natal['positions']['Lune'])]}."
                     + (f" Ascendant {o.SIGNS[o.sign(natal['asc'])]}." if natal.get("asc") is not None else "")
                     + " Les repères ci-dessous comparent les astres du jour à vos positions natales.")
    elif natal is not None:
        parts.append("Heure de naissance inconnue : lecture par signe solaire indicatif, sans ascendant ni transit natal précis.")
    else:
        parts.append("Lecture commune au signe : les aspects sont comparés à son milieu symbolique, pas à une carte natale personnelle.")
    for i, (heading, planets, texts) in enumerate(DOMAINS):
        paragraph = texts[variant(day, sign_index, i, natal if precise else None)]
        aspect = next((row for row in angular if row[1] in planets), None)
        if aspect:
            err, a, kind, b = aspect
            tone = {"Conjonction":"concentration", "Sextile":"coopération", "Carré":"ajustement",
                    "Trigone":"fluidité", "Opposition":"équilibre"}[kind]
            paragraph += f" Repère symbolique : {a} {kind.lower()} {b}{' natal' if precise else ''} (orbe {err:.1f}°), thème associé : {tone}."
        parts.append(heading + "\n" + paragraph)
    numbers = sorted({1 + (day.toordinal() * k + sign_index * (k+2)) % 49 for k in (3, 5, 11)})
    compatible = [o.SIGNS[(sign_index + k) % 12] for k in (4, 8)]
    parts.append("Symboles du jour\n"
                 f"Couleur : {colour}. Nombres symboliques : {', '.join(map(str, numbers))}. "
                 f"Affinités traditionnelles de même élément : {' et '.join(compatible)}. "
                 "Ces associations ne mesurent ni la compatibilité réelle ni les probabilités de gain.")
    parts.append("Repères astronomiques\n" + " · ".join(f"{name} : {o.label(pos)}" for name,pos in sky.items()))
    if angular:
        parts.append(("Transits vers votre thème natal" if precise else "Aspects indicatifs vers le milieu du signe") + "\n"
                     + "\n".join(f"{a} {kind.lower()} {b}{' natal' if precise else ''} — orbe {err:.2f}°" for err,a,kind,b in angular[:8]))
    else:
        parts.append("Aucun aspect majeur retenu pour cette référence et cet instant.")
    parts.append("Horoscope non prédictif : lecture symbolique et non prédictive au sens scientifique. Les positions astronomiques sont calculées ; les interprétations ne constituent pas des certitudes, des conseils médicaux ou financiers.")
    return "\n\n".join(parts)

def period_reading(sign_index, start, days, natal=None):
    """Sample an actual future interval, without implying exhaustive transit coverage."""
    from datetime import timedelta
    if days not in (7, 30, 90, 365):
        raise ValueError("Horizon inconnu.")
    if not 0 <= sign_index < len(o.SIGNS):
        raise ValueError("Signe inconnu.")
    end = start + timedelta(days=days)
    # Weekly = daily; month/quarter/year = a representative set of dates.
    step = {7: 1, 30: 7, 90: 15, 365: 30}[days]
    offsets = sorted(set(range(0, days+1, step)) | {days})
    precise = natal is not None and not natal["approx"]
    ref = natal["positions"] if precise else {o.SIGNS[sign_index]:sign_index * 30 + 15}
    samples = []
    for offset in offsets:
        when = start + timedelta(days=offset)
        sky = o.positions(o.astro_time(when))
        samples.append((when, o.aspects(sky, ref), sky))
    name = {7:"Semaine",30:"Mois",90:"Trimestre",365:"Année"}[days]
    result = [
        f"{name} à venir — {o.SIGNS[sign_index]}\nDu {start:%d/%m/%Y} au {end:%d/%m/%Y}",
        f"Panorama symbolique fondé sur {len(samples)} dates de référence ({'thème natal' if precise else 'milieu du signe'}). "
        "Ces repères échantillonnés ne constituent pas un calendrier exhaustif des transits.",
    ]
    for i, (heading, planets, texts) in enumerate(DOMAINS):
        candidates = [(row[0], when, row) for when, rows, _ in samples for row in rows if row[1] in planets]
        if candidates:
            _, when, row = min(candidates, key=lambda x:x[0])
            err, a, kind, b = row
            detail = f"Repère étudié le {when:%d/%m/%Y} : {a} {kind.lower()} {b}{' natal' if precise else ''} (orbe {err:.1f}°). "
        else:
            when = samples[i % len(samples)][0]
            detail = "Aucun aspect majeur retenu pour ce domaine dans les dates étudiées. "
        result.append(heading+"\n"+detail+texts[variant(when.date(),sign_index,i,natal if precise else None)])
    result.append("Dates étudiées\n"+", ".join(when.strftime("%d/%m/%Y") for when, _, _ in samples))
    result.append("Lecture détaillée de la date finale\n"+reading(sign_index,end,natal))
    return "\n\n".join(result)
