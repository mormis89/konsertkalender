"""Bandinfo: SpotAPI-data, MusicBrainz/Wikidata-land, lyssnare, bilder och liknande artister."""
import datetime as dt
from artistmetadata import artistnycklar, wd_artister, WD_ANROP
import html
import json
import os
import re
import sys
import threading
import time
import urllib.error, urllib.parse, urllib.request
from grund import BAND, BILDER, DATA, IDAG, ISOLAND, KAL, OGILTIG_OMFORSOK_DAGAR, SPOTAPI_OGILTIGA, UA_BOT, akt, hamta_json, huvudband, las, lyssnare_tal, lyssnare_text, norm, skriv


SPOTAPI_FIL = os.environ.get("SPOTAPI_FIL") or os.path.join(DATA, "spotapi.json")
_SPOTAPI = {}


def spotapi():
    """Data från spotapi_hamta.py (eget jobb utan hemligheter). Tom {} om filen saknas eller hämtningen föll;
    då används Deezer, streamclout och Music Metrics Vault som förut."""
    if not _SPOTAPI:
        try:
            with open(SPOTAPI_FIL, encoding="utf-8") as f:
                d = json.load(f)
            _SPOTAPI.update(d if isinstance(d, dict) and d.get("band") is not None else {"tom": True})
        except (OSError, ValueError):
            _SPOTAPI["tom"] = True
    return _SPOTAPI


def spara_ogiltiga():
    """Sparar band som SpotAPI-jobbet inte kunde tolka ("invalid artist") i spotapi_ogiltiga.json, så att
    de inte försöks om varje körning (spotapi_hamta.py hoppar över dem i OGILTIG_OMFORSOK_DAGAR dagar).
    Jobbet saknar skrivrättigheter, så sparandet sker här. Gamla poster som försöktes igen och nu fungerar rensas."""
    d = las(SPOTAPI_OGILTIGA, {}) or {}
    sp = spotapi()
    nya = sp.get("ogiltiga") or []
    for b in nya:
        d[norm(b)] = IDAG.isoformat()
    if sp.get("band") is not None:  # giltig körning: ta bort poster som gått ut utan att dyka upp igen
        gräns = (IDAG - dt.timedelta(days=OGILTIG_OMFORSOK_DAGAR * 2)).isoformat()
        d = {k: v for k, v in d.items() if v >= gräns}
    if d != (las(SPOTAPI_OGILTIGA, {}) or {}):
        skriv(SPOTAPI_OGILTIGA, dict(sorted(d.items())))
        print(f"SpotAPI: {len(nya)} band kunde inte läsas och sparades ({len(d)} totalt), de försöks inte om varje körning.")


def spotapi_band(sid):
    """SpotAPI-posten för ett Spotify-ID: lyssnare, foljare, top, lika, bild. Annars None."""
    return (spotapi().get("band") or {}).get(sid) if sid else None


def spotify_artist(band, sid=None):
    """Artist-ID och bild via SpotAPI-data. Genrer ges inte; de kommer från Wikidata/MusicBrainz/Deezer."""
    sid = sid or (spotapi().get("sok") or {}).get(band)
    d = spotapi_band(sid)
    if not sid:
        return None
    return {"id": sid, "genrer": [], "bild": d.get("bild") if d else None}


MB_SENAST = [0.0]


MB_LAS = threading.Lock()
MB_CACHE_LAS = threading.Lock()
MB_CACHE = {}
MB_ANROP = [0]


def mb_artist_url(mbid):
    """Ett gemensamt artistuppslag för land, externa länkar och genre."""
    return f"https://musicbrainz.org/ws/2/artist/{mbid}?inc=url-rels+tags+genres&fmt=json"


MB_FEL = [0]  # misslyckade anrop i rad (efter alla omförsök)
MB_MAX_FEL = 4  # därefter pausar MusicBrainz-anropen en stund
MB_PAUS = 300  # sekunder paus när MB_MAX_FEL nåtts (sedan provas ett anrop igen; ett nytt fel pausar igen)
MB_STOPP_TILL = [0.0]
MB_FELTID = [0.0]  # sekunder som gått åt till misslyckade anrop (väntan och omförsök) i den här körningen
MB_FELTID_MAX = 600  # över det stängs MusicBrainz av för resten av körningen, så att ett driftstopp max kostar 10 min


class MBUpptaget(Exception):
    """MusicBrainz svarar 503/429/tidsgräns gång på gång: pausa så att körningen inte hänger sig."""


def musicbrainz(url):
    """MusicBrainz tillåter ett anrop per sekund och kräver en egen User-Agent. Ett anrop åt gången (även över trådar),
    Retry-After följs, och efter MB_MAX_FEL misslyckade anrop i rad pausas MusicBrainz i MB_PAUS sekunder
    (anropen under pausen kastar MBUpptaget direkt; det som saknas tas nästa körning)."""
    # Låset omfattar även felräknare och kontroll före anropet. Samma lyckade
    # uppslag (även tomma) kan användas av flera steg utan nya nätanrop.
    with MB_CACHE_LAS:
        if url in MB_CACHE:
            return MB_CACHE[url]
        if time.time() < MB_STOPP_TILL[0]:
            raise MBUpptaget("MusicBrainz pausat (för många fel i rad)")
        t0 = time.monotonic()
        try:
            ut = _musicbrainz(url)
        except urllib.error.HTTPError as e:
            if e.code in (429, 503):
                _mb_fel(time.monotonic() - t0)
            raise
        except (ConnectionError, TimeoutError, urllib.error.URLError):
            _mb_fel(time.monotonic() - t0)
            raise
        MB_FEL[0] = 0
        # Bara verkliga MusicBrainz-URL:er; inte testnycklar eller främmande tjänster.
        if url.startswith("https://musicbrainz.org/ws/2/"):
            MB_CACHE[url] = ut
        return ut


def _mb_fel(sekunder=0.0):
    MB_FELTID[0] += sekunder
    if MB_FELTID[0] > MB_FELTID_MAX:
        MB_STOPP_TILL[0] = float("inf")
        print(f"MusicBrainz: {MB_FELTID[0]:.0f} s gått åt till fel, stängs av resten av körningen.", file=sys.stderr, flush=True)
        return
    MB_FEL[0] += 1
    if MB_FEL[0] >= MB_MAX_FEL:
        MB_STOPP_TILL[0] = time.time() + MB_PAUS
        MB_FEL[0] = MB_MAX_FEL - 1  # efter pausen räcker ett fel till för att pausa igen
        print(f"MusicBrainz: {MB_MAX_FEL} fel i rad, pausar {MB_PAUS} s.", file=sys.stderr, flush=True)


def _musicbrainz(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA_BOT, "Accept": "application/json"})
    with MB_LAS:  # ett anrop åt gången och minst 1,1 s mellan anropen, även när flera trådar frågar
        for n in range(4):
            vanta = 1.1 - (time.time() - MB_SENAST[0])
            if vanta > 0:
                time.sleep(vanta)
            MB_SENAST[0] = time.time()
            paus = 5 * (n + 1)
            try:
                MB_ANROP[0] += 1
                with urllib.request.urlopen(req, timeout=30) as r:
                    return json.load(r)
            except urllib.error.HTTPError as e:
                if e.code not in (429, 503) or n == 3:
                    raise
                try:  # Retry-After i sekunder, högst en minut
                    paus = min(max(paus, int(e.headers.get("Retry-After", 0))), 60)
                except (TypeError, ValueError):
                    pass
            except (ConnectionError, TimeoutError, urllib.error.URLError):
                if n == 3:
                    raise
            time.sleep(paus)
            MB_SENAST[0] = time.time()


def deezer_via_musicbrainz(db, band, sid):
    """Rätt Deezer-ID för bandet via MusicBrainz länkar från Spotify-ID. Sparas i band.json.
    Ger None om MusicBrainz inte känner bandet eller saknar Deezer-länk."""
    post = db.setdefault(band, {})
    if "mb_deezer" in post:
        return post["mb_deezer"]
    did = None
    try:
        mbid = post.get("mbid")
        if not mbid:
            q = urllib.parse.quote(f"https://open.spotify.com/artist/{sid}", safe="")
            u = musicbrainz(f"https://musicbrainz.org/ws/2/url?resource={q}&inc=artist-rels&fmt=json")
            mbid = next((r["artist"]["id"] for r in u.get("relations", []) if r.get("artist")), None)
        if mbid:
            post["mbid"] = mbid
            a = musicbrainz(mb_artist_url(mbid))
            post["mb_land_kod"] = a.get("country") or None  # sparas så att landet inte kräver ett till anrop
            post["mb_omrade"] = (a.get("area") or {}).get("id")
            for r in a.get("relations", []):
                m = re.search(r"deezer\.com/(?:\w+/)?artist/(\d+)", (r.get("url") or {}).get("resource", ""))
                if m:
                    did = int(m.group(1))
                    break
    except urllib.error.HTTPError as e:
        if e.code != 404:
            return None  # försök igen nästa körning
    except Exception:  # noqa: BLE001
        return None
    post["mb_deezer"] = did
    return did



FORSOK_IGEN_DAGAR = 30  # band utan land eller lyssnare provas igen efter så här många dagar
LYSSNARE_MAX_ALDER = 30  # dagar innan en lyssnarsiffra hämtas på nytt
LYSSNARE_MAX_PER_KORNING = 60  # snällt mot källorna; resten tas nästa körning


def gammal(datum, dagar):
    return not datum or datum < (IDAG - dt.timedelta(days=dagar)).isoformat()


def mb_omrade_land(area):
    """Landkod för ett MusicBrainz-område. Städer ('Bristol') följs uppåt via 'part of' till landet."""
    for _ in range(5):
        if not area:
            return None
        koder = area.get("iso-3166-1-codes") or []
        if koder:
            return koder[0]
        a = musicbrainz(f"https://musicbrainz.org/ws/2/area/{area['id']}?inc=area-rels&fmt=json")
        if a.get("iso-3166-1-codes"):
            return a["iso-3166-1-codes"][0]
        area = next((r["area"] for r in a.get("relations", [])
                     if r.get("type") == "part of" and r.get("direction") == "backward" and r.get("area")), None)
    return None


ROCKORD = ("metal", "rock", "punk", "core", "grunge", "doom", "sludge", "stoner", "goth", "post-punk",
           "shoegaze", "indie", "emo", "grind", "thrash", "industrial", "prog", "hardcore", "blackgaze")


def rockig(x):
    txt = " ".join([x.get("disambiguation", "")] + [t["name"] for t in x.get("tags", [])]).lower()
    return any(o in txt for o in ROCKORD)


def mb_valj(band, artister):
    """Väljer rätt artist bland flera i MusicBrainz: samma namn, helst rock/metal, och vid flera sådana
    den som är klart mest taggad (mest känd). Annars ingen, hellre tomt än fel band."""
    lika = [x for x in artister if norm(x.get("name", "")) == norm(band)
            or any(norm(a.get("name", "")) == norm(band) for a in x.get("aliases", []) or [])]
    if len(lika) <= 1:
        return lika[0] if lika else None
    rock = sorted((x for x in lika if rockig(x)), key=lambda x: -sum(t.get("count", 0) for t in x.get("tags", [])))
    if len(rock) == 1:
        return rock[0]
    if len(rock) > 1:
        a, b = (sum(t.get("count", 0) for t in x.get("tags", [])) for x in rock[:2])
        if a >= 5 and a >= 3 * b:
            return rock[0]
    return None


def mb_namnsok(band):
    """Bandet i MusicBrainz via namn när Spotify-länk saknas. Bara exakt samma namn räknas, och finns flera
    med samma namn väljs det enda som har rock-/metaltaggar eller beskrivning, annars inget (så att
    namnkrockar som 'Sadness' eller 'Chelsea' inte ger fel land)."""
    q = urllib.parse.quote(f'artist:"{band}"')
    r = musicbrainz(f"https://musicbrainz.org/ws/2/artist/?query={q}&limit=10&fmt=json")
    return mb_valj(band, r.get("artists", []))


def band_land(db, band, sid, wd=None):
    """Bandets ursprungsland (på svenska), sparat i band.json som "land". Källor i ordning:
    1. Wikidata via Spotify-ID (wd, från wd_artister), 2. MusicBrainz via Spotify-länk,
    3. MusicBrainz via namn (se mb_namnsok). Band utan träff provas igen efter FORSOK_IGEN_DAGAR.
    Misslyckade anrop sparas inte, så de provas igen nästa körning."""
    post = db.setdefault(band, {})
    if post.get("land"):
        return post["land"]
    if "land" in post and not gammal(post.get("land_datum"), FORSOK_IGEN_DAGAR):
        return None
    land, kalla = None, None
    wdpost = (wd or {}).get(band) or (wd or {}).get(sid)
    if wdpost:
        post["wikidata"] = wdpost["qid"]
        land, kalla = wdpost.get("land"), "wikidata"
        if wdpost.get("mbid") and not post.get("mbid"):
            post["mbid"] = wdpost["mbid"]
    try:
        if not land:
            mbid, a = post.get("mbid"), None
            if not mbid and sid:
                q = urllib.parse.quote(f"https://open.spotify.com/artist/{sid}", safe="")
                try:
                    u = musicbrainz(f"https://musicbrainz.org/ws/2/url?resource={q}&inc=artist-rels&fmt=json")
                    kopplade = [r["artist"] for r in u.get("relations", []) if r.get("artist")]
                    if len(kopplade) > 1:  # samma länk på flera artister: ta den som heter som bandet
                        kopplade = [x for x in kopplade if norm(x.get("name", "")) == norm(band)][:1] or kopplade[:1]
                    mbid = kopplade[0]["id"] if kopplade else None
                except urllib.error.HTTPError as e:
                    if e.code != 404:
                        raise
                if mbid:
                    post["mbid"] = mbid
            if mbid and post.get("mb_land_kod"):
                a = {"country": post["mb_land_kod"]}  # redan hämtad tillsammans med Deezer-länken
            elif mbid:
                a = musicbrainz(mb_artist_url(mbid))
            else:
                a = mb_namnsok(band)
                if a:
                    post["mbid"] = a["id"]
            if a:
                kod = a.get("country") or mb_omrade_land(a.get("area"))
                if kod:
                    post["mb_land_kod"] = kod
                    land, kalla = ISOLAND.get(kod, kod), "musicbrainz"
    except Exception as e:  # noqa: BLE001
        print(f"Land för {band}: {e}", file=sys.stderr)
        return None
    post["land"] = land
    post["land_datum"] = IDAG.isoformat()
    if kalla:
        post["land_kalla"] = kalla
    return land


def spotify_via_musicbrainz(db, band):
    """Spotify-ID från bandets MusicBrainz-länkar, för band där källan inte gav något ID."""
    post = db.setdefault(band, {})
    if post.get("spotify") or "mb_spotify" in post:
        return post.get("spotify")
    try:
        if not post.get("mbid"):
            hit = mb_namnsok(band)
            if not hit:
                post["mb_spotify"] = None
                return None
            post["mbid"] = hit["id"]
        a = musicbrainz(mb_artist_url(post["mbid"]))
        if a.get("country"):
            post["mb_land_kod"] = a["country"]
        if a.get("area"):
            post["mb_omrade"] = a["area"].get("id")
    except Exception:  # noqa: BLE001
        return None
    sid = next((m.group(1) for r in a.get("relations", [])
                for m in [re.search(r"open\.spotify\.com/artist/([0-9A-Za-z]{22})", (r.get("url") or {}).get("resource", ""))]
                if m), None)
    post["mb_spotify"] = sid
    if sid:
        post["spotify"] = sid
    return sid


STREAMCLOUT_ANROP = os.path.join(DATA, "streamclout_anrop.json")
STREAMCLOUT_MAX_PER_DAG = 90
STREAMCLOUT_AV = [False]


def streamclout_lyssnare(sid):
    """Månadslyssnare via streamclout.io:s API. Kräver en gratis nyckel (100 anrop/dag) i
    hemligheten STREAMCLOUT_API_KEY. Ger (antal, datum) eller None."""
    nyckel_ = os.environ.get("STREAMCLOUT_API_KEY")
    if not nyckel_ or STREAMCLOUT_AV[0]:
        return None
    # Gratisgränsen är 100 anrop per dag: räkna per datum (sparas i repot) och sluta vid 90
    rakn = las(STREAMCLOUT_ANROP, {})
    if rakn.get("datum") != IDAG.isoformat():
        rakn = {"datum": IDAG.isoformat(), "antal": 0}
    if rakn["antal"] >= STREAMCLOUT_MAX_PER_DAG:
        return None  # resten tas med Music Metrics Vault
    rakn["antal"] += 1
    skriv(STREAMCLOUT_ANROP, rakn)
    req = urllib.request.Request(f"https://apiv2.streamclout.io/api/v1/artists/{sid}",
                                 headers={"Authorization": f"Bearer {nyckel_}", "User-Agent": UA_BOT,
                                          "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            n = json.load(r).get("monthly_listeners")
        return (int(n), IDAG.isoformat()) if n else None
    except urllib.error.HTTPError as e:
        if e.code in (401, 402, 403, 429):
            STREAMCLOUT_AV[0] = True  # fel nyckel eller slut på anrop: resten av körningen går via MMV
        return None
    except Exception:  # noqa: BLE001
        return None


SPOTIFY_SENAST = [0.0]


def spotify_sida(sid):
    """(artistnamn, månadslyssnare eller None) ur artistens öppna sida på open.spotify.com (beskrivningen
    "Artist · 235.8K monthly listeners.", robots.txt tillåter /artist/). None om sidan inte finns. Nätfel kastas."""
    vanta = 1.0 - (time.time() - SPOTIFY_SENAST[0])
    if vanta > 0:
        time.sleep(vanta)
    SPOTIFY_SENAST[0] = time.time()
    req = urllib.request.Request(f"https://open.spotify.com/artist/{sid}",
                                 headers={"User-Agent": UA_BOT, "Accept-Language": "en"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            t = r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise
    titel = re.search(r'<meta property="og:title" content="([^"]*)"', t)
    m = re.search(r'content="Artist · ([\d.,]+)([KMB]?) monthly listeners?\.?"', t)
    n = int(round(float(m.group(1).replace(",", "")) * {"K": 1e3, "M": 1e6, "B": 1e9}.get(m.group(2), 1))) if m else None
    return html.unescape(titel.group(1)) if titel else "", n


def spotify_sida_lyssnare(sid):
    """Månadslyssnare från artistens Spotify-sida. Tar band som SpotAPI inte kan läsa. Ger (antal, datum) eller None."""
    try:
        sida = spotify_sida(sid)
    except Exception:  # noqa: BLE001
        return None
    return (sida[1], IDAG.isoformat()) if sida and sida[1] else None


MMV_SENAST = [0.0]
ENHET_DAGAR = {"second": 0, "minute": 0, "hour": 0, "day": 1, "week": 7, "month": 30, "year": 365}


def mmv_lyssnare(sid):
    """Månadslyssnare på Spotify enligt Music Metrics Vault (musicmetricsvault.com, öppen sida som
    tillåter robotar). Siffran läses ur sidans beskrivning, som '1.7 million monthly listeners' eller
    '19,275 monthly listeners', och datumet ur 'Last updated: 3 weeks ago'. Ger (antal, datum) eller None.
    Sidans uppdateringsknapp används aldrig."""
    vanta = 2.0 - (time.time() - MMV_SENAST[0])
    if vanta > 0:
        time.sleep(vanta)
    MMV_SENAST[0] = time.time()
    req = urllib.request.Request(f"https://www.musicmetricsvault.com/artists/x/{sid}", headers={"User-Agent": UA_BOT})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            t = r.read().decode("utf-8", "replace")
    except Exception:  # noqa: BLE001
        return None
    m = re.search(r'statistics: ([\d.,]+)( million| billion|K)? monthly listeners', t)
    if not m:
        return None
    tal = float(m.group(1).replace(",", ""))
    n = int(tal * {" million": 1e6, " billion": 1e9, "K": 1e3}.get(m.group(2), 1))
    u = re.search(r"Last updated:\s*(\d+|an?|one)\s+(second|minute|hour|day|week|month|year)s? ago", t)
    datum = IDAG
    if u:
        antal = 1 if u.group(1) in ("a", "an", "one") else int(u.group(1))
        datum = IDAG - dt.timedelta(days=antal * ENHET_DAGAR[u.group(2)])
    if datum < IDAG - dt.timedelta(days=400):
        return None  # för gammal för att lita på
    return (n, datum.isoformat()) if n else None


def band_lyssnare(db, band, sid):
    """Månadslyssnare på Spotify, sparade i band.json ("lyssnare", "datum", "kalla"). Källor i ordning: SpotAPI
    (alltid färskast), artistens sida på Spotify, streamclout-API:t (om nyckel finns), Music Metrics Vault. De tre
    sista hämtas när siffran saknas eller är äldre än LYSSNARE_MAX_ALDER dagar. "datum" är källans datum för siffran, "hamtad" när den senast hämtades.
    Ger (antal, hämtad) där hämtad är True om ett anrop gjordes."""
    post = db.setdefault(band, {})
    if not sid:
        return post.get("lyssnare"), False
    if post.get("spotify") and post["spotify"] != sid:
        return None, False  # annan artist: återanvänd eller skriv inte lyssnarsiffran
    sp = spotapi_band(sid)
    if sp and sp.get("lyssnare"):  # SpotAPI först, utan anrop härifrån (hämtades i ett eget jobb)
        post.update({"lyssnare": sp["lyssnare"], "datum": spotapi().get("datum") or IDAG.isoformat(),
                     "kalla": "spotapi", "hamtad": IDAG.isoformat()})
        return post["lyssnare"], True
    if post.get("lyssnare") and not gammal(post.get("hamtad") or post.get("datum"), LYSSNARE_MAX_ALDER):
        return post["lyssnare"], False
    # Spotifys egen sida provas även om reservkällorna nyligen gav noll träff, en gång per dag
    svar, kalla = None, "spotify"
    if post.get("spotify_sida_provad") != IDAG.isoformat():
        svar = spotify_sida_lyssnare(sid)
    if not svar:
        post["spotify_sida_provad"] = IDAG.isoformat()
        if not post.get("lyssnare") and not gammal(post.get("lyssnare_provad"), 7):
            return None, False
        svar, kalla = streamclout_lyssnare(sid), "streamclout"
    if not svar:
        svar, kalla = mmv_lyssnare(sid), "musicmetricsvault"
    if svar:
        post.update({"lyssnare": svar[0], "datum": svar[1], "kalla": kalla, "hamtad": IDAG.isoformat()})
    else:
        post["lyssnare_provad"] = IDAG.isoformat()
    return post.get("lyssnare"), True

def land_och_lyssnare(kal, db, band):
    """Fyller i land (LB) och månadslyssnare (LS) för banden. Wikidata först i ett samlat anrop,
    sedan MusicBrainz och Music Metrics Vault band för band."""
    kal.setdefault("LB", {})
    t0 = time.monotonic()
    mb_fore, wd_fore = MB_ANROP[0], WD_ANROP[0]
    # Använd befintliga ID:n före nya MusicBrainz-anrop; prova även MBID/QID/Deezer-ID.
    utan_land = [hb for hb in band if not kal["LB"].get(hb) and not db.get(hb, {}).get("land")
                 and ("land" not in db.get(hb, {}) or gammal(db[hb].get("land_datum"), FORSOK_IGEN_DAGAR))]
    try:
        wd = wd_artister([n for hb in utan_land for n in artistnycklar(kal, db, hb)], delresultat=True)
    except Exception as e:  # nätfel ska inte stoppa berikningen
        print(f"Wikidata-land: {e}", file=sys.stderr)
        wd = {}
    for hb in band:
        if not kal["SID"].get(hb) and not db.get(hb, {}).get("spotify_fel"):
            # Ett gemensamt ID-uppslag kan ge MBID direkt.
            if wd.get(hb, {}).get("mbid") and not db.get(hb, {}).get("mbid"):
                db.setdefault(hb, {})["mbid"] = wd[hb]["mbid"]
            sid = (wd.get(hb) or {}).get("spotify") or spotify_via_musicbrainz(db, hb)
            if sid:
                kal["SID"][hb] = sid
    nya_land, nya_ls, anrop = 0, 0, 0
    for hb in band:
        if not kal["LB"].get(hb):
            land = band_land(db, hb, kal["SID"].get(hb), wd)
            if land:
                kal["LB"][hb] = land
                nya_land += 1
        if not kal["SID"].get(hb) and db.get(hb, {}).get("mbid") and not db[hb].get("spotify_fel"):
            sid = spotify_via_musicbrainz(db, hb)
            if sid:
                kal["SID"][hb] = sid
        if anrop >= LYSSNARE_MAX_PER_KORNING:
            continue
        fore = db.get(hb, {}).get("lyssnare")
        n, hamtad = band_lyssnare(db, hb, kal["SID"].get(hb))
        anrop += hamtad and db.get(hb, {}).get("kalla") != "spotapi"  # SpotAPI-siffror kostar inget anrop här
        if n and (hamtad and n != fore or not kal["LS"].get(hb)):
            nya_ls += not kal["LS"].get(hb)
            kal["LS"][hb] = lyssnare_text(n)
    print(f"Land: {nya_land} nya ({sum(1 for hb in band if kal['LB'].get(hb))} av {len(band)} band). "
          f"Lyssnare: {nya_ls} nya ({sum(1 for hb in band if kal['LS'].get(hb))} av {len(band)}), {anrop} hämtningar. "
          f"MusicBrainz: {MB_ANROP[0] - mb_fore}, Wikidata: {WD_ANROP[0] - wd_fore} faktiska anrop, "
          f"{time.monotonic() - t0:.1f} s totalt.")


def cmd_land_lyssnare(_args):
    """Bara land och lyssnare för alla band i kalendern (utan Spotify-nycklar)."""
    kal, db = las(KAL), band_db()
    land_och_lyssnare(kal, db, sorted({akt(c["a"], kal["SID"]) for c in kal["C"]}))
    skriv(KAL, kal)
    skriv(BAND, db)


def bild_url_av(sid, kal, band, hb):
    """Spotifys bildadress (640 px) för ett band: via SpotAPI-data, annars via den sparade bild-hashen (IMG)."""
    sp = spotapi_band(sid)
    if sp and sp.get("bild"):
        return sp["bild"]
    for namn in (band, hb):
        if kal["IMG"].get(namn):
            return "https://i.scdn.co/image/" + kal["IMG"][namn].replace("ab6761610000f178", "ab6761610000e5eb")
    return None


def ta_bort_bildfiler(sokv):
    """Tar bort en sparad bandbild (och miniatyren) när bandet fått en bildadress i stället."""
    for fil in (os.path.join(DATA, sokv), os.path.join(DATA, "bilder", "t", os.path.basename(sokv))):
        try:
            os.remove(fil)
        except OSError:
            pass


def uppgradera_bilder(kal, db, max_antal=400):
    """Byter sparade bildfiler (bilder/...) mot Spotifys bildadress i IB. Bandet behåller filen tills en adress hittats.
    Webbläsaren hämtar bilden direkt från Spotify, så inga bilder behöver lagras i repot."""
    bytta = []
    for band, sokv in list(kal["IB"].items()):
        if len(bytta) >= max_antal or not sokv.startswith("bilder/"):
            continue
        hb = huvudband(band)
        sid = kal["SID"].get(band) or kal["SID"].get(hb)
        url = bild_url_av(sid, kal, band, hb)
        if not url and sid:
            sp = spotify_artist(hb, sid)
            url = sp and sp["bild"]
        if not url:
            info = db.get(hb, {})
            did = deezer_via_musicbrainz(db, hb, sid) if sid else info.get("deezer_id")
            if did:
                try:
                    url = hamta_json(f"https://api.deezer.com/artist/{did}")["picture_big"]
                except Exception:  # noqa: BLE001
                    url = None
        if url and url.startswith("https://") and "/artist//" not in url:
            kal["IB"][band] = url
            ta_bort_bildfiler(sokv)
            bytta.append(band)
    if bytta:
        print(f"Bildadresser i stället för sparade bilder: {len(bytta)}")
    return bytta


def rensa_bildfiler(kal):
    """Tar bort bildfiler i bilder/ som ingen IB-post pekar på (vid bygget)."""
    if not os.path.isdir(BILDER):
        return
    behalls = {os.path.basename(v) for v in kal["IB"].values() if v.startswith("bilder/")}
    for rot, _mappar, filer in os.walk(BILDER):
        for fil in filer:
            if fil not in behalls and fil.lower().endswith((".webp", ".jpg", ".jpeg", ".png")):
                try:
                    os.remove(os.path.join(rot, fil))
                except OSError:
                    pass


def liknande_artister(kal, db, band, max_antal=150):
    """Liknande artister (RA), högst sex per band: Spotifys egna via SpotAPI, annars Deezers öppna /artist/{id}/related.

    Deezer-ID tas från MusicBrainz när bandet har Spotify-ID (undviker namnkrockar); saknar MusicBrainz
    Deezer-länken eller bandet Spotify-ID används Deezers namnsökning (exakt namnträff). Band som aldrig
    fått någon lista tas först, så att inget band hamnar sist i alfabetet och svälts på plats. Festivalband
    får inga liknande artister. Tomma listor provas om efter 14 dagar, fyllda förnyas efter 180 dagar."""
    ra = kal.setdefault("RA", {})
    datum = kal.setdefault("RA_datum", {})
    gammal = (IDAG - dt.timedelta(days=180)).isoformat()
    gammal_tom = (IDAG - dt.timedelta(days=14)).isoformat()
    konsertband = {huvudband(c.get("a", "")) for c in kal.get("C", [])}
    klara = 0

    for hb in sorted((b for b in band if b in konsertband), key=lambda b: (bool(ra.get(b)), b)):  # bara konsertband
        spd = spotapi_band(kal["SID"].get(hb))
        if spd and spd.get("lika"):  # Spotifys egna liknande artister går först och förnyas varje körning
            ny = [n for n in spd["lika"] if norm(n) != norm(hb)][:6]
            if ra.get(hb) != ny or datum.get(hb) != IDAG.isoformat():
                ra[hb], datum[hb] = ny, IDAG.isoformat()
                klara += 1
            continue
        if hb in ra and datum.get(hb, "") >= (gammal if ra[hb] else gammal_tom):
            continue
        if klara >= max_antal:
            continue  # Spotify-listor ovan ska fortfarande hinna uppdateras
        sid = kal["SID"].get(hb)
        did = deezer_via_musicbrainz(db, hb, sid) if sid else None
        if not did:
            if (db.get(hb) or {}).get("deezer_id") is None:
                if deezer_fans(db, hb) is None:
                    continue  # sökningen föll (t.ex. Deezers hastighetsgräns): spara ingen tom lista, försök igen
                time.sleep(0.3)
            did = (db.get(hb) or {}).get("deezer_id")
        namn = []
        if did:
            try:
                rel = hamta_json(f"https://api.deezer.com/artist/{did}/related?limit=10", forsok=2).get("data") or []
                namn = [a["name"] for a in rel if a.get("name") and norm(a["name"]) != norm(hb)][:6]
            except Exception:  # noqa: BLE001
                continue  # försök igen nästa körning
        ra[hb] = namn
        datum[hb] = IDAG.isoformat()
        klara += 1
        time.sleep(0.2)
    if klara:
        print(f"Liknande artister: {klara} band uppdaterade")


# ---------- fakta från Wikidata/Wikipedia (WP) ----------


def band_db():
    """band.json, sådd från kalenderns LS/SID/GN första gången."""
    db = las(BAND)
    if db is not None:
        return db
    kal = las(KAL)
    db = {}
    for b, txt in kal["LS"].items():
        n = lyssnare_tal(txt)
        db[b] = {"lyssnare": n, "datum": "2026-12-15", "kalla": "kalendern"}
    for b, sid in kal["SID"].items():
        db.setdefault(b, {})["spotify"] = sid
    for b, g in kal["GN"].items():
        db.setdefault(b, {})["genre"] = g
    skriv(BAND, db)
    return db


def deezer_fans(db, band):
    """Antal fans på Deezer (gratis API utan nyckel). Sparas i band.json i 30 dagar."""
    post = db.setdefault(band, {})
    if "deezer_fans" in post and post.get("deezer_datum", "") >= (IDAG - dt.timedelta(days=30)).isoformat():
        return post["deezer_fans"]
    try:
        q = urllib.parse.quote(band)
        d = hamta_json(f"https://api.deezer.com/search/artist?q={q}&limit=5", forsok=2)
        fans = next((a["nb_fan"] for a in d.get("data", []) if norm(a["name"]) == norm(band)), 0)
        post.update({"deezer_fans": fans, "deezer_id": next((a["id"] for a in d.get("data", [])
                                                            if norm(a["name"]) == norm(band)), None),
                     "deezer_datum": IDAG.isoformat()})
        return fans
    except Exception:  # noqa: BLE001
        return None
