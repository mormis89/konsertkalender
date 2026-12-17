#!/usr/bin/env python3
"""Konsertkalenderns verktyg.

Kalenderns data ligger i kalender.json (samma fält som sidan använder) och
publiceras som data.js i artefakten. Sidan (index.html) rörs inte vid en
vanlig uppdatering.

Kommandon (kör från valfri mapp):
  python3 konsert.py hamta            Hämtar Live Nation SE/DK, spelning.se, VEGA, Kafé de luxe, All Things Live och festivalernas egna line-up-sidor
  python3 konsert.py rapport          Jämför med kalendern, gallrar och skriver rapport.md + kandidater.json
  python3 konsert.py lyssnare "Band=123000" ...   Sparar lyssnarsiffror i band.json
  python3 konsert.py lagg-till K1 K5 ...          Lägger in kandidater (id ur rapporten) i kalender.json
  python3 konsert.py hoppa K2 K3 ...              Kandidater som inte ska med (visas inte igen)
  python3 konsert.py status           Uppdaterar biljettstatus (TS) för konserter som redan finns
  python3 konsert.py festivaler      Line-up och nya rock-/metalfestivaler från spelning.se
  python3 konsert.py spellistor      Färdiga Spotify-spellistor för festivalerna (via SpotAPI-data)
  python3 konsert.py berika          Topplåtar, bild och Spotify-ID för nya band (SpotAPI-data, Deezer som reserv)
  python3 konsert.py land-lyssnare   Land (Wikidata/MusicBrainz) och månadslyssnare (Music Metrics Vault)
  python3 konsert.py bygg             Skriver data.js från kalender.json och kontrollerar den
  python3 konsert.py allt             hamta + status + rapport
  python3 konsert.py auto             Allt i ett utan frågor (används av GitHub Actions)
"""
import datetime as dt
import difflib
import json
import os
import re
import subprocess
import sys
import threading
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser

MAPP = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.dirname(MAPP)  # repots rotmapp
KAL = os.path.join(DATA, "kalender.json")
BAND = os.path.join(DATA, "band.json")
KALLOR = os.path.join(DATA, "kallor.json")
KAND = os.path.join(DATA, "kandidater.json")
RAPPORT = os.path.join(DATA, "rapport.md")
DATAJS = os.path.join(DATA, "data.js")
REGLER = os.path.join(MAPP, "regler.json")
HOPPADE = os.path.join(DATA, "hoppade.json")
SPOTAPI_OGILTIGA = os.path.join(DATA, "spotapi_ogiltiga.json")  # band som SpotAPI inte kan läsa: namn -> datum
OGILTIG_OMFORSOK_DAGAR = 60  # så länge väntar vi innan ett sådant band försöks igen
BILDER = os.path.join(DATA, "bilder")
NYHETER = os.path.join(DATA, "nyheter.json")  # veckans nyheter, en post per vecka (visas under fliken Nyheter)

IDAG = dt.date.today()
MAN = ["jan", "feb", "mars", "apr", "maj", "juni", "juli", "aug", "sep", "okt", "nov", "dec"]
LANDNAMN = {"SE": "Sverige", "DK": "Danmark", "Sweden": "Sverige", "Denmark": "Danmark",
            "NO": "Norge", "Norway": "Norge", "FI": "Finland", "Germany": "Tyskland", "Switzerland": "Schweiz",
            "Netherlands": "Nederländerna", "Belgium": "Belgien", "Poland": "Polen", "United Kingdom": "England",
            "Ireland": "Irland", "France": "Frankrike", "Spain": "Spanien", "Italy": "Italien",
            "Austria": "Österrike", "Czech Republic": "Tjeckien"}
STADNAMN = {"København": "Köpenhamn", "Copenhagen": "Köpenhamn", "København K": "Köpenhamn",
            "København V": "Köpenhamn", "København N": "Köpenhamn", "København S": "Köpenhamn",
            "Gothenburg": "Göteborg", "Århus": "Aarhus", "Aarhus C": "Aarhus"}


# ---------- hjälpfunktioner ----------

def las(p, standard=None):
    if not os.path.exists(p):
        return standard
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def skriv(p, d):
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(tmp, p)


UA_BOT = "konsertkalender/1.0 (+https://github.com/mormis89/konsertkalender; privat, ickekommersiell)"
UA_HTML = "Mozilla/5.0 (compatible; konsertkalender/1.0; +https://github.com/mormis89/konsertkalender)"
VANTA = (3, 10, 30, 60)  # sekunder mellan försöken: tillfälliga fel brukar gå över inom en minut


def tillfalligt(e):
    """Sant för fel som brukar gå över av sig själva: nätverk, tidsgräns, 5xx och 'för många anrop'."""
    if isinstance(e, urllib.error.HTTPError):
        return e.code >= 500 or e.code in (403, 408, 425, 429)
    return True


DEEZER_FEL = [0]  # fel i rad från Deezer; efter några hoppar vi över Deezer resten av körningen
DEEZER_MAX_FEL = 5


SPELNING_PAUS = 1.5  # sekunder mellan anrop till spelning.se, så att vi inte får 429 (för många anrop)
SPELNING_SENAST = [0.0]


def spelning_vanta():
    """Väntar så att det blir minst SPELNING_PAUS sekunder mellan två anrop till spelning.se."""
    kvar = SPELNING_PAUS - (time.time() - SPELNING_SENAST[0])
    if kvar > 0:
        time.sleep(kvar)
    SPELNING_SENAST[0] = time.time()


def retry_after(e):
    """Sekunder enligt Retry-After-huvudet i ett 429/503-svar (högst 120 s), annars None."""
    try:
        v = e.headers.get("Retry-After") if isinstance(e, urllib.error.HTTPError) else None
        return min(120, max(0, int(v))) if v and v.strip().isdigit() else None
    except Exception:  # noqa: BLE001
        return None


def hamta_json(url, forsok=4):
    """JSON från en adress. Tillfälliga fel provas igen med allt längre väntan (3, 10, 30 s).
    Vid 429 (för många anrop) väntar vi Retry-After om sajten anger det. spelning.se får en paus mellan anropen.
    Deezer: 403 (blockerad/för många anrop) provas inte om, och efter flera fel i rad pausas Deezer."""
    deezer = "api.deezer.com" in url
    if deezer and DEEZER_FEL[0] >= DEEZER_MAX_FEL:
        raise RuntimeError(f"{url}: Deezer hoppas över (för många fel i rad)")
    req = urllib.request.Request(url, headers={"User-Agent": UA_HTML,
                                               "Accept": "application/json"})
    for n in range(forsok):
        if "spelning.se" in url:
            spelning_vanta()
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                d = json.load(r)
            if deezer:
                DEEZER_FEL[0] = 0
            return d
        except Exception as e:  # noqa: BLE001
            if deezer and isinstance(e, urllib.error.HTTPError) and e.code in (403, 429):
                DEEZER_FEL[0] += 1
                raise RuntimeError(f"{url}: {e}") from e
            if deezer and n == forsok - 1:
                DEEZER_FEL[0] += 1
            if n == forsok - 1 or not tillfalligt(e):
                raise RuntimeError(f"{url}: {e}") from e
            vanta = VANTA[n]
            if isinstance(e, urllib.error.HTTPError) and e.code == 429:
                vanta = max(vanta, retry_after(e) or 0, 20 * (n + 1))
            print(f"  nytt försök om {vanta} s ({e})", file=sys.stderr)
            time.sleep(vanta)


def norm(s):
    """Normaliserat namn för jämförelser: små bokstäver, utan accenter och skiljetecken."""
    s = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"^the\s+", "", s)
    return re.sub(r"[^a-z0-9]+", "", s)


def stad(namn):
    if not namn:
        return namn
    namn = re.sub(r"\s+[KkVvNnSsØø]$", "", namn.strip())
    return STADNAMN.get(namn, namn)


def unika(namn):
    """Tar bort dubbletter som 'Tarja' + 'Tarja Turunen'."""
    ut = []
    for n in namn:
        if not any(norm(n).startswith(norm(u)) or norm(u).startswith(norm(n)) for u in ut):
            ut.append(n)
    return ut


def huvudband(a):
    """'Judas Priest & In Flames (Göteborg Brinner)' -> 'Judas Priest'"""
    a = re.sub(r"\s*\(.*\)\s*$", "", str(a))
    return re.split(r" & | – |: | \+ ", a)[0].strip()


def svdatum(iso):
    d = dt.date.fromisoformat(iso)
    return f"{d.day} {MAN[d.month - 1]} {d.year}"


def lyssnare_tal(txt):
    """'cirka 182 000' -> 182000, 'cirka 6,4 miljoner' -> 6400000"""
    if txt is None:
        return None
    t = str(txt).lower().replace(" ", " ")
    m = re.search(r"([\d,.]+)\s*miljon", t)
    if m:
        return int(float(m.group(1).replace(",", ".")) * 1_000_000)
    m = re.search(r"(\d[\d ]*\d|\d)", t)
    return int(m.group(1).replace(" ", "")) if m else None


def lyssnare_text(n):
    if n >= 1_000_000:
        return "cirka " + f"{n / 1_000_000:.1f}".replace(".", ",").replace(",0", "") + " miljoner"
    return "cirka " + f"{round(n, -3):,}".replace(",", " ")


# ---------- källor ----------

def spelning_festival(e):
    perf = sorted(e.get("performers") or [], key=lambda p: p.get("order") or 0)
    ven = e.get("venue") or {}
    return {
        "kalla": "spelning.se", "kalla_id": e["id"], "slug": e.get("festivalSlug") or e["slug"],
        "namn": e.get("festivalName") or e["title"], "datum": e["eventDate"][:10],
        "slut": (e.get("eventEnd") or e["eventDate"])[:10],
        "band": unika([p["name"] for p in perf]),
        "spotify": {p["name"]: p.get("spotifyId") for p in perf if p.get("spotifyId")},
        "land": LANDNAMN.get(e.get("country"), e.get("country")),
        "stad": stad(ven.get("city") or (e.get("city") or {}).get("name")),
        "arena": ven.get("parentName") or ven.get("name"),
        "lat": ven.get("latitude"), "lon": ven.get("longitude"),
        "genrer": e.get("genres") or [],
        "pris": (f"från {e['priceMin']} {e.get('priceCurrency') or 'SEK'}" if e.get("priceMin") else None),
        "status": {"instock": "Till salu", "lowstock": "Få biljetter kvar",
                   "soldout": "Slutsålt"}.get(e.get("stockLevel"), "Okänd"),
        "lank": f"https://www.spelning.se/konsert/{e['slug']}",
    }


FESTIVALER_FRAN_SPELNING = []  # fylls av hamta_spelning, sparas i kallor.json
FESTIVALER_FRAN_LIVENATION = []  # festivaler som Live Nation listar som ett enda event, sparas i kallor.json


def ar_livenation_festival(namn, lineup):
    """Live Nation listar en festival som ETT event vars line-up innehåller eventets eget namn
    (t.ex. "Göteborg Brinner" med 15 band), annars ser den ut som en konsert med många band."""
    n = norm(namn)
    ord_ = re.search(r"festival|open air", namn, re.I)
    return (len(lineup) >= 8 and any(norm(b) == n for b in lineup)) or (len(lineup) >= 5 and bool(ord_))


def hamta_spelning(regler):
    ut, sedda = [], set()
    for genre in regler["spelning_genrer"]:
        offset = 0
        while True:
            q = urllib.parse.urlencode({"offset": offset, "limit": 100, "genre": genre})
            d = hamta_json(f"https://www.spelning.se/api/events?{q}")
            for e in d["events"]:
                if e["id"] in sedda:
                    continue
                if e.get("kind") == "festival":
                    sedda.add(e["id"])
                    FESTIVALER_FRAN_SPELNING.append(spelning_festival(e))
                    continue
                if e.get("kind") not in (None, "concert"):
                    continue
                sedda.add(e["id"])
                perf = e.get("performers") or []
                ven = e.get("venue") or {}
                ut.append({
                    "kalla": "spelning.se", "kalla_id": e["id"],
                    "datum": e["eventDate"][:10], "namn": e["title"],
                    "band": unika([p["name"] for p in perf]) or [e["title"]],
                    "spotify": {p["name"]: p.get("spotifyId") for p in perf if p.get("spotifyId")},
                    "land": LANDNAMN.get(e.get("country"), e.get("country")),
                    "stad": stad(ven.get("city") or (e.get("city") or {}).get("name")),
                    "arena": ven.get("name") or e["title"], "lat": ven.get("latitude"), "lon": ven.get("longitude"),
                    "genrer": e.get("genres") or [],
                    "status": {"instock": "Till salu", "lowstock": "Få biljetter kvar",
                               "soldout": "Slutsålt"}.get(e.get("stockLevel"), "Okänd"),
                    "pris": (f"{e['priceMin']} {e.get('priceCurrency') or 'SEK'}" if e.get("priceMin") else None),
                    "lank": f"https://www.spelning.se/konsert/{e['slug']}",
                })
            if not d.get("hasMore"):
                break
            offset += 100
    return ut


def spelning_biljett(url):
    """Direkt biljettlänk från en eventsida på spelning.se (ticketUrl)."""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA_HTML})
        html = None
        for n in range(2):  # ett omförsök vid 429, efter Retry-After (eller 30 s)
            spelning_vanta()
            try:
                with urllib.request.urlopen(req, timeout=30) as r:
                    html = r.read().decode("utf-8", "replace")
                break
            except urllib.error.HTTPError as e:
                if e.code != 429 or n == 1:
                    raise
                time.sleep(retry_after(e) or 30)
        if html is None:
            return None
        m = re.search(r'ticketUrl\\?"?:\\?"(https?://[^"\\]+)', html)
        return m.group(1) if m else None
    except Exception:  # noqa: BLE001
        return None


def hamta_livenation(regler):
    ut = []
    for sajt in regler["livenation"]:
        ut += hamta_livenation_sajt(sajt)
    return ut


def hamta_livenation_sajt(sajt):
    """En Live Nation-sajt (livenation.se eller livenation.dk)."""
    ut = []
    sida = 1
    while True:
        q = urllib.parse.urlencode({"culture": sajt["culture"], "genres": sajt["genre"], "page": sida})
        d = hamta_json(f"https://www.{sajt['domän']}/__api/search/events?{q}")
        docs = d.get("documents") or []
        for e in docs:
            if e.get("isDeleted"):
                continue
            lineup = e.get("lineup") or []
            ven = e.get("venue") or {}
            tickets = [t for t in (e.get("tickets") or []) if t.get("isVisible", True)]
            lank = next((t.get("ticketUrl") or t.get("url") for t in tickets
                         if t.get("ticketUrl") or t.get("url")), None)
            pris = next((f"{t['priceFrom']} {t.get('currencyCode', '')}".strip()
                         for t in tickets if t.get("priceFrom")), None)
            if ar_livenation_festival(e["name"], [p["name"] for p in lineup]):
                band = [p["name"] for p in lineup if norm(p["name"]) != norm(e["name"])]
                FESTIVALER_FRAN_LIVENATION.append({
                    "kalla": sajt["domän"], "kalla_id": e["id"], "slug": e.get("url", ""),
                    "namn": e["name"], "datum": e["eventDate"][:10], "slut": e["eventDate"][:10],
                    "band": unika(band),
                    "spotify": {p["name"]: p.get("spotifyId") for p in lineup if p.get("spotifyId")},
                    "land": LANDNAMN.get(ven.get("country"), ven.get("country")),
                    "stad": stad(ven.get("city")), "arena": ven.get("name"),
                    "lat": ven.get("latitude"), "lon": ven.get("longitude"),
                    "genrer": [g.get("key") for g in e.get("genres") or []],
                    "pris": (f"från {pris}" if pris else None),
                    "status": {1: "Till salu", 3: "Slutsålt"}.get(e.get("allTicketStatus"), "Okänd"),
                    "lank": lank or f"https://www.{sajt['domän']}{e.get('url', '')}",
                })
                continue
            ut.append({
                "kalla": sajt["domän"], "kalla_id": e["id"],
                "datum": e["eventDate"][:10], "namn": e["name"],
                "band": unika([p["name"] for p in lineup]) or [e["name"]],
                "spotify": {p["name"]: p.get("spotifyId") for p in lineup if p.get("spotifyId")},
                "land": LANDNAMN.get(ven.get("country"), ven.get("country")),
                "stad": stad(ven.get("city")),
                "arena": ven.get("name"),
                "lat": ven.get("latitude"), "lon": ven.get("longitude"),
                "genrer": [g.get("key") for g in e.get("genres") or []],
                "status": {1: "Till salu", 3: "Slutsålt"}.get(e.get("allTicketStatus"), "Okänd"),
                "pris": pris,
                "biljett": lank,
                "lank": f"https://www.{sajt['domän']}{e.get('url', '')}",
            })
        if sida * 20 >= d.get("total", 0) or not docs:
            break
        sida += 1
    return ut


def hamta_vega(regler):
    """VEGA i Köpenhamn (Store VEGA, Lille VEGA, Ideal Bar) via sajtens öppna Payload-API.

    Ger titel, datum, scen, genrer, pris och direkt Ticketmaster-länk. Bara konserter med
    någon av genrerna i regler["vega_genrer"] tas med; resten av filtreringen sker som vanligt."""
    genrer_ok = set(regler.get("vega_genrer", ["Metal", "Rock", "Punk/Hardcore"]))
    ut, sida = [], 1
    while True:
        q = urllib.parse.urlencode({"limit": 200, "page": sida, "depth": 1,
                                    "where[firstDate][greater_than]": IDAG.isoformat()})
        d = hamta_json(f"https://payload.vega.dk/api/events?{q}")
        for e in d.get("docs") or []:
            genrer = [(e.get(k) or {}).get("name") for k in ("genre", "secondaryGenre")]
            genrer = [g for g in genrer if g]
            if not genrer_ok.intersection(genrer):
                continue
            titel = re.sub(r"\s+", " ", e.get("title") or "").strip()
            if not titel:
                continue
            ven = (e.get("venue") or {}).get("name") or "VEGA"
            for dag in e.get("dates") or [{"date": e.get("firstDate")}]:
                datum = (dag.get("date") or e.get("firstDate") or "")[:10]
                if not datum or datum < IDAG.isoformat():
                    continue
                status = ((dag.get("state") or {}).get("name") or "").lower()
                ut.append({
                    "kalla": "vega.dk", "kalla_id": f"{e['id']}-{datum}",
                    "datum": datum, "namn": titel,
                    "band": unika(re.split(r"\s+\+\s+", re.sub(r"\s+-\s+(Ekstrakoncert|Udsolgt).*$", "", titel))),
                    "spotify": {},
                    "land": "Danmark", "stad": "Köpenhamn",
                    "arena": ven if "VEGA" in ven else f"{ven}, VEGA",
                    "lat": 55.6676, "lon": 12.5442,
                    "genrer": genrer,
                    "status": "Slutsålt" if "udsolgt" in status else ("Till salu" if "køb" in status else "Okänd"),
                    "pris": f"{e['price']} DKK" if e.get("price") else None,
                    "biljett": re.sub(r"[&?]_gl=.*$", "", dag.get("purchaseAtHref") or "") or None,
                    "lank": f"https://vega.dk/kalender/{e.get('slug')}" if e.get("slug") else "https://vega.dk/",
                })
        if not d.get("hasNextPage"):
            break
        sida += 1
    return ut


def hamta_kafedeluxe(regler):
    """Kafé de luxe i Växjö via sajtens JSON-flöde (Squarespace). Stand-up och liknande hoppas över."""
    import html as htmlmod
    ut, url = [], "https://www.kafedeluxe.se/kalendarium?format=json"
    for _ in range(10):
        d = hamta_json(url)
        poster = d.get("upcoming") or []
        for e in poster:
            titel = htmlmod.unescape(re.sub(r"\s+", " ", e.get("title") or "")).strip()
            tagg = " ".join((e.get("categories") or []) + (e.get("tags") or [])).lower()
            if not titel or re.search(r"stand-?up|quiz|bingo", f"{titel} {tagg}", re.I):
                continue
            datum = dt.date.fromtimestamp(e["startDate"] / 1000).isoformat()
            rent = re.sub(r"^(live|konsert)\s*:\s*", "", titel, flags=re.I)
            ut.append({
                "kalla": "kafedeluxe.se", "kalla_id": e["id"],
                "datum": datum, "namn": titel,
                "band": unika(re.split(r"\s+\+\s+", rent)),
                "spotify": {},
                "land": "Sverige", "stad": "Växjö", "arena": "Kafé de luxe",
                "lat": 56.8778, "lon": 14.8065, "genrer": [],
                "status": "Okänd", "pris": None, "biljett": None,
                "lank": "https://www.kafedeluxe.se" + e.get("fullUrl", "/kalendarium"),
            })
        nasta = (d.get("pagination") or {}).get("nextPageUrl")
        if not poster or not nasta:
            break
        url = "https://www.kafedeluxe.se" + nasta + "&format=json"
    return ut


def atl_band(titel):
    """'Sabaton &#8211; Den stora Sverigeturnén' -> 'Sabaton', 'Steve Hackett hösten 2027' -> 'Steve Hackett'."""
    import html as htmlmod
    t = re.sub(r"\s+", " ", htmlmod.unescape(titel or "")).strip()
    t = re.split(r"\s+[–—|-]\s+", t)[0]
    t = re.sub(r"\s+(på\s+)?(vår|höst|sommar|jul|klubb)turn[ée].*$", "", t, flags=re.I)
    t = re.sub(r"\s+(våren|hösten|sommaren)\s+\d{4}$", "", t, flags=re.I)
    return t.strip(" ,;:")


def hamta_allthingslive(regler):
    """All Things Live Sweden via sajtens öppna WordPress-API (atl/v2/events), 100 per sida, ca 5 anrop.

    Bara konserter (inte humor, teater, festivaldagar som saknar exakt speldag). Ger biljettstatus
    (slutsålt, få kvar) och direkt biljettlänk. Genrer saknas i källan."""
    ut = []
    for sida in range(1, 21):
        d = hamta_json(f"https://allthingslive.se/wp-json/atl/v2/events?per_page=100&page={sida}")
        for e in d:
            typer = {t.get("slug") for t in e.get("types") or []}
            ven = e.get("venue") or {}
            if "concert" not in typer or not ven.get("city") or not e.get("date_start"):
                continue
            if re.search(r"speldag|speldatum", e.get("custom_info") or "", re.I):
                continue  # festivalspelning utan fast dag
            ort, _, land = ven["city"].partition(",")
            band = atl_band(e.get("title"))
            if not band:
                continue
            bilj = (e.get("ticket_url") or "").strip()
            ut.append({
                "kalla": "allthingslive.se", "kalla_id": e["id"],
                "datum": e["date_start"][:10], "namn": band,
                "band": [band], "spotify": {},
                "land": land.strip() or "Sverige", "stad": stad(ort.strip()),
                "arena": ven.get("name") or ort.strip(), "lat": None, "lon": None, "genrer": [],
                "status": {"sold_out": "Slutsålt", "few_left": "Få biljetter kvar",
                           "on_sale": "Till salu"}.get((e.get("status") or {}).get("value"), "Okänd"),
                "pris": None,
                "biljett": bilj if bilj.startswith("http") else None,
                "lank": e.get("link") or "https://allthingslive.se/",
            })
        if len(d) < 100:
            break
    return ut

# ---------- festivalernas egna sajter ----------

FESTIVAL_UA = UA_HTML
FESTIVAL_MIN_BAND = 10   # färre namn än så från en sajt räknas som ett fel (sidan har ändrats)
FESTIVAL_MIN_TRAFF = 0.4  # minst så stor andel av banden vi redan har måste finnas i sajtens lista


class _ElementText(HTMLParser):
    """Samlar texten i element med en viss tagg, (del av) klassnamn och, om det anges, en förälder med viss klass."""

    def __init__(self, tagg, klass, inom):
        super().__init__(convert_charrefs=True)
        self.tagg, self.klass, self.inom = tagg, klass, inom
        self.stack, self.ut = [], []

    def handle_starttag(self, tag, attrs):
        if tag in ("br", "img", "meta", "link", "input", "hr", "source", "path"):
            return
        self.stack.append((tag, dict(attrs).get("class") or "", []))

    def handle_data(self, d):
        for _, _, buf in self.stack:
            buf.append(d)

    def handle_endtag(self, tag):
        while self.stack:
            t, k, buf = self.stack.pop()
            if t == tag:
                if t == self.tagg and self.klass in k and (
                        not self.inom or any(self.inom in kk for _, kk, _ in self.stack)):
                    self.ut.append("".join(buf))
                return


def festival_hamta_text(url):
    req = urllib.request.Request(url, headers={"User-Agent": FESTIVAL_UA, "Accept": "text/html,application/json",
                                               "Accept-Language": "en,sv;q=0.8"})
    for n in range(3):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read().decode("utf-8", "ignore")
        except Exception as e:  # noqa: BLE001
            if n == 2 or not tillfalligt(e):
                raise RuntimeError(f"{url}: {e}") from e
            time.sleep(VANTA[n])


def liknar(n, kanda):
    """Sant om det normaliserade namnet n är samma band som något i kanda (även med ett stavfel)."""
    return any(n == k or (len(n) > 6 and difflib.SequenceMatcher(None, n, k).ratio() >= 0.9) for k in kanda)


def festival_rensa(namn, kanoniska):
    """Städar ett bandnamn från en festivalsajt. VERSALER blir som bandet redan stavas i kalendern, annars
    Inledande Versal (förkortningar utan vokaler, som NOFX, behåller versalerna)."""
    n = re.sub(r"\s+", " ", namn.replace("\xa0", " ")).strip(" \t\n-–—•*")
    if (not n or len(n) > 60 or norm(n) in ("tba", "tbc", "more", "") or re.search(r"https?:|@", n)
            or re.search(r"tribute|celebrating the|\bplays\b|\bperforms\b", n, re.I)):
        return None
    if n.upper() == n and re.search(r"[A-ZÅÄÖ]", n):
        k = kanoniska.get(norm(n))
        if k:
            return k
        n = " ".join(w if (len(w) <= 4 and not re.search(r"[AEIOUYÅÄÖ]", w)) or re.search(r"[\d./&]", w) else w.capitalize()
                     for w in n.split(" "))
    return n


def festival_namn_fran_sajt(k):
    """Lista med bandnamn (råa) för en festivalsajt enligt dess konfiguration i regler.json."""
    text = festival_hamta_text(k["url"])
    typ = k.get("typ", "element")
    if typ == "wacken":  # öppen JSON-lista med dagens line-up (tidsstämplarna i filen är opålitliga, så ingen årsfiltrering)
        return [a["artist"]["title"] for a in json.loads(text)]
    if typ == "regex":
        import html as htmlmod
        return [htmlmod.unescape(m) for m in re.findall(k["monster"], text)]
    ut = []
    for sel in k["val"] if isinstance(k["val"], list) else [k["val"]]:
        p = _ElementText(sel["tagg"], sel.get("klass", ""), sel.get("inom"))
        p.feed(text)
        ut += p.ut
    return ut


def hamta_festivalsajter(regler, kal):
    """Hämtar line-up direkt från festivalernas egna sajter (regler.json: festivalsajter). Varje sajt hämtas
    för sig. En sajt som svarar fel, ger för få namn eller en lista som inte liknar den vi har hoppas över
    och rapporteras, så att kalendern behåller det som redan finns. Ger (resultat, fel)."""
    from concurrent.futures import ThreadPoolExecutor
    kanoniska = {}
    for c in kal.get("C", []):
        kanoniska.setdefault(norm(c["a"]), c["a"])
    for f in kal.get("F", []):
        for b in f["b"]:
            kanoniska.setdefault(norm(b), b)

    def en(k):
        try:
            rå = festival_namn_fran_sajt(k)
            namn = unika([n for n in (festival_rensa(x, kanoniska) for x in rå) if n])
            f = next((x for x in kal["F"] if norm(x["n"]) == norm(k["festival"])), None) or festival_match(kal, k["festival"])
            if not f:
                return k["festival"], None, f"{k['festival']}: finns inte i kalendern"
            if len(namn) < k.get("min", FESTIVAL_MIN_BAND):
                return k["festival"], None, f"{k['festival']}: bara {len(namn)} namn på {k['url']} (har sidan ändrats?)"
            fa = {norm(b) for b in f["b"]}
            if len(fa) >= 10:
                traff = len(fa & {norm(n) for n in namn}) / len(fa)
                if traff < FESTIVAL_MIN_TRAFF:
                    return k["festival"], None, (f"{k['festival']}: listan på {k['url']} liknar inte den vi har "
                                                 f"({traff:.0%} träff), hoppar över")
            return k["festival"], namn, None
        except Exception as e:  # noqa: BLE001
            return k["festival"], None, f"{k['festival']}: {e}"

    with ThreadPoolExecutor(max_workers=6) as ex:
        svar = list(ex.map(en, regler.get("festivalsajter", [])))
    return ([{"festival": n, "band": b} for n, b, _ in svar if b], [fel for _, b, fel in svar if fel])



def tickster_status(url):
    """Biljettstatus från Tickster-sidan (secure.tickster.com/<kod>).

    Sidan kräver en sessionscookie: första anropet sätter den, det andra hämtar produktlistan.
    Ger "Slutsålt" när alla biljettsorter är slutsålda, "Få biljetter kvar" när Tickster
    skriver det, annars None."""
    import http.cookiejar
    m = re.search(r"tickster\.com/(?:[a-z]{2}/)?([a-z0-9]{10,})", url or "")
    if not m:
        return None
    kod = m.group(1)
    oppnare = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    oppnare.addheaders = [("User-Agent", UA_HTML), ("Accept-Language", "sv-SE")]
    try:
        oppnare.open(f"https://secure.tickster.com/{kod}", timeout=30).read()
        html = oppnare.open(f"https://secure.tickster.com/sv/{kod}/products", timeout=30).read().decode("utf-8", "replace")
    except Exception:  # noqa: BLE001
        return None
    sorter = len(re.findall(r'id="quantity\d+"', html))
    etiketter = [re.sub(r"\s+", " ", t).strip().lower()
                 for t in re.findall(r'c-pill[^"]*"[^>]*>\s*<span>([^<]+)</span>', html)]
    if sorter and sum("slutsål" in t for t in etiketter) >= sorter:
        return "Slutsålt"
    if any(re.search(r"få (biljetter )?kvar|fåtal|nästan slutsål", t) for t in etiketter):
        return "Få biljetter kvar"
    return None


def geokoda_stader(kal, max_antal=25):
    """Koordinater (CO) för konserternas orter som saknar dem, via OpenStreetMap (Nominatim).

    Används av sajtens Nära mig-filter. Högst en fråga per sekund enligt Nominatims regler."""
    saknas = sorted({c["c"] for c in kal["C"] if c["c"] not in kal["CO"]
                     and not re.search(r"flera|se orten|från ", c["c"], re.I)})
    for stad in saknas[:max_antal]:
        land = next((c["co"] for c in kal["C"] if c["c"] == stad), "")
        kod = next((k.lower() for k, v in ISOLAND.items() if v == land), "")
        q = urllib.parse.urlencode({"q": stad, "format": "json", "limit": 1, "countrycodes": kod})
        try:
            svar = hamta_json(f"https://nominatim.openstreetmap.org/search?{q}", forsok=1)
        except Exception:  # noqa: BLE001
            svar = []
        if svar:
            kal["CO"][stad] = [round(float(svar[0]["lat"]), 2), round(float(svar[0]["lon"]), 2)]
            print(f"Koordinater för {stad}: {kal['CO'][stad]}")
        time.sleep(1.1)


# ---------- kommandon ----------

KALLNAMN = {"livenation.se": "Live Nation SE", "livenation.dk": "Live Nation DK", "livenation.no": "Live Nation NO",
            "livenation.fi": "Live Nation FI", "livenation.de": "Live Nation DE", "livenation.nl": "Live Nation NL",
            "livenation.be": "Live Nation BE", "livenation.pl": "Live Nation PL", "livenation.co.uk": "Live Nation UK",
            "livenation.fr": "Live Nation FR", "livenation.es": "Live Nation ES", "livenation.it": "Live Nation IT",
            "livenation.at": "Live Nation AT", "livenation.cz": "Live Nation CZ", "spelning.se": "spelning.se",
            "vega.dk": "VEGA", "kafedeluxe.se": "Kafé de luxe", "allthingslive.se": "All Things Live"}
OMFORSOK_KALLA = 60  # sekunder innan en källa som fallerat helt provas en gång till


def kallor_att_hamta(regler):
    """(namn, funktion) för varje källa. Live Nation SE och DK hämtas var för sig,
    så att ett fel på den ena inte tar bort den andra."""
    doman = list(dict.fromkeys(s["domän"] for s in regler["livenation"]))
    ut = [(KALLNAMN.get(d, d), lambda r, d=d: [e for s in r["livenation"] if s["domän"] == d
                                                for e in hamta_livenation_sajt(s)])
          for d in doman]
    return ut + [("spelning.se", hamta_spelning), ("VEGA", hamta_vega), ("Kafé de luxe", hamta_kafedeluxe),
                 ("All Things Live", hamta_allthingslive)]


def cmd_hamta(_args):
    regler = las(REGLER)
    alla, fel, antal = [], [], {}

    def hamta_kalla(kalla):
        namn, f = kalla
        for forsok in (1, 2):
            fest_fore = len(FESTIVALER_FRAN_SPELNING)  # bara spelning.se lägger till här
            try:
                return namn, f(regler), None
            except Exception as e:  # noqa: BLE001
                del FESTIVALER_FRAN_SPELNING[fest_fore:]  # inga halva listor från ett avbrutet försök
                if forsok == 1:
                    print(f"{namn} svarade inte ({e}). Provar igen om {OMFORSOK_KALLA} s.", file=sys.stderr)
                    time.sleep(OMFORSOK_KALLA)
                    continue
                print(f"FEL {namn}: {e}", file=sys.stderr)
                return namn, None, e

    from concurrent.futures import ThreadPoolExecutor
    kallor = kallor_att_hamta(regler)
    with ThreadPoolExecutor(max_workers=len(kallor)) as ex:  # olika sajter, så de kan hämtas samtidigt
        resultat = list(ex.map(hamta_kalla, kallor))
    for namn, r, e in resultat:
        if e is not None:
            fel.append(f"{namn}: {e}")
        if r is None:
            antal[namn] = None
            continue
        print(f"{namn}: {len(r)} evenemang")
        antal[namn] = len(r)
        if not r:
            fel.append(f"{namn}: 0 evenemang (har sidan ändrats?)")
        alla += r
    print(f"Festivaler från spelning.se: {len(FESTIVALER_FRAN_SPELNING)}")
    try:
        sajter, sajt_fel = hamta_festivalsajter(regler, las(KAL))
    except Exception as e:  # noqa: BLE001
        sajter, sajt_fel = [], [f"Festivalsajterna: {e}"]
    print(f"Festivalernas egna sajter: {len(sajter)} av {len(regler.get('festivalsajter', []))} lästes"
          + "".join(f"\n  FEL {x}" for x in sajt_fel), file=sys.stderr if sajt_fel else sys.stdout)
    antal["Festivalsajter"] = len(sajter)
    skriv(KALLOR, {"hamtad": dt.datetime.now().isoformat(timespec="minutes"), "fel": fel, "evenemang": alla,
                   "festivaler": FESTIVALER_FRAN_SPELNING + list({f["kalla_id"]: f for f in FESTIVALER_FRAN_LIVENATION}.values()),
                   "festivalsajter": sajter, "fest_fel": sajt_fel,
                   "antal": antal})
    spara_halsa(antal)


KALLHALSA = os.path.join(DATA, "kallhalsa.json")


def spara_halsa(antal):
    """Antal evenemang per källa för de senaste körningarna (kallhalsa.json), så att en källa
    som plötsligt ger mycket färre syns i nyhetsbrevet."""
    h = las(KALLHALSA, [])
    h.append({"datum": dt.datetime.now().isoformat(timespec="minutes"), "antal": antal})
    skriv(KALLHALSA, h[-20:])


def halsorad():
    """[(källa, antal, varning)] för den senaste hämtningen. Varning när källan inte gick att läsa,
    gav 0, eller gav under hälften av medianen för de tidigare körningarna."""
    h = las(KALLHALSA, [])
    if not h:
        return []
    nu, tidigare = h[-1]["antal"], h[:-1][-10:]
    ut = []
    for namn, n in nu.items():
        hist = sorted(x["antal"][namn] for x in tidigare if x["antal"].get(namn))
        median = hist[len(hist) // 2] if hist else None
        if n is None:
            varning = "gick inte att läsa"
        elif n == 0:
            varning = "gav inga evenemang"
        elif median and median >= 10 and n < median / 2:
            varning = f"ovanligt få (brukar vara cirka {median})"
        else:
            varning = None
        ut.append((namn, n, varning))
    return ut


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


def slå_upp(db, band):
    if band in db:
        return db[band]
    n = norm(band)
    for k, v in db.items():
        if norm(k) == n:
            return v
    return None


def nyckel(band, datum):
    return norm(huvudband(band)) + "|" + datum


def bandnyckel(namn):
    """Striktare än norm för jämförelse mellan källor: '&' och 'and' räknas som samma sak."""
    namn = re.sub(r"\s*\(.*\)\s*$", "", str(namn))
    return norm(re.sub(r"\s*&\s*|\s+and\s+|\s+och\s+", " ", namn, flags=re.I))


def samma_band(a, b):
    """Sant om två bandnamn är samma huvudakt, även med tillägg som 'featuring ...' eller 'with ...'
    ('Slash' = 'SLASH featuring Myles Kennedy', 'Uncle Acid & The Deadbeats' = 'Uncle Acid and The Deadbeats')."""
    if norm(huvudband(a)) and norm(huvudband(a)) == norm(huvudband(b)):
        return True
    x, y = bandnyckel(a), bandnyckel(b)
    if not x or not y:
        return False
    if x == y:
        return True
    kort, lang = sorted((x, y), key=len)
    return len(kort) >= 4 and lang.startswith(kort) and re.match(
        r"(featuring|feat|ft|with|med|plus|support|special|live|tour|\d{4})", lang[len(kort):]) is not None


KALLRANG = {"livenation.se": 0, "livenation.dk": 0, "livenation.no": 0, "livenation.fi": 0, "livenation.de": 0,
            "livenation.nl": 0, "livenation.be": 0, "livenation.pl": 0, "livenation.co.uk": 0, "livenation.fr": 0,
            "livenation.es": 0, "livenation.it": 0, "livenation.at": 0, "livenation.cz": 0, "vega.dk": 1, "kafedeluxe.se": 2, "allthingslive.se": 2,
            "spelning.se": 3}
STATUSRANG = {"Slutsålt": 0, "Få biljetter kvar": 1, "Till salu": 2, "Okänd": 3}


def basta_biljett(grupp):
    """Bästa biljettlänken i en grupp av samma konsert: en direktlänk till biljettsäljaren
    (Live Nation/Ticketmaster först), annars None så att arrangörens sida används."""
    for e in sorted(grupp, key=lambda e: KALLRANG.get(e["kalla"], 9)):
        b = e.get("biljett")
        if b and not ar_sammanstallning(b):
            return b
    return None


def sla_ihop(evenemang):
    """Slår ihop samma konsert från flera källor (samma dag, samma stad, samma huvudband).
    Posten från den bästa källan behålls (Live Nation, VEGA, Kafé de luxe, spelning.se),
    kompletterad med de andras genrer, Spotify-ID, pris, koordinater och känd biljettstatus.
    Bästa biljettlänken väljs bland alla källorna. 'kallor' listar var konserten hittades."""
    per_dag, sedda = {}, set()
    for e in sorted(evenemang, key=lambda e: KALLRANG.get(e["kalla"], 9)):
        if (e["kalla"], e["kalla_id"]) in sedda:  # samma post under två genrer på Live Nation
            continue
        sedda.add((e["kalla"], e["kalla_id"]))
        lista = per_dag.setdefault((e["datum"], norm(e.get("stad"))), [])
        for g in lista:
            if g[0]["kalla"] != e["kalla"] and samma_band(g[0]["band"][0], e["band"][0]):
                g.append(e)
                break
        else:
            lista.append([e])
    ut = []
    for lista in per_dag.values():
        for g in lista:
            if len(g) == 1:
                ut.append({**g[0], "kallor": [g[0]["kalla"]]})
                continue
            bas = dict(g[0])
            bas["kallor"] = sorted({e["kalla"] for e in g}, key=lambda k: KALLRANG.get(k, 9))
            bas["genrer"] = sorted({x for e in g for x in e.get("genrer") or [] if x})
            bas["spotify"] = {k: v for e in reversed(g) for k, v in (e.get("spotify") or {}).items()}
            bas["status"] = min((e["status"] for e in g), key=lambda x: STATUSRANG.get(x, 3))
            for falt in ("pris", "lat", "lon"):
                if bas.get(falt) is None:
                    bas[falt] = next((e[falt] for e in g if e.get(falt) is not None), None)
            bas["biljett"] = basta_biljett(g)
            # kortaste namnet på huvudbandet ('Slash' i stället för 'SLASH featuring Myles Kennedy ...'),
            # de andra sparas så att lyssnarsiffran hittas oavsett stavning
            namn = list(dict.fromkeys(e["band"][0] for e in g))
            stod = unika([b for e in g for b in e["band"][1:]])
            bas["band"] = [min(namn, key=len)] + [b for b in stod if not samma_band(b, min(namn, key=len))]
            bas["namnvarianter"] = namn
            ut.append(bas)
    return ut


def spotify_lyssnare_kandidat(db, hb, e):
    """Månadslyssnare på Spotify för ett nytt band, från SpotAPI-jobbets sökning (spotapi.json, "sok").
    Sparas i band.json. Ger None om SpotAPI saknades eller bandet inte hittades; då tar Deezer över."""
    sok = spotapi().get("sok") or {}
    for v in [hb] + list(e.get("namnvarianter") or []):
        sid = sok.get(v)
        sp = spotapi_band(sid)
        if sp and sp.get("lyssnare"):
            db.setdefault(hb, {}).setdefault("spotify", sid)
            return band_lyssnare(db, hb, sid)[0]
    return None


def cmd_rapport(args):
    """Rapport och kandidater. Med "--samla" skrivs inget; i stället ges mängden band som behöver en
    lyssnarsiffra (används av spotapi_hamta.py, så att nya band kan kontrolleras mot Spotify)."""
    samla = set() if "--samla" in (args or []) else None
    regler = las(REGLER)
    kal = las(KAL)
    db = band_db()
    k = las(KALLOR)
    if not k:
        sys.exit("Kör 'hamta' först.")
    i_kalendern = {nyckel(c["a"], c["i"]) for c in kal["C"]}
    # även support-band räknas, så att en förbandsspelning inte blir en dubblett
    for c in kal["C"]:
        for s in re.split(r"\s*,\s*", c.get("s", "")):
            if s:
                i_kalendern.add(nyckel(s, c["i"]))
    i_kalendern_band = {norm(c["a"]) for c in kal["C"]}
    bort = {norm(x) for x in regler["uteslut_band"]}
    hoppade = set(las(HOPPADE, []))
    alltid = [norm(x) for x in regler["alltid_med_arena"]]
    fran, till = regler["fran"], regler["till"]
    gräns, lag, hog = regler["lyssnargrans"], regler["lyssnare_min"], regler["lyssnare_markera_under"]

    # samma konsert från flera källor slås ihop (Live Nation vinner, bästa biljettlänken behålls)
    grupper, sammanslagna = {}, 0
    for e in sla_ihop(x for x in k["evenemang"]
                      if x["land"] in regler["lander"] and fran <= x["datum"] <= till):
        sammanslagna += len(e["kallor"]) - 1
        nk = nyckel(e["band"][0], e["datum"])
        if nk not in grupper or KALLRANG.get(e["kalla"], 9) < KALLRANG.get(grupper[nk]["kalla"], 9):
            grupper[nk] = e
    kal_per_dag = {}
    for c in kal["C"]:
        kal_per_dag.setdefault(c["i"], []).append(c)

    kand, saknar, under, dubbletter, smaband = [], {}, 0, 0, 0
    for key, e in sorted(grupper.items(), key=lambda kv: kv[1]["datum"]):
        if key in i_kalendern or any(samma_band(c["a"], e["band"][0]) and norm(stad(c["c"])) == norm(e["stad"])
                                     for c in kal_per_dag.get(e["datum"], [])):
            dubbletter += 1
            continue
        if key in hoppade:
            continue
        hb = e["band"][0]
        if any(norm(v) in bort for v in e.get("namnvarianter") or [hb]):
            continue
        genrer = " ".join(e["genrer"]).lower()
        if ar_icke_rock((slå_upp(db, hb) or {}).get("genre"), regler) and norm(hb) not in favoriter():
            continue  # genredatan säger pop/hiphop/folk m.m. (t.ex. Role Model)
        if not genrer and any(norm(v) in i_kalendern_band for v in e.get("namnvarianter") or [hb]):
            genrer = "rock"  # källan saknar genrer (All Things Live, Kafé de luxe), men bandet finns redan
        if not any(g in genrer for g in regler["genre_ord"]):
            continue
        # pop med lite rock (James Blunt, Westlife) bort, om inget hårdare finns med
        hard = any(g in genrer for g in regler["hard_genre_ord"])
        if not hard and (re.search(r"\bpop\b", genrer) or any(g in genrer for g in regler["mjuka_genre_ord"])):
            continue
        arena_ok = any(a in norm(e["arena"]) for a in alltid)
        info = next((i for v in [hb] + (e.get("namnvarianter") or []) if (i := slå_upp(db, v))
                     and i.get("lyssnare") is not None), None) or slå_upp(db, hb) or {}
        n = info.get("lyssnare")
        if n is None and not arena_ok:
            if samla is not None:  # samlingsläge (spotapi-jobbet): vilka band behöver en lyssnarsiffra?
                samla.add(hb)
                continue
            n = spotify_lyssnare_kandidat(db, hb, e)  # Spotify först (via SpotAPI-jobbet), Deezer är reserv
        if n is None and not arena_ok:
            fans = deezer_fans(db, hb)
            if fans is not None and fans < regler["deezer_fans_under_bort"]:
                smaband += 1
                continue
            if fans is not None and fans >= regler["deezer_fans_over_med"]:
                kand.append({**e, "lyssnare": None, "deezer_fans": fans, "under_grans": False,
                             "arena_undantag": False})
                continue
            if fans:  # gränsfall: med, enligt Tim (16 dec)
                kand.append({**e, "lyssnare": None, "deezer_fans": fans, "under_grans": False,
                             "arena_undantag": False, "gransfall": True})
                continue
            saknar.setdefault(hb, []).append(f"{e['datum']}, finns inte på Deezer")
            continue
        if not arena_ok and n < lag:
            under += 1
            continue
        kand.append({**e, "lyssnare": n, "under_grans": (n is not None and n < hog),
                     "arena_undantag": arena_ok})
    if samla is not None:
        return samla
    skriv(BAND, db)
    kand.sort(key=lambda c: c["datum"])
    for i, c in enumerate(kand, 1):
        c["id"] = f"K{i}"
    skriv(KAND, kand)

    rader = [f"# Konsertrapport {IDAG.isoformat()}", "",
             f"Källor hämtade {k['hamtad']}. {len(grupper)} rock/metal-evenemang i {', '.join(regler['lander'])} "
             f"{fran}–{till}. {sammanslagna} dubbletter mellan källor slogs ihop, {dubbletter} finns redan i kalendern, {under} är under {lag:,} lyssnare och {smaband} är små band enligt Spotify eller Deezer.".replace(f"{lag:,}", f"{lag:,}".replace(",", " ")), ""]
    if k["fel"]:
        rader += ["**Fel vid hämtning:** " + "; ".join(k["fel"]), ""]
    rader += [f"## Nya konserter som klarar gränsen ({len(kand)})", "",
              "| id | datum | band | stad | arena | lyssnare | status | källa |", "|---|---|---|---|---|---|---|---|"]
    for c in kand:
        if c["arena_undantag"] and c["lyssnare"] is None:
            ly = "undantag (arena)"
        elif c["lyssnare"] is None:
            ly = (f"? (Deezer {c['deezer_fans']:,} fans)".replace(",", " ")
                  + (" gränsfall" if c.get("gransfall") else ""))
        else:
            ly = f"{c['lyssnare']:,}".replace(",", " ") + (" *" if c["under_grans"] else "")
        rader.append(f"| {c['id']} | {c['datum']} | {', '.join(c['band'][:3])} | {c['stad']} | {c['arena']} | "
                     f"{ly} | {c['status']} | {' + '.join(c.get('kallor') or [c['kalla']])} |")
    rader += ["", "\\* under 120 000: skriv ut siffran på kortet.", "",
              f"## Band som saknar lyssnarsiffra ({len(saknar)})", "",
              "Banden hittades varken på Spotify eller Deezer. Ta med dem som verkar vara rock eller metal.", ""]
    rader += [f"- {b} ({', '.join(d)})" for b, d in sorted(saknar.items())]
    with open(RAPPORT, "w", encoding="utf-8") as f:
        f.write("\n".join(rader) + "\n")
    print("\n".join(rader[:6]))
    print(f"Rapport: {RAPPORT}")


def cmd_lyssnare(args):
    db = band_db()
    for a in args:
        b, _, n = a.rpartition("=")
        n = int(re.sub(r"\D", "", n))
        db.setdefault(b.strip(), {}).update({"lyssnare": n, "datum": IDAG.isoformat(), "kalla": "streamclout"})
    skriv(BAND, db)
    print(f"Sparade {len(args)} band.")


def kanon(kal, namn):
    """Använd kalenderns stavning om bandet redan finns ('KALEO' -> 'Kaleo')."""
    n = norm(namn)
    for falt in ("SID", "LS", "TT", "IB"):
        for k in kal[falt]:
            if norm(k) == n:
                return k
    return namn


def cmd_lagg_till(args):
    kal, kand, db = las(KAL), {c["id"]: c for c in las(KAND, [])}, band_db()
    regler = las(REGLER)
    lagda, saknas = [], []
    for kid in args:
        c = kand.get(kid)
        if not c:
            print(f"Okänt id: {kid}", file=sys.stderr)
            continue
        hb = kanon(kal, c["band"][0])
        if not c.get("biljett") and c["kalla"] == "spelning.se":
            c["biljett"] = spelning_biljett(c["lank"])
        post = {"ad": IDAG.isoformat(), "a": hb, "co": c["land"], "c": c["stad"], "v": c["arena"],
                "d": svdatum(c["datum"]), "i": c["datum"], "u": c.get("biljett") or c["lank"]}
        if len(c["band"]) > 1:
            post["s"] = ", ".join(kanon(kal, b) for b in c["band"][1:])
        kal["C"].append(post)
        info = slå_upp(db, hb) or {}
        sid = c["spotify"].get(hb) or info.get("spotify")
        if sid:
            kal["SID"].setdefault(hb, sid)
        for s, sid in c["spotify"].items():
            kal["SID"].setdefault(kanon(kal, s), sid)
        if c["lyssnare"]:
            kal["LS"].setdefault(hb, lyssnare_text(c["lyssnare"]))
        if info.get("genre"):
            kal["GN"].setdefault(hb, info["genre"])
        if c["status"] in ("Slutsålt", "Få biljetter kvar"):
            kal["TS"][f"{hb}|{c['datum']}"] = c["status"]
        if c["stad"] not in kal["CO"] and c.get("lat"):
            kal["CO"][c["stad"]] = [round(c["lat"], 2), round(c["lon"], 2)]
        lagda.append(f"{hb} {c['datum']} {c['stad']}")
        if hb not in kal["TT"] or hb not in kal["IB"]:
            saknas.append(hb)
    kal["C"].sort(key=lambda x: x["i"])
    skriv(KAL, kal)
    print("Inlagda:\n  " + "\n  ".join(lagda))
    if saknas:
        print("Topplåtar (TT) eller bild (IB) saknas för: " + ", ".join(sorted(set(saknas))))
    _ = regler


SAMMANSTALLNING = ("songkick.com", "hurbra.se", "eventworld.com", "concerts50", "mynewsdesk", "allthingslive")
# Länkar som bara pekar på en översiktssida (ingen enskild konsert) räknas också som sammanställning
OVERSIKTSLANKAR = (re.compile(r"ticketsweden\.se/evenemang/ar/\d{4}/?$"),
                   re.compile(r"ticketsweden\.se/?$"), re.compile(r"axs\.com/se/?$"))


def ar_sammanstallning(url):
    """True om länken är en aggregator eller en generell översiktssida, inte säljarens egen eventsida."""
    return bool(url) and (any(x in url for x in SAMMANSTALLNING) or any(r.search(url) for r in OVERSIKTSLANKAR))


def cmd_hoppa(args):
    """Kandidater som inte ska med. De visas inte i kommande rapporter."""
    kand = {c["id"]: c for c in las(KAND, [])}
    h = las(HOPPADE, [])
    for kid in args:
        if kid in kand:
            h.append(nyckel(kand[kid]["band"][0], kand[kid]["datum"]))
    skriv(HOPPADE, sorted(set(h)))
    print(f"Hoppar över {len(args)} kandidater framöver.")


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


def musicbrainz(url):
    """MusicBrainz tillåter ett anrop per sekund och kräver en egen User-Agent."""
    with MB_LAS:  # ett anrop per sekund totalt, även när flera trådar frågar
        vanta = 1.1 - (time.time() - MB_SENAST[0])
        if vanta > 0:
            time.sleep(vanta)
        MB_SENAST[0] = time.time()
    req = urllib.request.Request(url, headers={"User-Agent": UA_BOT,
                                               "Accept": "application/json"})
    for n in range(4):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code not in (429, 503) or n == 3:
                raise
        except (ConnectionError, TimeoutError, urllib.error.URLError):
            if n == 3:
                raise
        time.sleep(5 * (n + 1))  # MusicBrainz säger 503 när den har för mycket att göra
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
            a = musicbrainz(f"https://musicbrainz.org/ws/2/artist/{mbid}?inc=url-rels&fmt=json")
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


ISOLAND = {"SE": "Sverige", "NO": "Norge", "DK": "Danmark", "FI": "Finland", "IS": "Island", "DE": "Tyskland",
           "GB": "Storbritannien", "US": "USA", "CA": "Kanada", "FR": "Frankrike", "IT": "Italien", "ES": "Spanien",
           "PT": "Portugal", "NL": "Nederländerna", "BE": "Belgien", "CH": "Schweiz", "AT": "Österrike",
           "PL": "Polen", "CZ": "Tjeckien", "GR": "Grekland", "IE": "Irland", "AU": "Australien", "NZ": "Nya Zeeland",
           "JP": "Japan", "BR": "Brasilien", "MX": "Mexiko", "EE": "Estland", "LV": "Lettland", "LT": "Litauen",
           "HU": "Ungern", "RO": "Rumänien", "UA": "Ukraina", "RU": "Ryssland", "IL": "Israel", "ZA": "Sydafrika",
           "AR": "Argentina", "CL": "Chile", "FO": "Färöarna", "SK": "Slovakien", "SI": "Slovenien",
           "HR": "Kroatien", "RS": "Serbien", "BG": "Bulgarien", "TR": "Turkiet", "CN": "Kina", "KR": "Sydkorea",
           "IN": "Indien", "CO": "Colombia", "PE": "Peru", "BY": "Belarus", "LU": "Luxemburg",
           "XW": "Flera länder", "XE": "Europa"}

FORSOK_IGEN_DAGAR = 30  # band utan land eller lyssnare provas igen efter så här många dagar
LYSSNARE_MAX_ALDER = 30  # dagar innan en lyssnarsiffra hämtas på nytt
LYSSNARE_MAX_PER_KORNING = 60  # snällt mot källorna; resten tas nästa körning


def gammal(datum, dagar):
    return not datum or datum < (IDAG - dt.timedelta(days=dagar)).isoformat()


def wikidata_land(sids):
    """Land och Wikidata-id för många Spotify-ID i ett enda anrop till Wikidatas SPARQL-tjänst
    (fri data, CC0). Ursprungsland (P495) går före bildad i (P740) och medborgarskap (P27, soloartister).
    Ger {spotify_id: {"land": "Sverige", "qid": "Q..."}} eller {} om tjänsten inte svarar."""
    sids = [s for s in sids if s and re.fullmatch(r"[0-9A-Za-z]{22}", s)]
    if not sids:
        return {}
    q = ("SELECT ?sid ?item ?c495 ?c740 ?c27 WHERE { VALUES ?sid { " + " ".join(f'"{s}"' for s in sids) + " }"
         " ?item wdt:P1902 ?sid ."
         " OPTIONAL { ?item wdt:P495 ?x . ?x wdt:P297 ?c495 }"
         " OPTIONAL { ?item wdt:P740 ?z . ?z wdt:P17 ?zc . ?zc wdt:P297 ?c740 }"
         " OPTIONAL { ?item wdt:P27 ?y . ?y wdt:P297 ?c27 } }")
    req = urllib.request.Request("https://query.wikidata.org/sparql",
                                 data=urllib.parse.urlencode({"query": q, "format": "json"}).encode(),
                                 headers={"User-Agent": UA_BOT, "Accept": "application/sparql-results+json"})
    for n in range(3):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                rader = json.load(r)["results"]["bindings"]
            break
        except Exception as e:  # noqa: BLE001
            print(f"Wikidata svarade inte ({e})", file=sys.stderr)
            time.sleep(30 * (n + 1))
    else:
        return {}
    koder = {}
    for b in rader:
        v = {k: x["value"].rsplit("/", 1)[-1] for k, x in b.items()}
        post = koder.setdefault(v["sid"], {"qid": v["item"], "c495": set(), "c740": set(), "c27": set()})
        for k in ("c495", "c740", "c27"):
            if v.get(k):
                post[k].add(v[k])
    ut = {}
    for sid, p in koder.items():
        # Ett entydigt land, i första hand ursprungsland. Flera länder (som Kalandra NO/SE) ger inget.
        kod = next((min(p[k]) for k in ("c495", "c740", "c27") if len(p[k]) == 1), None)
        ut[sid] = {"qid": p["qid"], "land": ISOLAND.get(kod, kod) if kod else None}
    return ut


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
    1. Wikidata via Spotify-ID (wd, från wikidata_land), 2. MusicBrainz via Spotify-länk,
    3. MusicBrainz via namn (se mb_namnsok). Band utan träff provas igen efter FORSOK_IGEN_DAGAR.
    Misslyckade anrop sparas inte, så de provas igen nästa körning."""
    post = db.setdefault(band, {})
    if post.get("land"):
        return post["land"]
    if "land" in post and not gammal(post.get("land_datum"), FORSOK_IGEN_DAGAR):
        return None
    land, kalla = None, None
    if sid and (wd or {}).get(sid):
        post["wikidata"] = wd[sid]["qid"]
        land, kalla = wd[sid]["land"], "wikidata"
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
                a = musicbrainz(f"https://musicbrainz.org/ws/2/artist/{mbid}?fmt=json")
            else:
                a = mb_namnsok(band)
                if a:
                    post["mbid"] = a["id"]
            if a:
                kod = a.get("country") or mb_omrade_land(a.get("area"))
                if kod:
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
        a = musicbrainz(f"https://musicbrainz.org/ws/2/artist/{post['mbid']}?inc=url-rels&fmt=json")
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
    (alltid färskast), streamclout-API:t (om nyckel finns, hämtas när siffran är äldre än LYSSNARE_MAX_ALDER dagar),
    Music Metrics Vault. "datum" är källans datum för siffran, "hamtad" när den senast hämtades.
    Ger (antal, hämtad) där hämtad är True om ett anrop gjordes."""
    post = db.setdefault(band, {})
    if not sid:
        return post.get("lyssnare"), False
    sp = spotapi_band(sid)
    if sp and sp.get("lyssnare"):  # SpotAPI först, utan anrop härifrån (hämtades i ett eget jobb)
        post.update({"lyssnare": sp["lyssnare"], "datum": spotapi().get("datum") or IDAG.isoformat(),
                     "kalla": "spotapi", "hamtad": IDAG.isoformat()})
        return post["lyssnare"], True
    if post.get("lyssnare") and not gammal(post.get("hamtad") or post.get("datum"), LYSSNARE_MAX_ALDER):
        return post["lyssnare"], False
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
    for hb in band:  # Spotify-ID från MusicBrainz för band som saknar det, så att fler källor kan användas
        if not kal["SID"].get(hb) and not db.get(hb, {}).get("spotify_fel"):
            sid = spotify_via_musicbrainz(db, hb)
            if sid:
                kal["SID"][hb] = sid
    utan_land = [hb for hb in band if not kal["LB"].get(hb) and not db.get(hb, {}).get("land")]
    wd = wikidata_land([kal["SID"].get(hb) for hb in utan_land])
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
          f"Lyssnare: {nya_ls} nya ({sum(1 for hb in band if kal['LS'].get(hb))} av {len(band)}), {anrop} hämtningar.")


def cmd_land_lyssnare(_args):
    """Bara land och lyssnare för alla band i kalendern (utan Spotify-nycklar)."""
    kal, db = las(KAL), band_db()
    land_och_lyssnare(kal, db, sorted({huvudband(c["a"]) for c in kal["C"]}))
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


IDOVERRIDES = os.path.join(MAPP, "id_overrides.json")
BILJETTLANKAR = os.path.join(MAPP, "biljettlankar.json")  # festival -> länk till biljettköp, handskriven och bevaras


def tillampa_overrides(kal, db):
    """Handskrivna rättelser av fel träffar: verktyg/id_overrides.json, t.ex.
    {"Chelsea": {"spotify": "22 tecken", "mbid": "uuid", "deezer": 12345, "land": "England"}}.
    Gäller före allt annat och skrivs över på det sparade värdet varje körning. "deezer": null betyder
    'bandet finns inte på Deezer'."""
    for band, o in (las(IDOVERRIDES, {}) or {}).items():
        if band.startswith("_"):
            continue
        post = db.setdefault(band, {})
        if o.get("spotify"):
            kal["SID"][band] = o["spotify"]
            post["spotify"] = o["spotify"]
        if o.get("mbid"):
            if post.get("mbid") != o["mbid"]:  # ny MusicBrainz-träff: gamla härledda värden är fel
                for k in ("mb_land_kod", "mb_omrade", "mb_deezer"):
                    post.pop(k, None)
            post["mbid"] = o["mbid"]
        if "deezer" in o:
            post["mb_deezer"] = o["deezer"]
            post["deezer_id"] = o["deezer"]
        if o.get("land"):
            post["land"] = o["land"]
            post["land_datum"] = IDAG.isoformat()
            post["land_kalla"] = "manuell"


def parallellt(jobb, trådar=None):
    """Kör funktionerna samtidigt. Första felet kastas om när alla är klara."""
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=trådar or len(jobb)) as ex:
        framtider = [ex.submit(j) for j in jobb]
        for f in framtider:
            f.result()


def topplatar_fran_spotapi(kal):
    """Byter topplåtar (TT) mot Spotifys egna för alla band som SpotAPI gav data för (annars stannar Deezers)."""
    nya = 0
    for hb, sid in kal["SID"].items():
        spd = spotapi_band(sid)
        if spd and len(spd.get("top") or []) >= 1 and hb in kal["TT"] and kal["TT"][hb] != spd["top"][:3]:
            kal["TT"][hb] = spd["top"][:3]
            nya += 1
    if nya:
        print(f"Topplåtar från SpotAPI: {nya} band uppdaterade")


def cmd_berika(_args):
    """Topplåtar (TT), bild (IB) och Spotify-ID (SID) för konsertband som saknar dem."""
    kal, db = las(KAL), band_db()
    tillampa_overrides(kal, db)
    klara = []
    band = sorted({c["a"] for c in kal["C"] if c["i"] >= IDAG.isoformat()})
    for b in band:
        hb = huvudband(b)
        behov_tt, behov_ib = hb not in kal["TT"] and b not in kal["TT"], not (kal["IB"].get(b) or kal["IB"].get(hb))
        behov_sid = hb not in kal["SID"]
        if not (behov_tt or behov_ib or behov_sid):
            continue
        info = db.setdefault(hb, {})
        sid = kal["SID"].get(hb)
        did_cache = []

        def deezer_id():
            """Deezer är reserv: slås bara upp när Spotify (SpotAPI) saknar låtar eller bild.
            Via MusicBrainz när Spotify-ID finns, så att namnkrockar (som "Chelsea") inte ger fel band."""
            if not did_cache:
                if sid:
                    did_cache.append(deezer_via_musicbrainz(db, hb, sid))
                else:
                    if info.get("deezer_id") is None:
                        deezer_fans(db, hb)
                    did_cache.append(info.get("deezer_id"))
            return did_cache[0]
        sp = spotify_artist(hb, sid)
        if sp and sp["id"] == info.get("spotify_fel"):
            sp = None  # känt fel band med samma namn (se "spotify_fel" i band.json)
        if sp:
            kal["SID"].setdefault(hb, sp["id"])
            if sp["genrer"] and hb not in kal["GN"]:
                kal["GN"][hb] = sp["genrer"][0].capitalize()
        spd = spotapi_band(kal["SID"].get(hb))
        if behov_tt and spd and spd.get("top"):
            kal["TT"][hb] = spd["top"][:3]
            behov_tt = False
        if behov_tt and deezer_id():
            try:
                top = hamta_json(f"https://api.deezer.com/artist/{deezer_id()}/top?limit=3")["data"]
                if top:
                    kal["TT"][hb] = [t["title"] for t in top]
            except Exception:  # noqa: BLE001
                pass
        if behov_ib:
            url = sp and sp["bild"]
            if not url and deezer_id():
                try:
                    url = hamta_json(f"https://api.deezer.com/artist/{deezer_id()}")["picture_big"]
                except Exception:  # noqa: BLE001
                    url = None
            if url and url.startswith("https://") and "/artist//" not in url:
                kal["IB"][hb] = url
        klara.append(hb)
    uppgradera_bilder(kal, db)
    topplatar_fran_spotapi(kal)
    hb_lista = sorted({huvudband(b) for b in band})
    for hb in hb_lista:
        db.setdefault(hb, {})  # alla poster finns innan trådarna startar
    land_och_lyssnare(kal, db, hb_lista)  # fyller i Spotify-ID som de andra stegen använder

    def fakta():
        wikipedia_fakta(kal, db, hb_lista)
        genre_och_reserv(kal, db, hb_lista)
        try:
            forfina_genrer(kal, db, hb_lista)
        except Exception as e:  # noqa: BLE001
            print(f"Genreförfining hoppades över: {e}", file=sys.stderr)
    # Stegen använder olika tjänster (MusicBrainz/Deezer, Spotify, Wikidata) och kan gå samtidigt.
    parallellt([lambda: liknande_artister(kal, db, hb_lista), lambda: festival_spellistor(kal), fakta])
    skriv(KAL, kal)
    skriv(BAND, db)
    print(f"Berikade {len(klara)} band" + (" (SpotAPI)" if not spotapi().get("tom") else " (SpotAPI saknades, reservkällor)")
          + ".")


SPELLISTA_FYLL = {"festival", "festivalen", "festivals", "official", "officiell", "unofficial", "inofficiell",
                  "playlist", "spellista", "lineup", "line", "up", "the", "edition", "of", "open", "air", "metal",
                  "fest", "rock", "music", "musik", "bands", "band", "confirmed", "artists", "and", "x"}
SPELLISTA_MIN_LATAR = 20
SPELLISTA_MAX_ALDER = 7  # dagar innan sökningen görs om för en festival som redan har en lista


def festival_karnord(namn):
    """Festivalens kärnnamn, t.ex. "Rock am Ring / Rock im Park" -> "Rock am Ring",
    "JÄRFÄLLA MANGELFEST @Klubb Fredagsmangel" -> "JÄRFÄLLA MANGELFEST", "Wacken Open Air" -> "Wacken Open Air"."""
    namn = re.split(r"\s*[/@(]\s*", namn)[0]
    return re.sub(r"\s+(19|20)\d\d$", "", namn).strip()


def ord_lista(s):
    s = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().lower()
    return re.findall(r"[a-z0-9]+", s)


def spellista_varianter(namn):
    """Namnformer som räknas som festivalen: hela namnet, och utan "Festival"/"Open Air" om resten är tydligt."""
    k = norm(festival_karnord(namn))
    v = {k}
    for svans in ("festivalen", "festival", "openair", "metalfestival", "fest"):
        if k.endswith(svans) and len(k) - len(svans) >= 6:
            v.add(k[:-len(svans)])
    return v


def spellista_poang(f, p, ar):
    """None om listan inte gäller festivalen och året, annars en rangordningsnyckel (högre är bättre)."""
    namn = p.get("name") or ""
    ar_i_namn = set(re.findall(r"(?<!\d)(?:19|20)\d\d(?!\d)", namn))
    ar_i_namn |= {"20" + x for x in re.findall(r"(?<![\d'])'(\d\d)(?!\d)", namn)}
    if ar_i_namn != {ar}:
        return None  # inget år, fel år eller flera år
    platt = norm(re.sub(r"(?<!\d)(?:19|20)\d\d(?!\d)|'\d\d", " ", namn))
    var = spellista_varianter(f["n"])
    traff = max((v for v in var if v in platt), key=len, default=None)
    if not traff:
        return None
    latar = (p.get("items") or p.get("tracks") or {}).get("total")
    if latar is not None and latar < SPELLISTA_MIN_LATAR:
        return None  # (saknas antalet helt, vilket Spotify aviserat för andras listor, godtas listan ändå)
    latar = latar or 0
    # ord som blir över när festivalnamn, år och fyllnadsord tagits bort ("Hellfest West 2027" ger "west")
    karn = set(ord_lista(festival_karnord(f["n"])))
    over = [w for w in ord_lista(namn) if w not in karn and w not in SPELLISTA_FYLL and not w.isdigit()
            and norm(w) not in traff]
    agare = p.get("owner") or {}
    officiell = any(v in norm(agare.get("display_name")) or v in norm(agare.get("id")) for v in var)
    hel = traff == norm(festival_karnord(f["n"]))  # hela namnet, inte bara "Inferno" för "Inferno Metal Festival"
    return {"officiell": officiell, "hel": hel, "ren": not over, "latar": latar}


def sok_spellista(f):
    """Bästa färdiga Spotify-spellista för festivalen: festivalens eget konto först, sedan listor med hela
    festivalnamnet, sedan listor där namnet bara är festival + år, sedan aktuella listor (låt tillagd senaste 60 dagarna), sist flest låtar.
    Kandidaterna kommer från SpotAPI-jobbet (spotapi.json)."""
    ar = f["i"][:4]
    kand = []
    for p in (spotapi().get("spellistor") or {}).get(f["n"], []):
        po = spellista_poang(f, p, ar)
        if po:
            po["senast"] = p.get("senast") or ""
            kand.append((p, po))
    if not kand:
        return None
    grans = (IDAG - dt.timedelta(days=60)).isoformat()
    bast = None
    for p, po in kand:
        nyckel_ = (po["officiell"], po["hel"], po["ren"], po["senast"] >= grans, po["latar"])
        if not bast or nyckel_ > bast[0]:
            bast = (nyckel_, p, po)
    _, p, po = bast
    return {"id": p["id"], "namn": p["name"], "av": (p.get("owner") or {}).get("display_name") or "",
            "latar": po["latar"], "officiell": po["officiell"], "senast": po["senast"], "kollad": IDAG.isoformat()}


def festival_spellistor(kal):
    """Letar färdiga Spotify-spellistor för festivalerna och sparar dem i kal["SP"] (festivalnamn -> lista)."""
    sp = kal.setdefault("SP", {})
    namn = {f["n"] for f in kal["F"]}
    for n in [n for n in sp if n not in namn]:
        del sp[n]  # festivalen är borta eller arkiverad
    if not (spotapi().get("spellistor")):
        return  # ingen SpotAPI-data den här körningen: behåll de gamla listorna
    hittade = 0
    for f in kal["F"]:
        gammal_ = sp.get(f["n"])
        if gammal_ and gammal_.get("kollad", "") > (IDAG - dt.timedelta(days=SPELLISTA_MAX_ALDER)).isoformat():
            continue
        if f["n"] not in spotapi()["spellistor"]:
            continue  # inte sökt den här körningen: behåll den gamla listan
        ny = sok_spellista(f)
        if ny:
            sp[f["n"]] = ny
            hittade += 1
        elif gammal_ and gammal_.get("kollad", "") < (IDAG - dt.timedelta(days=30)).isoformat():
            del sp[f["n"]]  # inte hittad på en månad: listan finns inte längre eller matchar inte
    print(f"Spellistor: {len(sp)} av {len(kal['F'])} festivaler har en färdig lista ({hittade} sökta nu).")


def cmd_spellistor(_args):
    """Bara festivalernas spellistor (kräver spotapi.json från spotapi_hamta.py)."""
    kal = las(KAL)
    festival_spellistor(kal)
    skriv(KAL, kal)
    for f in kal["F"]:
        s = kal["SP"].get(f["n"])
        print(f"  {f['n']}: " + (f"{s['namn']} av {s['av']} ({s['latar']} låtar, senast {s['senast'] or '?'})"
                                  + (" OFFICIELL" if s["officiell"] else "") if s else "–"))


def svdatum_spann(fran, till):
    a, b = dt.date.fromisoformat(fran), dt.date.fromisoformat(till)
    if a == b:
        return svdatum(fran)
    if a.month == b.month:
        return f"{a.day}–{b.day} {MAN[a.month - 1]} {a.year}"
    return f"{a.day} {MAN[a.month - 1]}–{b.day} {MAN[b.month - 1]} {b.year}"


def festival_match(kal, namn):
    """Befintlig festival med samma namn (utan årtal, 'festival' och skiljetecken)."""
    def kort(x):
        x = norm(re.sub(r"\b(19|20)\d\d\b", "", x))
        return re.sub(r"(festivalen|festival|fest)$", "", x)
    n = kort(namn)
    for f in kal["F"]:
        k = kort(f["n"])
        # "Close-Up Båten METAL" = "Close-Up Båten", men "Time To Rock Under Roof" är en egen festival
        if n and (k == n or (len(n) > 5 and (n in k or k in n) and abs(len(n) - len(k)) <= 6)):
            return f
    return None


def cmd_festivaler(_args):
    """Uppdaterar line-up för svenska festivaler från spelning.se och lägger till nya rock-/metalfestivaler."""
    kal, k, regler = las(KAL), las(KALLOR), las(REGLER)
    bort = [norm(x) for x in regler.get("uteslut_festivaler", [])]
    min_band = regler.get("festival_min_band", 5)
    nya, uppd = [], []
    for e in k.get("festivaler", []):
        if not (regler["fran"] <= e["datum"] <= regler["till"]) or any(b in norm(e["namn"]) for b in bort):
            continue
        genrer = " ".join(e["genrer"]).lower()
        f = festival_match(kal, e["namn"])
        if f:
            fore = len(f["b"])
            f["b"] = unika(f["b"] + [b for b in e["band"] if norm(b) not in {norm(x) for x in f["b"]}])
            if len(f["b"]) > fore:
                uppd.append(f"{f['n']} (+{len(f['b']) - fore} band)")
            continue
        hard = any(g in genrer for g in regler["hard_genre_ord"])
        popfest = re.search(r"\bpop\b", genrer) and "metal" not in genrer
        if not hard or popfest or len(e["band"]) < min_band:
            continue
        namn = re.sub(r"\s+(19|20)\d\d$", "", e["namn"]).strip()
        # Fanns festivalen redan som en konsertpost, t.ex. "Judas Priest & In Flames (Göteborg Brinner)"?
        # Då var det en halv bild av festivalen: konsertposten tas bort och festivalen läggs in med hela line-upen.
        stubbar = [c for c in kal["C"] if len(norm(namn)) > 5 and norm(namn) in norm(c["a"]) and c["i"] == e["datum"]]
        for c in stubbar:
            kal["C"].remove(c)
            nya.append(f"(konsertposten '{c['a']}' ersätts av festivalen)")
        if any(len(norm(namn)) > 5 and norm(namn) in norm(c["a"]) for c in kal["C"]):
            continue  # liknande namn men annan dag: lämna, undvik dubbletter
        kal["F"].append({"n": namn, "co": e["land"], "pl": ", ".join(x for x in (e["arena"], e["stad"]) if x),
                         "d": svdatum_spann(e["datum"], e["slut"]), "i": e["datum"],
                         "p": e["pris"] or "Se festivalens sida.", "u": e["lank"], "b": e["band"],
                         "nt": "Hämtad automatiskt från " + ("Live Nation." if e["kalla"].startswith("livenation") else "spelning.se."), "ad": IDAG.isoformat()})
        if e.get("lat"):
            kal["FC"][namn] = [[round(e["lat"], 2), round(e["lon"], 2)]]
        for b, sid in e["spotify"].items():
            kal["SID"].setdefault(kanon(kal, b), sid)
        nya.append(f"{namn} {e['datum']} ({len(e['band'])} band)")
    for e in k.get("festivalsajter", []):  # line-up direkt från festivalernas egna sajter, bara tillägg
        f = next((x for x in kal["F"] if norm(x["n"]) == norm(e["festival"])), None) or festival_match(kal, e["festival"])
        if not f:
            continue
        fore = len(f["b"])
        har = [norm(x) for x in f["b"]]
        # stavfel i källan ("Kanonefieber") ska inte bli en dubblett av "Kanonenfieber"
        f["b"] = unika(f["b"] + [b for b in e["band"] if not liknar(norm(b), har)])
        if len(f["b"]) > fore:
            uppd.append(f"{f['n']} (+{len(f['b']) - fore} band)")
    kal["F"].sort(key=lambda x: x["i"])
    skriv(KAL, kal)
    print(f"Nya festivaler: {len(nya)}" + ("\n  " + "\n  ".join(nya) if nya else ""))
    print(f"Utökad line-up: {len(uppd)}" + ("\n  " + "\n  ".join(uppd) if uppd else ""))
    return nya, uppd


def cmd_status(_args):
    """Uppdaterar TS (biljettstatus) för konserter som redan finns i kalendern."""
    kal, k = las(KAL), las(KALLOR)
    per = {}
    for e in sorted(sla_ihop(k["evenemang"]), key=lambda e: -KALLRANG.get(e["kalla"], 9)):
        per[nyckel(e["band"][0], e["datum"])] = e  # bästa källan skrivs sist och vinner
    andrat = []
    for c in kal["C"]:
        e = per.get(nyckel(c["a"], c["i"]))
        if not e:
            continue
        nyck = f"{c['a']}|{c['i']}"
        if e["status"] in ("Slutsålt", "Få biljetter kvar") and kal["TS"].get(nyck) != e["status"]:
            kal["TS"][nyck] = e["status"]
            andrat.append(f"{c['a']} {c['i']}: {e['status']}")
        bilj = e.get("biljett") or (spelning_biljett(e["lank"]) if e["kalla"] == "spelning.se"
                                     and ar_sammanstallning(c["u"]) else None)
        if bilj and ar_sammanstallning(c["u"]) and not ar_sammanstallning(bilj):
            c["u"] = bilj
            c.pop("l", None) if "sammanställning" in c.get("l", "") else None
            andrat.append(f"{c['a']} {c['i']}: direktlänk")
        if e.get("pris") and not kal["CP"].get(nyck):
            kal["CP"][nyck] = e["pris"]
    # Tickster-länkar: läs status direkt från biljettsidan (gäller även konserter utan källträff)
    att_lasa = [c for c in kal["C"] if "tickster.com" in c.get("u", "")
                and kal["TS"].get(f"{c['a']}|{c['i']}") != "Slutsålt"]

    def tickster_en(c):
        st = tickster_status(c["u"])
        time.sleep(1.0)  # lugnt mot Tickster: högst ca 2 anrop/s totalt (3 trådar)
        return st

    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=3) as ex:
        for c, st in zip(att_lasa, ex.map(tickster_en, att_lasa)):
            nyck = f"{c['a']}|{c['i']}"
            if st and kal["TS"].get(nyck) != st:
                kal["TS"][nyck] = st
                andrat.append(f"{c['a']} {c['i']}: {st} (Tickster)")
    skriv(KAL, kal)
    print(f"Ändrad status eller länk: {len(andrat)}" + ("\n  " + "\n  ".join(andrat) if andrat else ""))


def festival_slut(f):
    """Sista dagen för en festival, ur texten i 'd' ("4–6 juni 2027" -> 2027-06-06). Annars start + 7 dagar."""
    m = re.findall(r"(\d{1,2})\s*(jan|feb|mars|apr|maj|juni|juli|aug|sep|okt|nov|dec)\w*\.?\s+(\d{4})", str(f.get("d", "")))
    if m:
        dag, man, ar = m[-1]
        try:
            return dt.date(int(ar), MAN.index(man) + 1, int(dag)).isoformat()
        except ValueError:
            pass
    return (dt.date.fromisoformat(f["i"]) + dt.timedelta(days=7)).isoformat()


def rensa_passerade(kal):
    """Flyttar konserter som har varit, och festivaler som slutat, till arkiv.json."""
    idag = IDAG.isoformat()
    arkiv = las(os.path.join(DATA, "arkiv.json"), {"C": [], "F": []})
    gamla_c = [c for c in kal["C"] if c["i"] < idag]
    gamla_f = [f for f in kal["F"] if festival_slut(f) < idag]
    if gamla_c or gamla_f:
        kal["C"] = [c for c in kal["C"] if c["i"] >= idag]
        kal["F"] = [f for f in kal["F"] if festival_slut(f) >= idag]
        arkiv["C"] += gamla_c
        arkiv["F"] += gamla_f
        skriv(os.path.join(DATA, "arkiv.json"), arkiv)
        skriv(KAL, kal)
        print(f"Arkiverade {len(gamla_c)} konserter och {len(gamla_f)} festivaler som redan varit.")


def nyhetspost(fore, efter, idag=None):
    """Jämför kalendern före och efter en körning och ger veckans nyheter: nya konserter (per band),
    festivaler som fått nya band och helt nya festivaler. Ger None om inget är nytt."""
    idag = idag or IDAG
    nyckel = lambda c: (norm(c["a"]), c["i"], norm(c["c"]))
    hade = {nyckel(c) for c in fore["C"]}
    per_band = {}
    nk = 0
    for c in efter["C"]:
        if nyckel(c) in hade:
            continue
        nk += 1
        b = per_band.setdefault(c["a"], {"a": c["a"], "n": 0, "st": [], "i": c["i"]})
        b["n"] += 1
        b["i"] = min(b["i"], c["i"])
        if c["c"] not in b["st"]:
            b["st"].append(c["c"])
    for b in per_band.values():
        if efter["GN"].get(b["a"]):
            b["g"] = efter["GN"][b["a"]]
        if efter["LS"].get(b["a"]):
            b["l"] = efter["LS"][b["a"]]
    konserter = sorted(per_band.values(), key=lambda b: -(lyssnare_tal(b.get("l")) or 0))[:30]
    fanns = {norm(f["n"]): f for f in fore["F"]}
    bandsläpp, nya_fest = [], []
    for f in efter["F"]:
        g = fanns.get(norm(f["n"]))
        if g is None:
            nya_fest.append({"n": f["n"], "d": f["d"], "co": f["co"], "nb": len(f["b"])})
            continue
        har = {norm(b) for b in g["b"]}
        nya = [b for b in f["b"] if norm(b) not in har]
        if nya:
            bandsläpp.append({"f": f["n"], "n": len(nya), "tot": len(f["b"]), "nya": nya[:8]})
    if not (nk or bandsläpp or nya_fest):
        return None
    ar, vecka, _ = idag.isocalendar()
    return {"ar": ar, "v": vecka, "d": idag.isoformat(), "nk": nk, "k": konserter, "b": bandsläpp, "nf": nya_fest}


def nyheter_slå_ihop(logg, post, max_veckor=12):
    """Lägger veckans post i loggen. Körs flera gånger samma vecka (mån/ons/fre) slås posterna ihop."""
    if not post:
        return logg
    ny = next((x for x in logg if (x["ar"], x["v"]) == (post["ar"], post["v"])), None)
    if not ny:
        logg.append(post)
    else:
        ny["d"] = post["d"]
        ny["nk"] += post["nk"]
        bandvis = {b["a"]: b for b in ny["k"]}
        for b in post["k"]:
            h = bandvis.get(b["a"])
            if h:
                h["n"] += b["n"]
                h["st"] += [x for x in b["st"] if x not in h["st"]]
                h["i"] = min(h["i"], b["i"])
            else:
                ny["k"].append(b)
        ny["k"] = sorted(ny["k"], key=lambda b: -(lyssnare_tal(b.get("l")) or 0))[:30]
        fest = {b["f"]: b for b in ny["b"]}
        for b in post["b"]:
            h = fest.get(b["f"])
            if h:
                h["n"] += b["n"]
                h["tot"] = b["tot"]
                h["nya"] = (h["nya"] + [x for x in b["nya"] if x not in h["nya"]])[:8]
            else:
                ny["b"].append(b)
        ny["nf"] += [x for x in post["nf"] if x["n"] not in {y["n"] for y in ny["nf"]}]
    logg.sort(key=lambda x: (x["ar"], x["v"]), reverse=True)
    return logg[:max_veckor]


def spara_nyheter(fore):
    """Skriver veckans nyheter. Får aldrig stoppa uppdateringen."""
    try:
        logg = nyheter_slå_ihop(las(NYHETER, []), nyhetspost(fore, las(KAL)))
        skriv(NYHETER, logg)
        print(f"Nyheter: {len(logg)} veckor sparade.")
    except Exception as e:  # noqa: BLE001
        print(f"Nyheterna kunde inte sparas: {e}", file=sys.stderr)


def cmd_bygg(_args):
    kal = las(KAL)
    kal.setdefault("LB", {})
    kal["NW"] = las(NYHETER, [])
    rensa_passerade(kal)
    rensa_bildfiler(kal)
    geokoda_stader(kal)
    db = band_db()
    kal["DF"] = {b: db[b]["deezer_fans"] for b in sorted({huvudband(c["a"]) for c in kal["C"]})
                 if db.get(b, {}).get("deezer_fans")}  # reserv när lyssnare/mån saknas
    try:
        with open(BILJETTLANKAR, encoding="utf-8") as f:
            tk = json.load(f)
    except (OSError, ValueError):
        tk = {}
    kal["TK"] = {n: u for n, u in tk.items() if isinstance(u, str) and u.startswith("https://")}
    kal.setdefault("RA", {})
    kal.setdefault("SP", {})
    kal["WP"] = {n: {k: v for k, v in p.items() if k in ("d", "y", "o", "w")}  # bara det sidan visar
                 for n, p in kal.get("WP", {}).items() if p.get("d") or p.get("w")}
    ordning = ["F", "C", "SID", "GN", "TT", "CO", "FC", "LS", "LB", "DF", "IMG", "IB", "W", "TK", "TS", "CP", "RA", "SP", "WP", "NW"]
    rader = ["// Genereras av konsert.py bygg från kalender.json. Redigera inte för hand."]
    for n in ordning:
        if n in ("F", "C"):
            rader.append(f"var {n}=[\n" + ",\n".join(json.dumps(x, ensure_ascii=False) for x in kal[n]) + "\n];")
        else:
            rader.append(f"var {n}=" + json.dumps(kal[n], ensure_ascii=False) + ";")
    js = "\n".join(rader) + "\n"
    with open(DATAJS, "w", encoding="utf-8") as f:
        f.write(js)
    # kontroll: giltig JavaScript och samma antal poster
    import tempfile
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as t:
        t.write(js + "\nconsole.log(F.length+' '+C.length)")
    r = subprocess.run(["node", t.name], capture_output=True, text=True)
    os.unlink(t.name)
    if r.returncode != 0:
        sys.exit("data.js är inte giltig: " + r.stderr[:500])
    print(f"data.js skriven ({len(js) // 1024} kB): {r.stdout.strip().split()[0]} festivaler, "
          f"{r.stdout.strip().split()[1]} konserter")


def cmd_allt(args):
    cmd_hamta(args)
    cmd_status(args)
    cmd_rapport(args)


FESTIVALORD = re.compile(r"festival|\bfest\b|open air|openair|fest$", re.I)


AVISERING = os.path.join(DATA, "nya-i-sverige.md")
AVISERING_JSON = os.path.join(DATA, "nya-i-sverige.json")
AVISERING_HTML = os.path.join(DATA, "nya-i-sverige.html")
SAJT = "https://mormis89.github.io/konsertkalender/"
LARM = os.path.join(DATA, "larm.md")


def skriv_larm(fel):
    """Text till ett larmmejl när en källa inte gick att läsa. Ingen fil när allt fungerade."""
    if os.path.exists(LARM):
        os.remove(LARM)
    if fel:
        with open(LARM, "w", encoding="utf-8") as f:
            f.write("En eller flera källor gick inte att läsa vid dagens körning:\n\n"
                    + "".join(f"- {x}\n" for x in fel)
                    + "\nKalendern är kvar som den var för de källorna. Be Claude titta på det om det"
                      " händer två körningar i rad.\n")


FAVORITER = os.path.join(DATA, "favoriter.txt")


def favoriter():
    """Banden i favoriter.txt (ett per rad, # för kommentarer), normaliserade."""
    if not os.path.exists(FAVORITER):
        return set()
    with open(FAVORITER, encoding="utf-8") as f:
        return {norm(r.split("#")[0]) for r in f if r.split("#")[0].strip()}


def skriv_avisering(kand, med, nya_f):
    """Text till mejlet om nya konserter och festivaler i Sverige. Ingen fil om inget är nytt."""
    for fil in (AVISERING, AVISERING_JSON, AVISERING_HTML):
        if os.path.exists(fil):
            os.remove(fil)
    sv = [c for c in kand if c["id"] in med and c["land"] == "Sverige"]
    fav = favoriter()
    favnya = [c for c in kand if c["id"] in med and any(norm(b) in fav for b in c["band"])]
    if not sv and not nya_f and not favnya:
        return
    rader = []
    if favnya:
        rader += ["**Dina favoritband har nya spelningar**", ""]
        for c in sorted(favnya, key=lambda c: c["datum"]):
            rader.append(f"- {svdatum(c['datum'])}: [{', '.join(b for b in c['band'] if norm(b) in fav)}]"
                         f"({c.get('biljett') or c['lank']}), {c['stad']} ({c['arena']})")
        rader.append("")
    if sv:
        rader += [f"**{len(sv)} {'ny konsert' if len(sv) == 1 else 'nya konserter'} i Sverige**", ""]
        for c in sorted(sv, key=lambda c: c["datum"]):
            lank = c.get("biljett") or c["lank"]
            rader.append(f"- {svdatum(c['datum'])}: [{c['band'][0]}]({lank}), {c['stad']} ({c['arena']})"
                         + (f", {c['status'].lower()}" if c["status"] == "Slutsålt" else ""))
        rader.append("")
    if nya_f:
        rader += ["**Nya festivaler**", ""] + [f"- {f}" for f in nya_f] + [""]
    rader.append("Hela kalendern: https://mormis89.github.io/konsertkalender/")
    if halsorad():
        rader += ["", "Källor den här gången: " + halsotext()]
    with open(AVISERING, "w", encoding="utf-8") as f:
        f.write("\n".join(rader) + "\n")

    def post(c, band=None):
        return {"datum": c["datum"], "band": band or c["band"][:1], "alla": c["band"], "stad": c["stad"],
                "arena": c["arena"], "land": c["land"], "status": c["status"], "pris": c.get("pris"),
                "lank": c.get("biljett") or c["lank"]}
    skriv(AVISERING_JSON, {
        "fav": [post(c, [b for b in c["band"] if norm(b) in fav]) for c in sorted(favnya, key=lambda c: c["datum"])],
        "sv": [post(c) for c in sorted(sv, key=lambda c: c["datum"])],
        "fest": list(nya_f)})


VECKODAG = ["MÅNDAG", "TISDAG", "ONSDAG", "TORSDAG", "FREDAG", "LÖRDAG", "SÖNDAG"]
MANAD_LANG = ["JANUARI", "FEBRUARI", "MARS", "APRIL", "MAJ", "JUNI", "JULI", "AUGUSTI", "SEPTEMBER",
              "OKTOBER", "NOVEMBER", "DECEMBER"]


def _h(t):
    return (str(t or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;"))


def bandbild_url(kal, band):
    """Absolut bildadress till mejlet: Spotify 640 px i första hand, annars bilden på sajten."""
    hb = huvudband(band)
    for namn in (band, hb):
        if kal["IMG"].get(namn):
            return "https://i.scdn.co/image/" + kal["IMG"][namn].replace("ab6761610000f178", "ab6761610000e5eb")
    for namn in (band, hb):
        ib = kal["IB"].get(namn)
        if ib:
            return ib if ib.startswith("http") else SAJT + ib
    return None


def biljettkort(kal, c, favorit=False):
    d = dt.date.fromisoformat(c["datum"])
    namn = ", ".join(c["band"])
    bild = bandbild_url(kal, c["band"][0])
    support = [b for b in c["alla"] if b not in c["band"]]
    rad2 = _h(f"{c['arena']}, {c['stad']}") + ("" if c["land"] == "Sverige" else _h(f", {c['land']}"))
    status = c["status"]
    bricka = ""
    if status == "Slutsålt":
        bricka = '<span style="background:#3a424b;color:#f2f2f2;font-size:11px;font-weight:700;padding:2px 7px;border-radius:6px">SLUTSÅLT</span> '
    elif favorit:
        bricka = '<span style="background:#ffe9a8;color:#111111;font-size:11px;font-weight:700;padding:2px 7px;border-radius:6px">&#9733; FAVORIT</span> '
    bildcell = (f'<td width="88" valign="middle" style="padding:12px 0 12px 14px"><img src="{_h(bild)}" width="76" height="76" alt="" '
                f'style="display:block;width:76px;height:76px;border-radius:10px;object-fit:cover;background:#2c323a"></td>') if bild else ""
    return f"""
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#252a31;border:1px solid #3a424b;border-radius:14px;border-collapse:separate;margin:0 0 12px">
<tr>
<td width="86" valign="middle" align="center" style="background:#e0652f;color:#ffffff;border-radius:13px 0 0 13px;border-right:2px dashed #252a31;padding:12px 6px;font-family:'Bricolage Grotesque',system-ui,-apple-system,'Segoe UI',Arial,sans-serif">
<div style="font-size:10px;font-weight:700;letter-spacing:.06em">{VECKODAG[d.weekday()]}</div>
<div style="font-size:30px;font-weight:800;line-height:1.1">{d.day}</div>
<div style="font-size:10px;font-weight:700;letter-spacing:.04em">{MANAD_LANG[d.month - 1]} {d.year}</div>
</td>
{bildcell}
<td valign="middle" style="padding:12px 14px;font-family:'Bricolage Grotesque',system-ui,-apple-system,'Segoe UI',Arial,sans-serif;color:#f2f2f2">
<div style="margin:0 0 3px">{bricka}</div>
<div style="font-size:18px;font-weight:800;line-height:1.25">{_h(namn)}</div>
<div style="font-size:13px;color:#b4bcc6;margin-top:2px">{rad2}</div>
{f'<div style="font-size:12px;color:#b4bcc6;margin-top:2px">Support: {_h(", ".join(support))}</div>' if support else ""}
{f'<div style="font-size:12px;color:#b4bcc6;margin-top:2px">Från {_h(c["pris"])}</div>' if c.get("pris") else ""}
<div style="margin-top:10px"><a href="{_h(c['lank'])}" style="display:inline-block;background:#e0652f;color:#ffffff;text-decoration:none;font-weight:700;font-size:13px;padding:8px 14px;border-radius:9px">Till biljetter &rsaquo;</a></div>
</td>
</tr>
</table>"""


def halsotext(html=False):
    """'Live Nation SE 121 · spelning.se 1 455 · VEGA ⚠ gick inte att läsa ...'"""
    delar = []
    for namn, n, varning in halsorad():
        tal = f"{n:,}".replace(",", " ") if n is not None else ""
        if varning:
            t = f"{namn} {tal} ⚠ {varning}".replace("  ", " ")
            delar.append(f'<b style="color:#f0a07c">{_h(t)}</b>' if html else t)
        else:
            delar.append(_h(f"{namn} {tal}") if html else f"{namn} {tal}")
    return " &middot; ".join(delar) if html else " · ".join(delar)


def halsoruta():
    """Liten ruta längst ner i nyhetsbrevet: hur många evenemang varje källa gav."""
    if not halsorad():
        return ""
    varnar = any(v for _, _, v in halsorad())
    return (f'<tr><td style="padding:14px 4px 0;font-family:system-ui,-apple-system,\'Segoe UI\',Arial,sans-serif;'
            f'font-size:12px;color:#b4bcc6;line-height:1.6;text-align:center">'
            f'<b>{"Kolla källorna" if varnar else "Alla källor svarade"}:</b> {halsotext(True)}</td></tr>')


def rubrik(text, under=""):
    return (f'<h2 style="font-family:system-ui,-apple-system,\'Segoe UI\',Arial,sans-serif;font-size:22px;color:#f2f2f2;margin:26px 0 4px">{text}</h2>'
            + (f'<p style="font-family:system-ui,-apple-system,\'Segoe UI\',Arial,sans-serif;font-size:13px;color:#b4bcc6;margin:0 0 12px">{under}</p>' if under else ""))


def skriv_mejl_html():
    """Nyhetsbrevet som HTML (tabeller och inline-stil, så att det ser likadant ut i Gmail, Outlook och mobilen)."""
    if not os.path.exists(AVISERING_JSON):
        return None
    d = las(AVISERING_JSON)
    kal = las(KAL)
    antal = len(d["sv"]) + len(d["fav"])
    delar = []
    if d["fav"]:
        delar.append(rubrik("&#9733; Dina favoritband", "Nya spelningar med band du lyssnar mest på."))
        delar += [biljettkort(kal, c, True) for c in d["fav"]]
    if d["sv"]:
        n = len(d["sv"])
        delar.append(rubrik(f"{n} {'ny konsert' if n == 1 else 'nya konserter'} i Sverige", "Sorterat på datum."))
        delar += [biljettkort(kal, c) for c in d["sv"]]
    if d["fest"]:
        delar.append(rubrik("Nya festivaler"))
        delar.append('<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#252a31;border:1px dashed #e0652f;border-radius:12px"><tr><td style="padding:12px 16px;font-family:system-ui,-apple-system,\'Segoe UI\',Arial,sans-serif;font-size:15px;color:#f2f2f2;line-height:1.7">'
                     + "<br>".join(f"&#127914; {_h(f)}" for f in d["fest"]) + "</td></tr></table>")
    datum = svdatum(IDAG.isoformat())
    ingress = []
    if d["fav"]:
        ingress.append(f"{len(d['fav'])} med dina favoritband")
    if d["sv"]:
        ingress.append(f"{len(d['sv'])} nya i Sverige")
    if d["fest"]:
        ingress.append(f"{len(d['fest'])} nya festivaler")
    html = f"""<!doctype html><html lang="sv"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="dark"><meta name="supported-color-schemes" content="dark"><link href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:wght@400;700;800&amp;family=Teko:wght@500;600&amp;display=swap" rel="stylesheet"><title>Nytt i konsertkalendern</title></head>
<body bgcolor="#1a1d22" style="margin:0;padding:0;background:#1a1d22">
<div style="display:none;max-height:0;overflow:hidden">{_h(", ".join(ingress))}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#1a1d22"><tr><td align="center" style="padding:20px 10px">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:620px">
<tr><td style="background:#12141a;border:1px solid #3a424b;border-bottom:3px solid #e0652f;border-radius:16px;padding:22px 24px;font-family:'Bricolage Grotesque',system-ui,-apple-system,'Segoe UI',Arial,sans-serif;color:#f2f2f2">
<div style="font-family:Teko,'Arial Narrow',Impact,Arial,sans-serif;font-size:44px;font-weight:600;line-height:.95;letter-spacing:.02em;text-transform:uppercase;color:#f2f2f2">KONSERT<br><span style="color:#e0652f">KALENDERN</span></div>
<div style="font-size:18px;font-weight:800;margin-top:12px">Nytt i kalendern</div>
<div style="font-size:14px;margin-top:4px;color:#b4bcc6">{_h(datum)} &middot; {_h(", ".join(ingress))}</div>
</td></tr>
<tr><td style="padding:0 2px">{"".join(delar)}</td></tr>
<tr><td align="center" style="padding:22px 0 8px"><a href="{SAJT}" style="display:inline-block;background:#e0652f;color:#ffffff;text-decoration:none;font-family:'Bricolage Grotesque',system-ui,-apple-system,'Segoe UI',Arial,sans-serif;font-weight:700;font-size:15px;padding:12px 22px;border-radius:11px">Öppna hela kalendern &rsaquo;</a></td></tr>
{halsoruta()}
<tr><td align="center" style="padding:8px 0 0;font-family:'Bricolage Grotesque',system-ui,-apple-system,'Segoe UI',Arial,sans-serif;font-size:11px;color:#b4bcc6">Skickas automatiskt måndag, onsdag och fredag när något nytt har lagts till.</td></tr>
</table></td></tr></table></body></html>"""
    with open(AVISERING_HTML, "w", encoding="utf-8") as f:
        f.write(html)
    return antal


def kallor_farska(max_timmar=3):
    """True om kallor.json hämtades nyligen, t.ex. av spotapi-jobbet i samma körning (då görs inte
    de fem minuternas hämtning om). Annars False och allt hämtas som förut."""
    k = las(KALLOR)
    try:
        ålder = dt.datetime.now() - dt.datetime.fromisoformat(k["hamtad"])
    except (KeyError, TypeError, ValueError):
        return False
    return bool(k.get("evenemang")) and dt.timedelta(0) <= ålder < dt.timedelta(hours=max_timmar)


def ar_icke_rock(genre, regler):
    """True om genredatan tydligt säger pop/hiphop/folk m.m. och inget rock-/metalord finns med
    ("Pop music", "Rap/Hip Hop", men inte "Pop-punk", "Rock / pop" eller "Rap rock")."""
    g = (genre or "").lower()
    if not g or any(w in g for w in regler.get("rock_genre_skydd", [])):
        return False
    return any(w in g for w in regler.get("icke_rock_genre_ord", []))


def ta_bort_icke_rock(nya_band):
    """Tar bort band som lades in i den här körningen men vars genre (efter berikningen) tydligt inte är
    rock/metal. Favoriter rörs aldrig. Banden läggs i uteslut_band så de inte kommer tillbaka."""
    kal, regler, fav = las(KAL), las(REGLER), favoriter()
    bort = [b for b in sorted(set(nya_band))
            if norm(b) not in fav and ar_icke_rock(kal["GN"].get(b), regler)]
    if not bort:
        return []
    for b in bort:
        kal["C"] = [c for c in kal["C"] if c["a"] != b]
        for m in kal.values():
            if isinstance(m, dict):
                m.pop(b, None)
        regler.setdefault("uteslut_band", []).append(b)
        print(f"Borttagen (genre ej rock/metal): {b}")
    skriv(KAL, kal)
    skriv(REGLER, regler)
    return bort


def cmd_auto(args):
    """Hela uppdateringen utan att fråga: hämta, status, rapport, lägg in alla kandidater
    (gränsfall också), hoppa över festivalspelningar, berika och bygg. Körs av GitHub Actions."""
    for fil in (AVISERING, AVISERING_JSON, AVISERING_HTML):
        if os.path.exists(fil):
            os.remove(fil)
    fore = las(KAL)
    spara_ogiltiga()
    if not kallor_farska():
        cmd_hamta(args)
    k = las(KALLOR)
    nya_band = []
    skriv_larm(k["fel"] + k.get("fest_fel", []))
    if len(k["fel"]) >= 2 or not k["evenemang"]:
        print("Ingen källa gick att hämta. Lägger inte till något den här gången.", file=sys.stderr)
    else:
        cmd_status(args)
        cmd_rapport(args)
        kand = las(KAND, [])
        fest = [c["id"] for c in kand if FESTIVALORD.search(f"{c['namn']} {c['arena']}")]
        med = [c["id"] for c in kand if c["id"] not in fest]
        if fest:
            cmd_hoppa(fest)
        nya_band = [c["band"][0] for c in kand if c["id"] in med]
        if med:
            cmd_lagg_till(med)
        with open(RAPPORT, "a", encoding="utf-8") as f:
            f.write(f"\n## Körning {dt.datetime.now().isoformat(timespec='minutes')}\n\n"
                    f"Inlagda automatiskt: {len(med)}. Festivalspelningar som hoppades över: {len(fest)}.\n")
            for c in kand:
                if c["id"] in med:
                    f.write(f"- {c['datum']} {c['band'][0]}, {c['stad']} ({c['arena']})\n")
        nya_f, uppd_f = cmd_festivaler(args)
        with open(RAPPORT, "a", encoding="utf-8") as f:
            f.write(f"Nya festivaler: {', '.join(nya_f) or 'inga'}. Utökad line-up: {', '.join(uppd_f) or 'ingen'}.\n")
        skriv_avisering(kand, med, nya_f)
    cmd_berika(args)
    if k.get("evenemang") and len(k["fel"]) < 2:
        for b in ta_bort_icke_rock([kanon(las(KAL), x) for x in nya_band]):
            with open(RAPPORT, "a", encoding="utf-8") as f:
                f.write(f"Genren visade att {b} inte är rock/metal, så bandet togs bort igen.\n")
    spara_nyheter(fore)
    cmd_bygg(args)
    skriv_mejl_html()


def cmd_testmejl(_args):
    """Skickar ett testmejl med riktiga poster ur kalendern (för att prova Resend och mallen)."""
    nyckel_, till = os.environ.get("RESEND_API_KEY"), os.environ.get("MAIL_TILL")
    if not nyckel_ or not till:
        sys.exit("Saknar hemligheten RESEND_API_KEY eller MAIL_TILL i repots inställningar.")
    kal = las(KAL)
    fav = favoriter()
    sv = [c for c in kal["C"] if c["co"] == "Sverige"]

    def post(c, status="Till salu"):
        return {"datum": c["i"], "band": [c["a"]], "alla": [c["a"]], "stad": c["c"], "arena": c["v"],
                "land": "Sverige", "status": status, "pris": None, "lank": c["u"]}
    favposter = [post(c) for c in sv if norm(c["a"]) in fav][:3]
    ovriga = [post(c) for c in sv if norm(c["a"]) not in fav][:3]
    skriv(AVISERING_JSON, {"fav": favposter, "sv": ovriga, "fest": ["Exempelfestivalen"]})
    skriv_mejl_html()
    body = {"from": "Konsertkalendern <onboarding@resend.dev>", "to": [till],
            "subject": "TESTMEJL: Nytt i kalendern",
            "html": open(AVISERING_HTML, encoding="utf-8").read()}
    req = urllib.request.Request("https://api.resend.com/emails", data=json.dumps(body).encode(),
                                 headers={"Authorization": f"Bearer {nyckel_}", "Content-Type": "application/json",
                                          "User-Agent": "konsertkalender"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            print("Resend svarade", r.status, r.read().decode()[:200])
    except urllib.error.HTTPError as e:
        sys.exit(f"Resend svarade {e.code}: {e.read().decode()[:400]}")
    finally:
        for fil in (AVISERING_JSON, AVISERING_HTML):
            if os.path.exists(fil):
                os.remove(fil)


KOMMANDON = {"auto": cmd_auto, "hamta": cmd_hamta, "rapport": cmd_rapport, "lyssnare": cmd_lyssnare,
             "lagg-till": cmd_lagg_till, "hoppa": cmd_hoppa, "berika": cmd_berika, "land-lyssnare": cmd_land_lyssnare, "festivaler": cmd_festivaler, "spellistor": cmd_spellistor, "status": cmd_status, "bygg": cmd_bygg, "allt": cmd_allt,
             "testmejl": cmd_testmejl}

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in KOMMANDON:
        sys.exit(__doc__)
    KOMMANDON[sys.argv[1]](sys.argv[2:])
