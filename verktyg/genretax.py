"""Genretaxonomi och genreval (ren logik, inga nätanrop – lätt att testa).

Taxonomin är en tabell: engelskt kanoniskt namn | svenskt visningsnamn | föräldrar (mer övergripande genrer).
Källorna ger engelska taggar; de normaliseras via ALIAS till kanoniska namn, poängsätts (popularitet, källans
tillförlitlighet, överensstämmelse mellan källor) och de bästa, högst tre, visas. Allmänna taggar
(t.ex. "metalcore") undertrycks när en av dess undergenrer ("progressive metalcore") också är vald.
Beroenden: ingen (ligger längst ner bland genremodulerna)."""
import re

# kanoniskt | visningsnamn | föräldrar (kommaseparerade)
_TAX = """
heavy metal|Heavy metal|
traditional heavy metal|Traditional heavy metal|heavy metal
nwobhm|NWOBHM|traditional heavy metal
speed metal|Speed metal|heavy metal
epic heavy metal|Epic heavy metal|heavy metal
power metal|Power metal|heavy metal
symphonic power metal|Symfonisk power metal|power metal
hard rock|Hårdrock|
glam metal|Glam metal|heavy metal,hard rock
thrash metal|Thrash metal|heavy metal
crossover thrash|Crossover thrash|thrash metal,hardcore punk
groove metal|Groove metal|thrash metal
death metal|Death metal|
technical death metal|Teknisk death metal|death metal
melodic death metal|Melodisk death metal|death metal
brutal death metal|Brutal death metal|death metal
progressive death metal|Progressiv death metal|death metal,progressive metal
symphonic death metal|Symfonisk death metal|death metal,symphonic metal
old school death metal|Old school death metal|death metal
black metal|Black metal|
atmospheric black metal|Atmosfärisk black metal|black metal
melodic black metal|Melodisk black metal|black metal
raw black metal|Rå black metal|black metal
symphonic black metal|Symfonisk black metal|black metal,symphonic metal
post-black metal|Post-black metal|black metal
blackgaze|Blackgaze|black metal,post-black metal,shoegaze
blackened death metal|Blackened death metal|death metal,black metal
metalcore|Metalcore|
melodic metalcore|Melodisk metalcore|metalcore
progressive metalcore|Progressiv metalcore|metalcore,progressive metal
electronicore|Electronicore|metalcore
mathcore|Mathcore|metalcore
deathcore|Deathcore|metalcore
melodic deathcore|Melodisk deathcore|deathcore
symphonic deathcore|Symfonisk deathcore|deathcore,symphonic metal
blackened deathcore|Blackened deathcore|deathcore
technical deathcore|Teknisk deathcore|deathcore
doom metal|Doom metal|
funeral doom|Funeral doom|doom metal
death-doom|Death-doom|doom metal,death metal
epic doom metal|Epic doom|doom metal
drone metal|Drone metal|doom metal
sludge metal|Sludge metal|doom metal
stoner metal|Stonermetal|doom metal
stoner rock|Stonerrock|
desert rock|Desert rock|stoner rock
progressive metal|Progressiv metal|
djent|Djent|progressive metal
technical metal|Teknisk metal|progressive metal
progressive rock|Progressiv rock|
symphonic metal|Symfonisk metal|
gothic metal|Gotisk metal|
folk metal|Folkmetal|
viking metal|Viking metal|folk metal
pagan metal|Pagan metal|folk metal
pirate metal|Pirate metal|folk metal,power metal
industrial metal|Industrial metal|
nu metal|Nu metal|
alternative metal|Alternativ metal|
post-metal|Postmetal|
grindcore|Grindcore|
goregrind|Goregrind|grindcore
hardcore punk|Hardcore punk|
melodic hardcore|Melodisk hardcore|hardcore punk
beatdown hardcore|Beatdown hardcore|hardcore punk
post-hardcore|Post-hardcore|
screamo|Screamo|post-hardcore
emo|Emo|
punk rock|Punkrock|
pop punk|Poppunk|punk rock
skate punk|Skatepunk|punk rock
folk punk|Folkpunk|punk rock
post-punk|Postpunk|
gothic rock|Gotisk rock|
alternative rock|Alternativ rock|
indie rock|Indierock|alternative rock
grunge|Grunge|
post-grunge|Post-grunge|grunge
shoegaze|Shoegaze|alternative rock
post-rock|Postrock|
garage rock|Garagerock|
psychedelic rock|Psykedelisk rock|
heavy psych|Heavy psych|psychedelic rock
blues rock|Bluesrock|
glam rock|Glamrock|
southern rock|Southern rock|
arena rock|Arenarock|
melodic rock|Melodisk rock|
noise rock|Noiserock|
industrial|Industrial|
new wave|New wave|
rock|Rock|
""".strip()

TAXONOMI = {}  # kanoniskt namn -> (svenskt namn, frozenset föräldrar)
for _r in _TAX.splitlines():
    _k, _sv, _f = _r.split("|")
    TAXONOMI[_k] = (_sv, frozenset(x for x in _f.split(",") if x))

# Alternativa stavningar och vedertagna förkortningar -> kanoniskt namn
ALIAS = {
    "melodeath": "melodic death metal", "melodic death": "melodic death metal", "techdeath": "technical death metal",
    "tech death": "technical death metal", "technical death": "technical death metal", "brutal death": "brutal death metal",
    "old school death": "old school death metal", "oldschool death metal": "old school death metal",
    "prog metal": "progressive metal", "progressive": "progressive rock", "prog rock": "progressive rock",
    "prog": "progressive rock", "progressive extreme metal": "progressive metal",
    "stoner": "stoner rock", "doom": "doom metal", "thrash": "thrash metal", "folk": "folk metal",
    "nwobhm": "nwobhm", "new wave of british heavy metal": "nwobhm", "classic metal": "traditional heavy metal",
    "traditional metal": "traditional heavy metal", "classic heavy metal": "traditional heavy metal",
    "epic metal": "epic heavy metal", "epic heavy metal": "epic heavy metal", "epic doom": "epic doom metal",
    "heavy psychedelic rock": "heavy psych", "psychedelic metal": "heavy psych", "post hardcore": "post-hardcore",
    "pop-punk": "pop punk", "gothic": "gothic rock", "goth": "gothic rock", "goth rock": "gothic rock",
    "hardcore": "hardcore punk", "beatdown": "beatdown hardcore", "beatdown hardcore": "beatdown hardcore",
    "post-black": "post-black metal", "post black metal": "post-black metal", "post-black metal": "post-black metal",
    "blackgaze": "blackgaze", "blackened hardcore": "blackened death metal", "blackened metal": "black metal",
    "funeral doom metal": "funeral doom", "death doom": "death-doom", "death/doom": "death-doom",
    "death doom metal": "death-doom", "doom death": "death-doom", "drone doom": "drone metal",
    "drone doom metal": "drone metal", "sludge": "sludge metal", "post metal": "post-metal",
    "progressive metalcore": "progressive metalcore", "prog metalcore": "progressive metalcore",
    "electronic metalcore": "electronicore", "melodic metalcore": "melodic metalcore",
    "melodic hardcore": "melodic hardcore", "hardcore": "hardcore punk", "punk": "punk rock",
    "viking": "viking metal", "pagan": "pagan metal", "heavy": "heavy metal", "metal": "heavy metal",
    "technical metal": "technical metal", "tech metal": "technical metal", "technical thrash metal": "thrash metal",
    "industrial rock": "industrial", "industrial metal": "industrial metal", "alt metal": "alternative metal",
    "alt rock": "alternative rock", "alternative": "alternative rock", "nu-metal": "nu metal", "numetal": "nu metal",
    "djent metal": "djent", "math core": "mathcore", "grind": "grindcore", "emo punk": "emo", "emocore": "emo",
    "skate punk": "skate punk", "hard-rock": "hard rock", "stoner doom": "stoner metal",
    "symphonic": "symphonic metal", "orchestral black metal": "symphonic black metal",
}

# Svenska namn som redan finns sparade i kalender.json (GN) -> kanoniskt namn (för omprövning och tester)
_SV_TILL_KANON = {}
for _k, (_sv, _f) in TAXONOMI.items():
    _SV_TILL_KANON[_sv.lower()] = _k
_SV_TILL_KANON.update({"pop-punk": "pop punk", "progressiv extrem metal": "progressive metal", "metal": "heavy metal"})

# Källornas tillförlitlighet (vikt). Deezer är bara sista reserv och räknas aldrig med de andra.
KALLVIKT = {"musicbrainz": 1.0, "metalarchives": 0.9, "wikidata": 0.7, "wikipedia": 0.6}
MAX_GENRER = 3
ALLMANNA = {"rock", "heavy metal"}
MIN_REL = 0.35  # en genre måste ha minst så stor andel av toppgenrens poäng
MIN_ABS = 0.25  # och minst så mycket i absolut poäng (en källas normerade tagg räknas som 0–1 gånger vikten)


def kanon(tagg):
    """Normaliserad tagg -> kanoniskt namn, eller None om taggen inte är en känd rock-/metalgenre
    (länder, årtionden, 'seen live' och liknande ignoreras)."""
    n = re.sub(r"\s+music$", "", (tagg or "").strip().lower())
    n = re.sub(r"\s+", " ", n.replace("_", " "))
    n = ALIAS.get(n, n)
    if n in TAXONOMI:
        return n
    return _SV_TILL_KANON.get(n)


def svenskt(kanonnamn):
    return TAXONOMI[kanonnamn][0]


def slå_ihop_mb(genres, tags):
    """MusicBrainz ger både 'genres' och 'tags' och samma genre finns ofta i båda. Räkna varje namn en gång
    (högsta röstantalet), annars dubbelräknas den."""
    ut = {}
    for t in list(genres or []) + list(tags or []):
        n = (t.get("name") or "").strip().lower()
        if n:
            ut[n] = max(ut.get(n, 0), int(t.get("count") or 0))
    return sorted(ut.items(), key=lambda x: -x[1])


def poang(kallor):
    """kallor: {källnamn: [(tagg, antal)]}. Returnerar {kanoniskt namn: poäng}.
    Varje källas antal normeras mot källans högsta kända tagg (alla taggar, så att 'seen live' inte höjer),
    multipliceras med källans vikt, och en genre som flera källor är överens om får bonus (+25 % per extra källa)."""
    per = {}  # kanon -> {källa: normerat värde}
    for kalla, lista in kallor.items():
        if kalla == "deezer" or not lista:
            continue
        topp = max([int(c or 0) for _, c in lista] + [1])
        for namn, c in lista:
            k = kanon(namn)
            if not k:
                continue
            # taggar utan antal (Wikidata, Wikipedia) räknas som 0,6: de är kuraterade men grova
            v = (int(c) / topp) if c else 0.6
            per.setdefault(k, {})
            per[k][kalla] = max(per[k].get(kalla, 0), v)
    ut = {}
    for k, kv in per.items():
        s = sum(KALLVIKT.get(kalla, 0.5) * v for kalla, v in kv.items())
        ut[k] = s * (1 + 0.25 * (len(kv) - 1))
    return ut


def valj_genrer(kallor, max_antal=MAX_GENRER):
    """Upp till tre svenska genrenamn ur {källa: [(tagg, antal)]}; tom lista om källorna inte räcker.
    Tvingar aldrig fram fler än vad källorna stödjer."""
    p = poang(kallor)
    if not p:
        return []
    topp = max(p.values())
    kand = [k for k, v in p.items() if v >= MIN_ABS and v >= MIN_REL * topp]
    # en vald undergenre ersätter sina föräldrar (direkta och längre upp)
    def forfader(k, sedda=None):
        sedda = sedda or set()
        for f in TAXONOMI[k][1]:
            if f not in sedda:
                sedda.add(f)
                forfader(f, sedda)
        return sedda
    undertryckta = set()
    for k in kand:
        undertryckta |= forfader(k)
    kand = [k for k in kand if k not in undertryckta]
    if len(kand) > 1:  # "Rock" och "Heavy metal" är bara fyllnad när något mer specifikt finns
        kand = [k for k in kand if k not in ALLMANNA]
    kand.sort(key=lambda k: (-round(p[k], 2), -len(forfader(k)), k))
    return [svenskt(k) for k in kand[:max_antal]]


def genre_text(kallor, max_antal=MAX_GENRER):
    """'Black metal / Blackgaze' eller None."""
    g = valj_genrer(kallor, max_antal)
    return " / ".join(g) if g else None


def osaker(kallor):
    """True om genreunderlaget är tunt: bara en källa, eller toppgenren har lågt stöd."""
    p = poang(kallor)
    return not p or max(p.values()) < 0.8


def ma_taggar(genre):
    """Metal Archives genretext -> lista taggar. "Symphonic Black/Death Metal" -> ["symphonic black metal",
    "death metal"]; "Black Metal (early), Folk Metal (later)" -> ["black metal", "folk metal"]. Delar utan eget
    "metal" får det av nästa del när den slutar på metal ("Black/Death Metal")."""
    t = re.sub(r"\([^)]*\)", "", genre or "")
    delar = [d.strip().lower() for d in re.split(r"[/,;]| with ", t) if d.strip()]
    ut = []
    for i, d in enumerate(delar):
        if not re.search(r"metal|rock|punk|core|doom|grind|goth|industrial|grunge|hardcore", d):
            nasta = next((x for x in delar[i + 1:] if x.endswith("metal")), None)
            if nasta:
                d += " metal"
        ord_ = d.split()
        while len(ord_) > 1 and not kanon(" ".join(ord_)):  # "atmospheric sludge metal" -> "sludge metal"
            ord_ = ord_[1:]
        ut.append(" ".join(ord_) if kanon(" ".join(ord_)) else d)
    return ut
