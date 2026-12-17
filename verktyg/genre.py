"""Wikidata/Wikipedia-fakta och genre."""
import datetime as dt
import json
import os
import re
import sys
import time
import urllib.error, urllib.parse, urllib.request
from grund import IDAG, REGLER, UA_BOT, hamta_json, las
from bandinfo import gammal, musicbrainz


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
    """Bästa genre ur en lista engelska namn: den mest specifika rock-/metaletiketten."""
    kand = [n for n in namn if GENRE_OK.search(n)]
    kand.sort(key=lambda n: (0 if re.search(r"metal|punk|core|grind|doom|stoner", n, re.I) else 1, -len(n)))
    return genre_sv(kand[0]) if kand else None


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


def genre_och_reserv(kal, db, band):
    """Fyller GN (genre) för alla band och fakta (WP) för band som saknar det, i ordning:
    1. Wikidata via Spotify-/MusicBrainz-ID, 2. MusicBrainz-taggar, 3. Wikidata via exakt bandnamn
    (bara entydiga träffar), 4. Deezer. Resultatet sparas (GN, WP, band.json) så att körningarna går snabbt."""
    idag = IDAG.isoformat()
    gn, wp = kal.setdefault("GN", {}), kal.setdefault("WP", {})
    try:
        saknar = [b for b in band if b not in gn]
        nyck = []
        for b in saknar:
            sid, mb = kal["SID"].get(b) or db.get(b, {}).get("spotify"), db.get(b, {}).get("mbid")
            if sid:
                nyck.append((b, "P1902", sid))
            if mb:
                nyck.append((b, "P434", mb))
        for b, g in (wd_genrer(nyck) if nyck else {}).items():
            v = valj_genre(g)
            if v:
                gn[b] = v
                db.setdefault(b, {})["genre_kalla"] = "wikidata"
        # fakta via exakt namn för band utan beskrivning/länk (och genre om den fortfarande saknas)
        utan_fakta = [b for b in band if not (wp.get(b, {}).get("d") or wp.get(b, {}).get("w")) and not wp.get(b, {}).get("n")]
        utan_genre = [b for b in band if b not in gn]
        namn = sorted(set(utan_fakta) | set(utan_genre))
        via = wd_via_namn(namn) if namn else {}
        for b in utan_fakta:
            if b in via and via[b][0]:
                wp[b] = dict(via[b][0], t=idag, n=idag)
            else:
                wp[b] = dict(wp.get(b, {}), t=idag, n=idag)
        for b in utan_genre:
            if b in via and b not in gn:
                v = valj_genre(via[b][1])
                if v:
                    gn[b] = v
                    db.setdefault(b, {})["genre_kalla"] = "wikidata-namn"
        # MusicBrainz-taggar
        for b in [b for b in band if b not in gn and db.get(b, {}).get("mbid")][:60]:
            try:
                a = musicbrainz(f"https://musicbrainz.org/ws/2/artist/{db[b]['mbid']}?inc=tags+genres&fmt=json")
            except Exception:  # noqa: BLE001
                break  # MusicBrainz upptaget, försök nästa körning
            tagg = sorted((a.get("genres") or []) + (a.get("tags") or []), key=lambda t: -t.get("count", 0))
            v = valj_genre([t["name"] for t in tagg])
            if v:
                gn[b] = v
                db[b]["genre_kalla"] = "musicbrainz"
        # Deezer
        rest = [b for b in band if b not in gn and (db.get(b, {}).get("mb_deezer") or db.get(b, {}).get("deezer_id"))]
        if rest:
            lista = {g["id"]: DEEZER_GENRE_SV.get(g["name"], g["name"])
                     for g in hamta_json("https://api.deezer.com/genre", forsok=2).get("data", [])}
            for b in rest:
                did = db[b].get("mb_deezer") or db[b].get("deezer_id")
                v = deezer_genre(did, lista)
                if v and v not in ("All", "Alla"):
                    gn[b] = v
                    db[b]["genre_kalla"] = "deezer"
        print(f"Genre: {sum(1 for b in band if b in gn)} av {len(band)} band har genre. "
              f"Fakta: {sum(1 for b in band if wp.get(b, {}).get('d') or wp.get(b, {}).get('w'))} av {len(band)}.")
    except Exception as e:  # noqa: BLE001
        print(f"Genre och reservkällor hoppades över: {e}", file=sys.stderr)


# ---------- tydligare genre: en extra, mer specifik genre från Last.fm och MusicBrainz-taggar ----------

VAGA_GENRER = {"hårdrock", "heavy metal", "metal", "rock", "pop", "alternativ rock", "rhythm and blues", "indierock",
               "pop / rock", "rock / pop", "folk", "blues"}
# Taggar som räknas som specifika undergenrer (engelska, små bokstäver). Allt annat (länder, årtionden, "seen live") ignoreras.
SPECIFIKA_TAGGAR = {
    "thrash metal", "death metal", "melodic death metal", "technical death metal", "brutal death metal", "black metal",
    "atmospheric black metal", "symphonic black metal", "doom metal", "stoner rock", "stoner metal", "sludge metal",
    "power metal", "symphonic metal", "gothic metal", "gothic rock", "progressive metal", "progressive rock",
    "folk metal", "viking metal", "pagan metal", "groove metal", "speed metal", "nu metal", "industrial metal",
    "alternative metal", "metalcore", "melodic metalcore", "deathcore", "grindcore", "post-hardcore", "hardcore punk",
    "melodic hardcore", "post-metal", "post-rock", "post-punk", "punk rock", "pop punk", "skate punk", "folk punk",
    "garage rock", "psychedelic rock", "blues rock", "glam metal", "glam rock", "southern rock", "melodic rock",
    "noise rock", "grunge", "post-grunge", "emo", "crossover thrash", "heavy psych", "new wave", "indie rock",
    "industrial", "hardcore", "traditional heavy metal", "hard rock", "alternative rock", "goth rock", "shoegaze",
}
TAGG_ALIAS = {"melodeath": "melodic death metal", "prog metal": "progressive metal", "prog rock": "progressive rock",
              "stoner": "stoner rock", "doom": "doom metal", "thrash": "thrash metal", "folk rock metal": "folk metal",
              "nwobhm": "traditional heavy metal", "heavy psychedelic rock": "heavy psych", "post hardcore": "post-hardcore",
              "pop-punk": "pop punk", "gothic": "gothic rock", "goth": "gothic rock", "progressive": "progressive rock"}
# Hårdrock/heavy metal/vanlig rock räknas inte som "extra" genre; de är redan huvudgenren eller för vaga.
EJ_EXTRA = {"hard rock", "alternative rock", "traditional heavy metal"}


def lastfm_taggar(namn, mbid=None):
    """[(tagg, räknare 0-100)] från Last.fm artist.getTopTags. Tom lista utan LASTFM_API_KEY eller vid fel."""
    nyckel = os.environ.get("LASTFM_API_KEY", "").strip()
    if not nyckel:
        return []
    q = {"method": "artist.gettoptags", "api_key": nyckel, "format": "json", "autocorrect": 1}
    q.update({"mbid": mbid} if mbid else {"artist": namn})
    try:
        d = hamta_json("https://ws.audioscrobbler.com/2.0/?" + urllib.parse.urlencode(q), forsok=2)
        return [(t["name"], int(t.get("count") or 0)) for t in (d.get("toptags") or {}).get("tag", [])]
    except Exception:  # noqa: BLE001
        return []


def basta_specifika(taggar, antal=1):
    """Viktad röstning: varje källas räknare normeras mot källans högsta, taggarna normaliseras (alias,
    gemener) och bara kända undergenrer räknas. Returnerar de bästa svenska namnen, de mest specifika först vid lika."""
    poang = {}
    for lista in taggar:  # en lista per källa
        topp = max([c for _, c in lista] + [1])
        for namn, c in lista:
            n = re.sub(r"\s+", " ", namn.strip().lower().replace("music", "")).strip()
            n = TAGG_ALIAS.get(n, n)
            if n in SPECIFIKA_TAGGAR and n not in EJ_EXTRA:
                poang[n] = poang.get(n, 0) + c / topp
    ranka = sorted(poang, key=lambda n: (-round(poang[n], 2), -len(n)))
    return [genre_sv(n) for n in ranka[:antal] if poang[n] >= 0.25]


def lagg_till_genre(nuv, extra):
    """'Hårdrock' + 'Thrash metal' -> 'Hårdrock / Thrash metal'. Ingen dubblett om extra redan ingår."""
    if not extra or extra.lower() in nuv.lower() or nuv.lower() in extra.lower():
        return extra if nuv.lower() in extra.lower() else nuv
    return f"{nuv} / {extra}"


def forfina_genrer(kal, db, band):
    """Band med bara en vag genre (Hårdrock, Heavy metal, Rock ...) får en extra specifik genre om Last.fm eller
    MusicBrainz-taggarna har någon. Det är okej att ett band stannar på Hårdrock om inget bättre finns.
    Varje band prövas högst en gång per 60 dagar (db[band]['genre_forfinad'])."""
    idag = dt.date.today()
    gn = kal.setdefault("GN", {})
    for b, g in list(gn.items()):
        if re.search(r"\smusic$", g, re.I):
            gn[b] = genre_sv(g)  # "Heavy metal music" -> "Heavy metal"
    kand = []
    for b in band:
        g = gn.get(b)
        if not g or g.lower().strip() not in VAGA_GENRER:
            continue
        sent = db.get(b, {}).get("genre_forfinad")
        if sent and (idag - dt.date.fromisoformat(sent)).days < 60:
            continue
        kand.append(b)
    ny = 0
    mb_ok = True
    for b in kand[:80]:
        info = db.setdefault(b, {})
        listor = []
        lf = lastfm_taggar(b, info.get("mbid"))
        if lf:
            listor.append(lf)
        if mb_ok and info.get("mbid"):
            try:
                a = musicbrainz(f"https://musicbrainz.org/ws/2/artist/{info['mbid']}?inc=tags+genres&fmt=json")
                listor.append([(t["name"], t.get("count", 0)) for t in (a.get("genres") or []) + (a.get("tags") or [])])
            except Exception:  # noqa: BLE001
                mb_ok = False  # MusicBrainz upptaget, försök igen nästa körning
        if not listor or (not lf and not mb_ok):
            continue
        extra = basta_specifika(listor)
        if extra:
            gn[b] = lagg_till_genre(gn[b], extra[0])
            info["genre_kalla"] = (info.get("genre_kalla") or "") + "+taggar"
            ny += 1
        info["genre_forfinad"] = idag.isoformat()
    print(f"Genre: {ny} av {len(kand)} vaga genrer fick en extra specifik genre"
          f"{'' if os.environ.get('LASTFM_API_KEY') else ' (utan Last.fm, ingen LASTFM_API_KEY)'}.")
