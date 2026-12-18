"""Wikidata/Wikipedia-fakta och genre."""
import json
import re
import subprocess
import sys
import time
import urllib.error, urllib.parse, urllib.request
from grund import IDAG, norm, REGLER, UA_BOT, hamta_json, las
from bandinfo import gammal, musicbrainz
from genretax import genre_text, ma_taggar, osaker, slå_ihop_mb


WP_PROVA_IGEN_DAGAR = 60  # poster utan träff provas om efter så här många dagar
WP_MAX_PER_KORNING = 150  # nya poster per körning; resten tas nästa gång (allt sparas, så det går fort sedan)
WD_SPARQL = "https://query.wikidata.org/sparql"


def wd_sparql(q):
    req = urllib.request.Request(WD_SPARQL, data=urllib.parse.urlencode({"query": q, "format": "json"}).encode(),
                                 headers={"User-Agent": UA_BOT, "Accept": "application/sparql-results+json"})
    for n in range(3):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)["results"]["bindings"]
        except Exception as e:  # noqa: BLE001
            if n == 2:
                raise
            time.sleep(10 * (n + 1))


def wd_post(b):
    """En rad ur SPARQL-svaret som en liten post: d (beskrivning), y (år), o (plats), w (Wikipedia-länk)."""
    v = lambda k: (b.get(k) or {}).get("value")  # noqa: E731
    y = re.match(r"-?(\d{4})", v("inc") or "")
    d = v("dsv") or v("den")
    ut = {"d": d[:1].upper() + d[1:] if d else None, "y": int(y.group(1)) if y else None,
          "o": v("plats"), "w": v("svw") or v("enw"), "q": v("item").rsplit("/", 1)[-1],
          "sv": bool(v("dsv"))}
    return {k: x for k, x in ut.items() if x}


WD_FALT = (" OPTIONAL { ?item wdt:P571 ?inc } OPTIONAL { ?item wdt:P740 ?pl . ?pl rdfs:label ?plats FILTER(LANG(?plats)='en') }"
           " OPTIONAL { ?item wdt:P276 ?pl2 . ?pl2 rdfs:label ?plats FILTER(LANG(?plats)='en') }"
           " OPTIONAL { ?item schema:description ?dsv FILTER(LANG(?dsv)='sv') }"
           " OPTIONAL { ?item schema:description ?den FILTER(LANG(?den)='en') }"
           " OPTIONAL { ?svw schema:about ?item ; schema:isPartOf <https://sv.wikipedia.org/> }"
           " OPTIONAL { ?enw schema:about ?item ; schema:isPartOf <https://en.wikipedia.org/> }")


def wd_band(nycklar):
    """{nyckel: post} för band via Spotify-ID (P1902) eller MusicBrainz-ID (P434). nycklar: [(namn, egenskap, id)]."""
    ut = {}
    for prop in ("P1902", "P434"):
        ids = {i: n for n, p, i in nycklar if p == prop}
        for a in range(0, len(ids), 80):
            delar = list(ids)[a:a + 80]
            q = ("SELECT ?key ?item ?inc ?plats ?dsv ?den ?svw ?enw WHERE { VALUES ?key { "
                 + " ".join(f'"{i}"' for i in delar) + f" }} ?item wdt:{prop} ?key ." + WD_FALT + " }")
            for b in wd_sparql(q):
                n = ids.get(b["key"]["value"])
                if n and n not in ut:
                    ut[n] = wd_post(b)
            time.sleep(2)
    return ut


def wd_festivaler(namn):
    """{festivalnamn: post} i ett enda SPARQL-anrop: festivaler (och undertyper) vars engelska etikett eller
    alias är samma som namnet."""
    egna = las(REGLER).get("wikidata_etikett", {})  # festival i kalendern -> etikett i Wikidata
    kort = {n: egna.get(n) or re.sub(r"\s*/.*$|\s+(19|20)\d\d$", "", n).strip() for n in namn}
    etiketter = sorted({k for k in kort.values() if k} | {re.sub(r"\s+(Metal )?(Open Air|Festival)$", "", k) for k in kort.values()})
    q = ("SELECT ?lab ?item ?inc ?plats ?dsv ?den ?svw ?enw WHERE { VALUES ?lab { "
         + " ".join('"' + k.replace('"', "") + '"@en' for k in etiketter) + " } "
         "{ ?item rdfs:label ?lab } UNION { ?item skos:altLabel ?lab } "
         "?item wdt:P31/wdt:P279* wd:Q868557 ." + WD_FALT + " }")
    per = {}
    for b in wd_sparql(q):
        per.setdefault(b["lab"]["value"].lower(), {}).setdefault(b["item"]["value"], b)
    ut = {}
    rockig_ = re.compile(r"metal|rock|hårdrock|hard rock", re.I)

    def valj(kandidater):
        """Entydig träff. Flera med samma namn ('Hellfest' finns också som amerikansk festival): ta den
        som beskrivs som rock/metal om bara en gör det, annars ingen alls (hellre ingen fakta än fel fakta)."""
        fel_plats = re.compile(r"Ohio|Seoul|Korea|Japan|American|United States|Australia|Canada|Christian|cancelled", re.I)
        k = [x for x in kandidater.values()
             if not fel_plats.search(((x.get("den") or {}).get("value") or "") + " " + ((x.get("dsv") or {}).get("value") or ""))]
        if len(k) > 1:
            k = [x for x in k if rockig_.search(((x.get("dsv") or {}).get("value") or "") + " " + ((x.get("den") or {}).get("value") or ""))]
        return k[0] if len(k) == 1 else None
    for n, k in kort.items():
        b = valj(per.get(k.lower(), {})) or valj(per.get(re.sub(r"\s+(Metal )?(Open Air|Festival)$", "", k).lower(), {}))
        ut[n] = wd_post(b) if b else {}
    return ut


def wikipedia_fakta(kal, db, band):
    """Kort fakta (WP) per band och festival ur Wikidata: beskrivning, bildat år, plats och Wikipedia-länk.
    Hämtas en enda gång per post och sparas i kalender.json. Poster utan träff provas om efter 60 dagar.
    Fel stoppar inget: kalendern behåller det som redan finns."""
    wp = kal.setdefault("WP", {})
    idag = IDAG.isoformat()

    def behov(n):
        p = wp.get(n)
        return p is None or (not p.get("d") and not p.get("w") and gammal(p.get("t"), WP_PROVA_IGEN_DAGAR))
    try:
        att = [b for b in band if behov(b)][:WP_MAX_PER_KORNING]
        nyck = []
        for b in att:
            sid, mb = kal["SID"].get(b) or db.get(b, {}).get("spotify"), db.get(b, {}).get("mbid")
            if sid:
                nyck.append((b, "P1902", sid))
            if mb:
                nyck.append((b, "P434", mb))
        svar = wd_band(nyck) if nyck else {}
        for b in att:
            if not any(n == b for n, _, _ in nyck):
                continue  # inget ID att slå upp med ännu
            wp[b] = dict(svar.get(b, {}), t=idag)
        fester = [f["n"] for f in kal["F"] if behov(f["n"])][:WP_MAX_PER_KORNING]
        if fester:
            for n, post in wd_festivaler(fester).items():
                wp[n] = dict(post, t=idag)
        fakta = sum(1 for n in list(band) + [f["n"] for f in kal["F"]] if wp.get(n, {}).get("d") or wp.get(n, {}).get("w"))
        print(f"Wikidata-fakta: {len(att)} band och {len(fester)} festivaler hämtades nu, {fakta} poster har fakta.")
    except Exception as e:  # noqa: BLE001
        print(f"Wikidata-fakta hoppades över: {e}", file=sys.stderr)


# ---------- genre och reservkällor för band som saknar fakta ----------

GENRE_SV = [  # engelska ord -> svenska, längst först
    ("melodic death metal", "Melodisk death metal"), ("progressive metal", "Progressiv metal"),
    ("symphonic metal", "Symfonisk metal"), ("gothic metal", "Gotisk metal"), ("gothic rock", "Gotisk rock"),
    ("progressive rock", "Progressiv rock"), ("symphonic black metal", "Symfonisk black metal"),
    ("atmospheric", "atmosfärisk"), ("post-hardcore", "Posthardcore"), ("garage punk", "Garagepunk"),
    ("post-punk", "Postpunk"), ("post punk", "Postpunk"), ("new wave", "New wave"), ("pop punk", "Poppunk"),
    ("hard rock", "Hårdrock"), ("heavy metal", "Heavy metal"), ("folk metal", "Folkmetal"),
    ("pagan metal", "Pagan metal"), ("viking metal", "Viking metal"), ("power metal", "Power metal"),
    ("thrash metal", "Thrash metal"), ("death metal", "Death metal"), ("black metal", "Black metal"),
    ("doom metal", "Doom metal"), ("stoner rock", "Stonerrock"), ("stoner metal", "Stonermetal"),
    ("sludge metal", "Sludge metal"), ("industrial metal", "Industrial metal"), ("nu metal", "Nu metal"),
    ("groove metal", "Groove metal"), ("alternative metal", "Alternativ metal"), ("alternative rock", "Alternativ rock"),
    ("punk rock", "Punkrock"), ("hardcore punk", "Hardcore punk"), ("psychedelic rock", "Psykedelisk rock"),
    ("blues rock", "Bluesrock"), ("glam metal", "Glam metal"), ("heavy rock", "Heavy rock"),
    ("indie rock", "Indierock"), ("garage rock", "Garagerock"), ("post-metal", "Postmetal"),
    ("post-rock", "Postrock"), ("metalcore", "Metalcore"), ("deathcore", "Deathcore"), ("grindcore", "Grindcore"),
    ("goregrind", "Goregrind"), ("hardcore", "Hardcore"), ("industrial", "Industrial"), ("punk", "Punk"),
    ("technical death metal", "Teknisk death metal"), ("brutal death metal", "Brutal death metal"),
    ("speed metal", "Speed metal"), ("melodic metalcore", "Melodisk metalcore"), ("melodic hardcore", "Melodisk hardcore"),
    ("skate punk", "Skatepunk"), ("folk punk", "Folkpunk"), ("glam rock", "Glamrock"), ("southern rock", "Southern rock"),
    ("melodic rock", "Melodisk rock"), ("noise rock", "Noiserock"), ("crossover thrash", "Crossover thrash"),
    ("rock", "Rock"), ("metal", "Metal"), ("pop", "Pop"), ("folk", "Folk"), ("blues", "Blues"),
]
GENRE_OK = re.compile(r"metal|rock|punk|core|grind|doom|stoner|grunge|goth|wave|industrial|hardcore|blues|folk|pop", re.I)
DEEZER_GENRE_SV = {"Rock": "Rock", "Metal": "Metal", "Alternative": "Alternativ rock", "Pop": "Pop", "Blues": "Blues",
                   "Folk": "Folk", "Electro": "Elektroniskt"}


def genre_sv(en):
    """Engelskt genrenamn -> kort svenskt namn (hela etiketten behålls om inget ord känns igen)."""
    t = re.sub(r"\s+music$", "", (en or "").strip().lower())
    for k, v in GENRE_SV:
        if t == k:
            return v
    for k, v in GENRE_SV:
        if k in t:
            return t.replace(k, v.lower()).capitalize()
    return t.capitalize()


def valj_genre(namn):
    """Genre ur en lista engelska namn utan antal (t.ex. Wikidata): viktad enligt genretaxonomin, högst tre
    genrer, en vald undergenre ersätter sin förälder. Ingen gissning på ordlängd."""
    return genre_text({"wikidata": [(n, 0) for n in namn]})


def wd_genrer(nycklar):
    """{namn: [engelska genrenamn]} ur Wikidata (P136) via Spotify-ID (P1902) eller MusicBrainz-ID (P434)."""
    ut = {}
    for prop in ("P1902", "P434"):
        ids = {i: n for n, p, i in nycklar if p == prop}
        lista = list(ids)
        for a in range(0, len(lista), 80):
            q = ("SELECT ?key ?gl WHERE { VALUES ?key { " + " ".join(f'"{i}"' for i in lista[a:a + 80])
                 + f" }} ?item wdt:{prop} ?key . ?item wdt:P136 ?g . ?g rdfs:label ?gl FILTER(LANG(?gl)='en') }}")
            for b in wd_sparql(q):
                n = ids.get(b["key"]["value"])
                if n:
                    ut.setdefault(n, []).append(b["gl"]["value"])
            time.sleep(2)
    return ut


def wd_via_namn(namn):
    """{namn: (post, [genrer])} för musikgrupper med exakt samma engelska etikett som bandet. Bara när träffen
    är entydig (en enda musikgrupp med det namnet), annars hellre ingen fakta än fel fakta."""
    ut = {}
    namn = list(namn)
    for a in range(0, len(namn), 40):
        delar = namn[a:a + 40]
        q = ("SELECT ?lab ?item ?inc ?plats ?dsv ?den ?svw ?enw ?gl WHERE { VALUES ?lab { "
             + " ".join('"' + n.replace('"', "").replace("\\", "") + '"@en' for n in delar) + " } "
             "?item rdfs:label ?lab . ?item wdt:P31/wdt:P279* wd:Q215380 ." + WD_FALT
             + " OPTIONAL { ?item wdt:P136 ?g . ?g rdfs:label ?gl FILTER(LANG(?gl)='en') } }")
        per = {}
        for b in wd_sparql(q):
            per.setdefault(b["lab"]["value"], {}).setdefault(b["item"]["value"], []).append(b)
        for lab, poster in per.items():
            if len(poster) != 1:
                continue
            rader = next(iter(poster.values()))
            ut[lab] = (wd_post(rader[0]), sorted({r["gl"]["value"] for r in rader if r.get("gl")}))
        time.sleep(2)
    return ut


def deezer_genre(did, genrer):
    """Genre från Deezer: genre-id på artistens senaste album, uppslaget i Deezers genrelista."""
    try:
        alb = hamta_json(f"https://api.deezer.com/artist/{did}/albums?limit=3", forsok=2).get("data") or []
        for a in alb:
            gid = a.get("genre_id")
            if gid and gid > 0:
                return genrer.get(gid)
    except Exception:  # noqa: BLE001
        pass
    return None


# ---------- genre: flera källor, viktade, cachade ----------

GENRE_TTL = {"ok": 90, "osaker": 14, "ingen": 30}  # dagar tills en artist omprövas; nätfel provas om vid nästa körning
GENRE_MAX_PER_KORNING = 60  # MusicBrainz-uppslag per körning (ett per sekund); resten tas nästa gång


MA_SOK = "https://www.metal-archives.com/search/ajax-advanced/searching/bands/?exactBandMatch=1&bandName="
MA_LAND = {"Sverige": "Sweden", "Norge": "Norway", "Danmark": "Denmark", "Finland": "Finland", "Island": "Iceland",
           "Tyskland": "Germany", "USA": "United States", "Storbritannien": "United Kingdom", "Australien": "Australia",
           "Kanada": "Canada", "Nederländerna": "Netherlands", "Österrike": "Austria", "Frankrike": "France",
           "Italien": "Italy", "Spanien": "Spain", "Polen": "Poland", "Schweiz": "Switzerland", "Belgien": "Belgium",
           "Brasilien": "Brazil", "Japan": "Japan", "Grekland": "Greece", "Irland": "Ireland",
           "Nya Zeeland": "New Zealand", "Ukraina": "Ukraine", "Ryssland": "Russia", "Tjeckien": "Czech Republic",
           "Estland": "Estonia", "Lettland": "Latvia", "Litauen": "Lithuania", "Mexiko": "Mexico", "Chile": "Chile"}
MA_MJUK = ("metal", "core", "punk", "doom", "grind")  # grov släktskapskontroll när landet är okänt
_MA_SENAST = [0.0]


def ma_traffar(rader, namn, land_en):
    """Rena urvalsregeln: träffar med exakt samma namn; med känt land måste landet stämma. Returnerar genretexten
    bara om det finns exakt en sådan träff (hellre ingen än fel band), och om den var landlös: ('ensam', text)."""
    lika = [r for r in rader if norm(r[0]) == norm(namn)]
    if land_en:
        lika = [r for r in lika if r[2].lower() == land_en.lower()]
        return (lika[0][1], "land") if len(lika) == 1 else (None, None)
    return (lika[0][1], "ensam") if len(lika) == 1 else (None, None)


def ma_genre(namn, land_sv):
    """Genretext från Metal Archives (söksvar i JSON) för en artist. (text|None, fel). Ett anrop, högst ett per 1,5 s.
    fel=True vid nätfel/blockering (då sparas inget om artisten)."""
    vanta = 1.5 - (time.time() - _MA_SENAST[0])
    if vanta > 0:
        time.sleep(vanta)
    _MA_SENAST[0] = time.time()
    try:  # Cloudflare släpper inte Pythons urllib (403) men släpper curl med vår ärliga User-Agent
        ut = subprocess.run(["curl", "-s", "-f", "-m", "30", "-A", UA_BOT, MA_SOK + urllib.parse.quote(namn)],
                            capture_output=True, timeout=45)
        d = json.loads(ut.stdout.decode("utf-8"))
    except Exception:  # noqa: BLE001
        return None, None, True
    rader = []
    for r in d.get("aaData", []):
        m = re.search(r">([^<]+)</a>", r[0])
        if m and len(r) >= 3:
            rader.append((m.group(1).strip(), r[1].strip(), r[2].strip()))
    text, hur = ma_traffar(rader, namn, MA_LAND.get(land_sv))
    return text, hur, False


def artist_id(kal, db, b):
    """Stabil identitet för en artist: MusicBrainz-ID, annars Spotify-ID. Två namn med samma ID är samma artist
    (t.ex. "Tarja" och "Tarja Turunen") och ska ha samma genre."""
    info = db.get(b, {})
    mb = info.get("mbid")
    if mb:
        return "mb:" + mb
    sid = (kal.get("SID") or {}).get(b) or info.get("spotify")
    return "sp:" + sid if sid else None


def genre_behov(db, b, har_genre, idag):
    """True om artistens genre ska hämtas/omprövas: saknas, aldrig verifierad, eller cachen har gått ut.
    Verifierade genrer ligger längre i cachen än osäkra eller okända."""
    d = db.get(b, {}).get("genre_data")
    if not har_genre or not d or d.get("status") == "natfel" or not d.get("ts"):
        return True
    return gammal(d["ts"], GENRE_TTL.get(d.get("status"), 30))


def genre_statistik(kal, db, band):
    """Nyckeltal för konsertartisterna (före/efter-jämförelse)."""
    gn = kal.get("GN", {})
    med = [b for b in band if gn.get(b)]
    return {"artister": len(band), "med_genre": len(med),
            "flera_genrer": sum(1 for b in med if " / " in gn[b]),
            "osakra_eller_okanda": sum(1 for b in band if not gn.get(b) or osaker_cache(db.get(b, {})) ),
            "kalla": {k: sum(1 for b in med if (db.get(b, {}).get("genre_kalla") or "").startswith(k))
                      for k in ("musicbrainz", "metalarchives", "wikidata", "deezer")}}


def osaker_cache(info):
    return (info.get("genre_data") or {}).get("status") in ("osaker", "ingen", "natfel", None)


def synka_genre(kal, db, band):
    """kalender.json (GN) är den enda sanningen: band.json får samma genre, och namn som delar artist-ID får
    samma genre (den som verifierades senast vinner, annars den mest detaljerade)."""
    gn = kal.setdefault("GN", {})
    grupper = {}
    for b in set(band) | set(gn):
        i = artist_id(kal, db, b)
        if i:
            grupper.setdefault(i, []).append(b)
    for medl in grupper.values():
        med = [b for b in medl if gn.get(b)]
        if not med:
            continue
        bast = max(med, key=lambda b: ((db.get(b, {}).get("genre_data") or {}).get("ts") or "", len(gn[b])))
        for b in medl:
            gn[b] = gn[bast]
            if bast != b:
                db.setdefault(b, {}).setdefault("genre_data", db.get(bast, {}).get("genre_data"))
    for b, g in gn.items():
        db.setdefault(b, {})["genre"] = g


def genre_och_reserv(kal, db, band):
    """Fyller och rättar GN (genre) för konsertbanden, och fakta (WP) för band som saknar det.
    Källor: 1. MusicBrainz (genrer + taggar med röstantal, räknade en gång), 2. Wikidata via Spotify-/MusicBrainz-ID
    (annars exakt namn, bara entydiga träffar), 3. Deezer bara om inget annat finns. Källorna viktas i genretax.py
    (upp till tre genrer). Råtaggar, källa och verifieringsdatum sparas i band.json (genre_data) så att en artist inte
    slås upp igen i onödan: verifierade genrer omprövas efter 90 dagar, osäkra efter 14, okända efter 30; nätfel
    räknas inte som 'ingen genre'. Omprövningen sker successivt (högst GENRE_MAX_PER_KORNING per körning)."""
    t0 = time.time()
    idag = IDAG.isoformat()
    gn, wp = kal.setdefault("GN", {}), kal.setdefault("WP", {})
    anrop = {"musicbrainz": 0, "wikidata": 0, "deezer": 0, "metal-archives": 0}
    fore = genre_statistik(kal, db, band)
    korrigerade = nya = 0
    try:
        grupper = {}
        for b in band:
            grupper.setdefault(artist_id(kal, db, b) or "n:" + b, []).append(b)
        att = {}
        for i, medl in grupper.items():
            har = all(gn.get(m) for m in medl)
            if any(genre_behov(db, m, bool(gn.get(m)), idag) for m in medl) or not har:
                att[i] = medl
        # saknade först, sedan aldrig verifierade, sedan äldst verifierade
        def prio(i):
            medl = att[i]
            d = max((db.get(m, {}).get("genre_data") or {} for m in medl), key=lambda x: x.get("ts") or "")
            return (0 if not any(gn.get(m) for m in medl) else 1 if not d else 2, d.get("ts") or "")
        ordning = sorted(att, key=prio)
        mb_lista = [i for i in ordning if i.startswith("mb:")][:GENRE_MAX_PER_KORNING]
        _v = set(mb_lista) | {i for i in ordning if not i.startswith("mb:")}
        valda = [i for i in ordning if i in _v]
        kallor = {i: {} for i in valda}
        fel = {i: False for i in valda}
        # Wikidata i omgångar (ett anrop per 80 ID)
        nyck = []
        for i in valda:
            for m in att[i][:1]:
                sid = (kal.get("SID") or {}).get(m) or db.get(m, {}).get("spotify")
                mbid = db.get(m, {}).get("mbid")
                if sid:
                    nyck.append((i, "P1902", sid))
                if mbid:
                    nyck.append((i, "P434", mbid))
        try:
            anrop["wikidata"] += max(1, (len(nyck) + 79) // 80) if nyck else 0
            for i, g in (wd_genrer(nyck) if nyck else {}).items():
                kallor[i]["wikidata"] = [(n, 0) for n in g]
        except Exception as e:  # noqa: BLE001
            print(f"Genre: Wikidata otillgängligt ({e}); MusicBrainz används.", file=sys.stderr)
        # MusicBrainz (huvudkälla)
        for n, i in enumerate(mb_lista):
            m = att[i][0]
            try:
                anrop["musicbrainz"] += 1
                a = musicbrainz(f"https://musicbrainz.org/ws/2/artist/{db[m]['mbid']}?inc=tags+genres&fmt=json")
                kallor[i]["musicbrainz"] = slå_ihop_mb(a.get("genres"), a.get("tags"))
            except Exception:  # noqa: BLE001
                for j in mb_lista[n:]:
                    fel[j] = True  # MusicBrainz upptaget: nätfel, inte 'ingen genre'
                break
        # fakta (WP) och Wikidata via exakt namn för artister utan ID eller utan träff
        utan_fakta = [b for b in band if not (wp.get(b, {}).get("d") or wp.get(b, {}).get("w")) and not wp.get(b, {}).get("n")]
        utan_ingen = [att[i][0] for i in valda if not kallor[i] and not i.startswith("mb:")]
        namn = sorted(set(utan_fakta) | set(utan_ingen))
        via = wd_via_namn(namn) if namn else {}
        anrop["wikidata"] += (len(namn) + 39) // 40
        for b in utan_fakta:
            if b in via and via[b][0]:
                wp[b] = dict(via[b][0], t=idag, n=idag)
            else:
                wp[b] = dict(wp.get(b, {}), t=idag, n=idag)
        for i in valda:
            m = att[i][0]
            if not kallor[i] and not i.startswith("mb:") and m in via and via[m][1]:
                kallor[i]["wikidata"] = [(n, 0) for n in via[m][1]]
        # Metal Archives: bara för artister som ser ut som metal/core (eller saknar genre), efter övriga källor
        ma_fel = {}
        for i in valda:
            if fel[i] or anrop["metal-archives"] >= GENRE_MAX_PER_KORNING:
                continue
            k0 = {s: v for s, v in kallor[i].items() if v}
            ord_ = " ".join(n for v in k0.values() for n, _ in v).lower()
            if k0 and not any(x in ord_ for x in MA_MJUK):
                continue
            m = att[i][0]
            anrop["metal-archives"] += 1
            text, hur, ma_fel[i] = ma_genre(m, db.get(m, {}).get("land"))
            if text and (hur == "land" or not k0 or any(x in ord_ and x in text.lower() for x in MA_MJUK)):
                kallor[i]["metalarchives"] = [(n, 0) for n in ma_taggar(text)]
        # sammanväg
        dz_lista = None
        for i in valda:
            medl = att[i]
            k = {s: v for s, v in kallor[i].items() if v}
            text = genre_text(k)
            kalla = "+".join(s for s in ("musicbrainz", "metalarchives", "wikidata") if k.get(s)) if text else None
            status = None
            if text:
                status = "osaker" if osaker(k) else "ok"
            elif fel[i] and not k:
                status = "natfel"
            else:
                status = "ingen"
                # Deezer: sista reserv, bara för artist helt utan genre
                m0 = next((m for m in medl if not gn.get(m)), None)
                did = m0 and (db.get(m0, {}).get("mb_deezer") or db.get(m0, {}).get("deezer_id"))
                if did:
                    if dz_lista is None:
                        dz_lista = {g["id"]: DEEZER_GENRE_SV.get(g["name"], g["name"])
                                    for g in hamta_json("https://api.deezer.com/genre", forsok=2).get("data", [])}
                        anrop["deezer"] += 1
                    anrop["deezer"] += 1
                    v = deezer_genre(did, dz_lista)
                    if v and v not in ("All", "Alla"):
                        text, kalla, status = v, "deezer", "osaker"
            for m in medl:
                info = db.setdefault(m, {})
                if status != "natfel":
                    info["genre_data"] = {"mb": [[n, c] for n, c in (kallor[i].get("musicbrainz") or [])[:20]],
                                          "wd": [n for n, _ in (kallor[i].get("wikidata") or [])][:10],
                                          "ma": [n for n, _ in (kallor[i].get("metalarchives") or [])][:6],
                                          "status": status, "ts": idag}
                else:
                    info.setdefault("genre_data", {})["status"] = "natfel"
                if text and gn.get(m) != text:
                    if gn.get(m):
                        korrigerade += 1
                    else:
                        nya += 1
                    gn[m] = text
                    info["genre_kalla"] = kalla
        synka_genre(kal, db, band)
        efter = genre_statistik(kal, db, band)
        print(f"Genre: {efter['med_genre']} av {len(band)} band har genre (före {fore['med_genre']}), "
              f"{korrigerade} rättade, {nya} nya, {efter['flera_genrer']} med flera genrer, "
              f"{efter['osakra_eller_okanda']} osäkra/okända. Prövade {len(valda)} artister, anrop {anrop}, "
              f"{time.time() - t0:.0f} s. Källor: {efter['kalla']}.")
        print(f"Fakta: {sum(1 for b in band if wp.get(b, {}).get('d') or wp.get(b, {}).get('w'))} av {len(band)}.")
    except Exception as e:  # noqa: BLE001
        print(f"Genre och reservkällor hoppades över: {e}", file=sys.stderr)
