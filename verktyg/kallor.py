"""Hämtning av spelningar och festivaler (Live Nation, spelning.se, VEGA, Kafé de luxe, All Things Live, metalgigs.se, festivalsajter)."""
from html.parser import HTMLParser
import datetime as dt
import threading
import difflib
import hashlib
import json
import os
import math
import re
import sys
import time
import urllib.error, urllib.parse, urllib.request
from grund import DATA, IDAG, ISOLAND, KAL, KALLOR, LANDNAMN, REGLER, UA_HTML, VANTA, hamta_json, hamta_url, nat_slutprovat, NatUttomt, las, retry_after, norm, skriv, stad, tillfalligt, unika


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
    # 12 band eller fler är aldrig en vanlig konsert (Tons of Rock saknar både eget namn i line-upen och ordet festival).
    return len(lineup) >= 12 or (len(lineup) >= 8 and any(norm(b) == n for b in lineup)) or (len(lineup) >= 5 and bool(ord_))


_kallresultat = threading.local()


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
                    getattr(_kallresultat, "spelning", FESTIVALER_FRAN_SPELNING).append(spelning_festival(e))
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
            try:
                with hamta_url(req, timeout=30) as r:
                    html = r.read().decode("utf-8", "replace")
                break
            except urllib.error.HTTPError as e:
                if e.code != 429 or n == 1 or not tillfalligt(e):
                    raise
        if html is None:
            return None
        m = re.search(r'ticketUrl\\?"?:\\?"(https?://[^"\\]+)', html)
        return m.group(1) if m else None
    except Exception:  # noqa: BLE001
        return None


LN_SETT = {}  # domän -> antal evenemang som lästes (för källhälsan hos sajter som bara ger festivaler)


def hamta_livenation_sajt(sajt):
    """En Live Nation-sajt (livenation.se, .dk ...). Med "bara_festivaler" sparas bara festivaler:
    konserter i de länderna ska inte med, men källan läses och räknas för källhälsan."""
    ut = []
    sida = 1
    while True:
        q = urllib.parse.urlencode({"culture": sajt["culture"], "genres": sajt["genre"], "page": sida})
        d = hamta_json(f"https://www.{sajt['domän']}/__api/search/events?{q}")
        docs = d.get("documents") or []
        for e in docs:
            if e.get("isDeleted"):
                continue
            antal_lasta = getattr(_kallresultat, "ln_sett", LN_SETT)
            antal_lasta[sajt["domän"]] = antal_lasta.get(sajt["domän"], 0) + 1
            lineup = e.get("lineup") or []
            ven = e.get("venue") or {}
            festival = ar_livenation_festival(e["name"], [p["name"] for p in lineup])
            if sajt.get("bara_festivaler") and not festival:
                continue
            tickets = [t for t in (e.get("tickets") or []) if t.get("isVisible", True)]
            lank = next((t.get("ticketUrl") or t.get("url") for t in tickets
                         if t.get("ticketUrl") or t.get("url")), None)
            pris = next((f"{t['priceFrom']} {t.get('currencyCode', '')}".strip()
                         for t in tickets if t.get("priceFrom")), None)
            if festival:
                band = [p["name"] for p in lineup if norm(p["name"]) != norm(e["name"])]
                getattr(_kallresultat, "livenation", FESTIVALER_FRAN_LIVENATION).append({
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
    else:
        raise RuntimeError("Kafé de luxe: sidgränsen nåddes med fler sidor kvar")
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
    else:
        raise RuntimeError("All Things Live: sidgränsen nåddes och fler sidor kan finnas")
    return ut

def metalgigs_gig(slug):
    """En gigsida på metalgigs.se -> evenemang (schema.org MusicEvent i sidans JSON-LD), eller None."""
    html = festival_hamta_text(f"https://metalgigs.se/gig/{slug}")
    m = re.search(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)
    if not m:
        raise ValueError("MetalGigs: JSON-LD saknas")
    j = json.loads(m.group(1))
    if j.get("@type") != "MusicEvent" or not j.get("startDate") or "Cancelled" in (j.get("eventStatus") or ""):
        return None
    plats = j.get("location") or {}
    adr = plats.get("address") or {}
    band = unika([p["name"] for p in j.get("performer") or [] if p.get("name")]) or [j["name"]]
    off = j.get("offers") or {}
    if isinstance(off, list):
        off = off[0] if off else {}
    bilj = (off.get("url") or "").strip()
    tillg = off.get("availability") or ""
    return {
        "kalla": "metalgigs.se", "kalla_id": slug,
        "datum": j["startDate"][:10], "namn": j["name"], "band": band, "spotify": {},
        "land": LANDNAMN.get(adr.get("addressCountry"), adr.get("addressCountry")) or "Sverige",
        "stad": stad(adr.get("addressLocality")), "arena": plats.get("name") or adr.get("addressLocality") or "",
        "lat": None, "lon": None,
        "genrer": ["metal", "rock", "punk"],  # hela sajten är metal/rock/punk (bandens egna genrer anges inte)
        "status": "Slutsålt" if "SoldOut" in tillg else "Till salu" if "InStock" in tillg else "Okänd",
        "pris": f"{off['price']} {off.get('priceCurrency') or 'SEK'}" if off.get("price") else None,
        "biljett": bilj if bilj.startswith("http") else None,
        "lank": f"https://metalgigs.se/gig/{slug}",
    }


METALGIGS_CACHE_VERSION = 1
METALGIGS_CACHE_DAGAR = 7
METALGIGS_CACHE = os.path.join(DATA, "metalgigs_cache.json")


def metalgigs_fingeravtryck(html, slugs):
    """Startsidan har en maskinläsbar giglista. Läs JSON, aldrig JavaScript.
    Endast komplett, entydig lista får styra cacheträffar; annars vanlig hämtning."""
    for m in re.finditer(r'self\.__next_f\.push\((\[.*?\])\)</script>', html, re.S):
        try:
            data = json.loads(m.group(1))
            if len(data) < 2 or not isinstance(data[1], str):
                continue
            for n in re.finditer(r'"gigs"\s*:\s*\[', data[1]):
                rader, _ = json.JSONDecoder().raw_decode(data[1][n.end()-1:])
                poster = {}
                for rad in rader:
                    slug = rad["slug"]
                    if slug in poster or not all(k in rad for k in (
                            "title", "startsAt", "status", "ticketUrl", "priceMinOre", "headliners",
                            "support", "venueName", "city")):
                        raise ValueError("MetalGigs: ofullständig giglista")
                    poster[slug] = hashlib.sha256(json.dumps(rad, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
                if set(slugs) <= poster.keys():
                    return {slug: poster[slug] for slug in slugs}
        except (ValueError, TypeError, KeyError, AttributeError):
            continue
    return {}


def hamta_metalgigs(regler, cache=None):
    """Startsidans fingerprint används för att återanvända verifierade detaljposter.
    Nytt, ändrat eller minst sju dagar gammalt läses på nytt. Schemaändring ger full hämtning."""
    html = festival_hamta_text("https://metalgigs.se/")
    slugs = sorted(set(re.findall(r'href="/gig/([^"/]+)"', html)))
    if not slugs:
        raise ValueError("MetalGigs: inga giglänkar på startsidan")
    gamla = cache.get("poster", {}) if isinstance(cache, dict) and cache.get("version") == METALGIGS_CACHE_VERSION else {}
    finger = metalgigs_fingeravtryck(html, slugs)
    if not finger:
        print("MetalGigs: giglista saknas/har ändrats, hämtar detaljsidor som vanligt.")
    nya_cache = {}
    datum = IDAG.isoformat()
    gransen = (IDAG - dt.timedelta(days=METALGIGS_CACHE_DAGAR)).isoformat()
    from concurrent.futures import ThreadPoolExecutor

    def en(slug):
        gammal = gamla.get(slug, {})
        if (slug in finger and gammal.get("finger") == finger[slug]
                and "event" in gammal and gransen < gammal.get("datum", "") <= datum):
            return gammal["event"], None, gammal, True
        try:
            event = metalgigs_gig(slug)
            return event, None, {"finger": finger.get(slug), "datum": datum, "event": event}, False
        except Exception as e:  # noqa: BLE001
            return None, e, gammal, False

    with ThreadPoolExecutor(max_workers=3) as ex:
        res = list(ex.map(en, slugs))
    fel = [e for _, e, _, _ in res if e]
    if slugs and len(fel) > len(slugs) / 4:
        blockerad = next((e for e in fel if nat_slutprovat(e)), fel[0])
        raise RuntimeError(f"metalgigs.se: {len(fel)} av {len(slugs)} gigsidor gick inte att läsa ({fel[0]})") from blockerad
    if fel:
        varning = f"metalgigs.se: {len(fel)} av {len(slugs)} gigsidor gick inte att läsa"
        print(f"VARNING {varning}", file=sys.stderr)
        if hasattr(_kallresultat, "varningar"):
            _kallresultat.varningar.append(varning)
    for slug, (_, _, post, _) in zip(slugs, res):
        if post:
            nya_cache[slug] = post
    if cache is not None:
        cache.clear()
        cache.update({"version": METALGIGS_CACHE_VERSION, "poster": nya_cache})
    traffar = sum(traff for _, _, _, traff in res)
    print(f"MetalGigs: {traffar} cacheträffar, {len(slugs)-traffar} detaljposter att läsa")
    return [e for e, _, _, _ in res if e]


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


def festival_hamta_text(url, forsok=3, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": FESTIVAL_UA, "Accept": "text/html,application/json",
                                               "Accept-Language": "en,sv;q=0.8"})
    for n in range(forsok):
        try:
            with hamta_url(req, timeout=timeout) as r:
                return r.read().decode("utf-8", "ignore")
        except Exception as e:  # noqa: BLE001
            if n == forsok - 1:
                raise NatUttomt(f"{url}: {e}") from e
            if not tillfalligt(e):
                raise RuntimeError(f"{url}: {e}") from e
            if not (isinstance(e, urllib.error.HTTPError)
                    and (e.code == 429 or (e.code == 503 and retry_after(e) is not None))):
                time.sleep(retry_after(e) or VANTA[n])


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
    # Kort tålamod: en festivalsajt som inte svarar ska inte hålla upp hela uppdateringen, den prövas igen i morgon
    text = festival_hamta_text(k["url"], forsok=2, timeout=15)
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



def tickster_kod(url):
    """Kanonsk kod på Ticksters egna värdar."""
    try:
        u = urllib.parse.urlsplit(url or "")
        if u.scheme != "https" or u.hostname not in ("secure.tickster.com", "www.tickster.com", "tickster.com"):
            return None
        m = re.match(r"/(?:[a-z]{2}/)?([a-z0-9]{10,})(?:/|$)", u.path)
        return m.group(1) if m else None
    except ValueError:
        return None


def tickster_status(url):
    """Biljettstatus från Tickster-sidan (secure.tickster.com/<kod>).

    Sidan kräver en sessionscookie: första anropet sätter den, det andra hämtar produktlistan.
    Ger "Slutsålt" när alla biljettsorter är slutsålda, "Få biljetter kvar" när Tickster
    skriver det. Kontrollerad vid igenkänd produktlista utan varning, None vid fel eller okänd layout."""
    import http.cookiejar
    kod = tickster_kod(url)
    if not kod:
        return None
    oppnare = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    oppnare.addheaders = [("User-Agent", UA_HTML), ("Accept-Language", "sv-SE")]
    try:
        with hamta_url(f"https://secure.tickster.com/{kod}", timeout=30, oppnare=oppnare) as svar:
            svar.read()
        with hamta_url(f"https://secure.tickster.com/sv/{kod}/products", timeout=30, oppnare=oppnare) as svar:
            html = svar.read().decode("utf-8", "replace")
    except Exception:  # noqa: BLE001
        return None
    sorter = len(re.findall(r'id="quantity\d+"', html))
    etiketter = [re.sub(r"\s+", " ", t).strip().lower()
                 for t in re.findall(r'c-pill[^"]*"[^>]*>\s*<span>([^<]+)</span>', html)]
    if sorter and sum("slutsål" in t for t in etiketter) >= sorter:
        return "Slutsålt"
    if any(re.search(r"få (biljetter )?kvar|fåtal|nästan slutsål", t) for t in etiketter):
        return "Få biljetter kvar"
    return "Kontrollerad" if sorter else None


def geokoda_stader(kal, max_antal=25):
    """Koordinater (CO) för konserternas orter som saknar dem, via OpenStreetMap (Nominatim).

    Används av sajtens Nära mig-filter. Högst en fråga per sekund enligt Nominatims regler."""
    fore = dict(kal["CO"])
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
    if kal["CO"] != fore:
        # Spara koordinaterna i kalender.json, annars slås samma orter upp på nytt varje körning.
        fil = las(KAL)
        fil["CO"] = kal["CO"]
        skriv(KAL, fil)


ARENAKOORD = os.path.join(DATA, "arenakoordinater.json")  # handrättade platser, går före sökningarna
ARENAFORSOK = os.path.join(DATA, "arena_forsok.json")  # "arena|ort" -> datum då en arena utan träff senast prövades
OMPROVA_DAGAR = 30  # arenor utan träff prövas om först efter så här många dagar
OMPROVA_PER_KORNING = 10


def _las_fil(sokvag):
    try:
        with open(sokvag, encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def arenarattningar():
    """Handrättade koordinater: {"arenor": {"arena|ort": [lat, lon]}, "festivaler": {"namn": [lat, lon]}}."""
    d = _las_fil(ARENAKOORD)
    def giltig(v):
        return isinstance(v, list) and len(v) == 2 and all(isinstance(x, (int, float)) for x in v)
    return ({k: [round(v[0], 4), round(v[1], 4)] for k, v in (d.get("arenor") or {}).items() if giltig(v)},
            {k: [round(v[0], 4), round(v[1], 4)] for k, v in (d.get("festivaler") or {}).items() if giltig(v)})


def tillampa_rattningar(kal):
    """Lägger handrättade koordinater över VP (arenor) och FC (festivaler) i minnet inför bygget."""
    arenor, fest = arenarattningar()
    kal.setdefault("VP", {}).update(arenor)
    for namn, pos in fest.items():
        if any(f["n"] == namn for f in kal.get("F", [])):
            kal.setdefault("FC", {})[namn] = [pos]


def _inom(pos, mitt, km=40):
    lat, lon = pos
    return not mitt or math.hypot((lat - mitt[0]) * 111, (lon - mitt[1]) * 111 * math.cos(math.radians(lat))) <= km


def _photon(arena, stad, mitt):
    """Reservsökning via Photon (komoot.io, OpenStreetMap-data), med ortens koordinater som tyngdpunkt."""
    extra = {"lat": mitt[0], "lon": mitt[1]} if mitt else {}
    q = urllib.parse.urlencode(dict(extra, q=f"{arena} {stad}", limit=3))
    svar = hamta_json(f"https://photon.komoot.io/api/?{q}", forsok=1)
    time.sleep(1.1)
    for f in (svar or {}).get("features") or []:
        lon, lat = f["geometry"]["coordinates"][:2]
        if _inom((lat, lon), mitt):
            return [round(lat, 4), round(lon, 4)]
    return None


def _arena_pos(arena, stad, kod, mitt):
    """Första försöket: "arena, ort". Andra: bara arenans namn inom ca 0,3 grader från orten (ortsnamn skiljer
    sig ofta mellan svenska och OpenStreetMap, till exempel Köpenhamn/København). Sist Photon som reserv."""
    sok = [{"q": f"{arena}, {stad}"}]
    if mitt:
        d = 0.3
        sok.append({"q": arena, "bounded": 1,
                    "viewbox": f"{mitt[1] - d},{mitt[0] + d / 2},{mitt[1] + d},{mitt[0] - d / 2}"})
    for extra in sok:
        q = urllib.parse.urlencode(dict(extra, format="json", limit=1, countrycodes=kod))
        svar = hamta_json(f"https://nominatim.openstreetmap.org/search?{q}", forsok=1)
        time.sleep(1.1)
        if svar:
            lat, lon = float(svar[0]["lat"]), float(svar[0]["lon"])
            if _inom((lat, lon), mitt):
                return [round(lat, 4), round(lon, 4)]
    try:
        return _photon(arena, stad, mitt)
    except Exception:  # noqa: BLE001
        return None  # reserven får inte stoppa körningen


def geokoda_arenor(kal, max_antal=40, igen=False):
    """Koordinater (VP, nyckel "arena|ort") per arena via OpenStreetMap (Nominatim, Photon som reserv), så att
    kartan kan skilja spelningar på olika arenor i samma stad. Träffen måste ligga högst 40 km från ortens
    koordinater (CO), annars sparas null och arenan placeras på orten. Högst en fråga per sekund.
    Nya arenor först; arenor utan träff prövas om (högst 10 per körning) efter 30 dagar, datum i arena_forsok.json.
    Handrättade platser i arenakoordinater.json hoppas över. igen=True prövar alla arenor med null."""
    fil = las(KAL)
    vp = fil.setdefault("VP", {})
    rattade, _ = arenarattningar()
    forsok = _las_fil(ARENAFORSOK)
    gransdatum = (IDAG - dt.timedelta(days=OMPROVA_DAGAR)).isoformat()
    alla = sorted({(c["v"], c["c"], c["co"]) for c in fil["C"]
                   if c.get("v") and not re.search(r"flera|se orten|från |tba", c["c"] + c["v"], re.I)})
    nya = [t for t in alla if f"{t[0]}|{t[1]}" not in vp and f"{t[0]}|{t[1]}" not in rattade]
    gamla = [t for t in alla if f"{t[0]}|{t[1]}" in vp and not vp[f"{t[0]}|{t[1]}"]
             and f"{t[0]}|{t[1]}" not in rattade
             and (igen or forsok.get(f"{t[0]}|{t[1]}", "") <= gransdatum)]
    gamla.sort(key=lambda t: forsok.get(f"{t[0]}|{t[1]}", ""))
    kol = nya[:max_antal] + gamla[:max_antal if igen else OMPROVA_PER_KORNING]
    behandlade = 0
    for arena, stad, land in kol:
        nyckel = f"{arena}|{stad}"
        kod = next((k.lower() for k, v in ISOLAND.items() if v == land), "")
        try:
            pos = _arena_pos(arena, stad, kod, fil["CO"].get(stad))
        except Exception:  # noqa: BLE001
            time.sleep(1.1)
            continue  # nätfel: försök igen nästa körning
        if pos or nyckel not in vp or not vp[nyckel]:
            vp[nyckel] = pos
        if pos:
            forsok.pop(nyckel, None)
        else:
            forsok[nyckel] = IDAG.isoformat()
        behandlade += 1
    if behandlade:
        print(f"Arenakoordinater: {behandlade} behandlade ({sum(1 for v in vp.values() if v)} med träff av {len(vp)})")
        skriv(KAL, fil)
        skriv(ARENAFORSOK, dict(sorted(forsok.items())))
    kal["VP"] = fil["VP"]


def cmd_arenor(_args):
    """Koordinater för alla arenor som saknar dem (körs vid bygg i omgångar om 40)."""
    kal = las(KAL)
    geokoda_arenor(kal, max_antal=10**6, igen=True)


# ---------- kommandon ----------

FEST_ENDAST_NAMN = {}  # källnamn -> domän, för Live Nation-sajter med "bara_festivaler"
KALLNAMN = {"livenation.se": "Live Nation SE", "livenation.dk": "Live Nation DK", "livenation.no": "Live Nation NO",
            "livenation.fi": "Live Nation FI", "livenation.de": "Live Nation DE", "livenation.nl": "Live Nation NL",
            "livenation.be": "Live Nation BE", "livenation.pl": "Live Nation PL", "livenation.co.uk": "Live Nation UK",
            "livenation.fr": "Live Nation FR", "livenation.es": "Live Nation ES", "livenation.it": "Live Nation IT",
            "livenation.at": "Live Nation AT", "livenation.cz": "Live Nation CZ", "spelning.se": "spelning.se",
            "vega.dk": "VEGA", "kafedeluxe.se": "Kafé de luxe", "allthingslive.se": "All Things Live",
            "metalgigs.se": "metalgigs.se"}
OMFORSOK_KALLA = 60  # sekunder innan en källa som fallerat helt provas en gång till


class _IngenOmdirigering(urllib.request.HTTPRedirectHandler):
    """Nyckelparet skickas aldrig vidare till en annan adress."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


BILLETTO_UNDERKAT = {"rock": "Rock", "metal": "Metal", "alternative": "Alternativ rock"}


def billetto_band(titel, arena, headliners):
    """Prioritera artistlistan. Rensa bara tydliga platstillägg i reservnamnet."""
    namn = [(h.get("name") or "").strip() for h in headliners]
    band = unika([n for n in namn if n])
    if band:
        return band

    arena = " ".join(arena.split())
    if arena:
        # Matcha hela arenan så att t.ex. ett bindestreck i bandnamnet bevaras.
        slut = r"(?:\s*[\|@]\s*|\s+(?:[-–—]|på|at)\s+)" + re.escape(arena) + r"$"
        titel = re.sub(slut, "", titel, flags=re.I).strip() or titel
    # & kan ingå i ett bandnamn. Dela bara vid uttryckligt angiven support.
    delar = re.split(r"\s+\+\s+support\s*:?\s+", titel, flags=re.I)
    return unika(delar)


def hamta_billetto(regler, domaner=("billetto.se", "billetto.dk")):
    """Billetto (billetto.se och billetto.dk) via det publika API:et. Nyckelparet läses ur
    BILLETTO_API_KEY och BILLETTO_API_SECRET; saknas det hoppas källan över utan fel.

    Bara musik i underkategorierna rock, metal och alternativ tas med. Datum görs om till svensk tid
    och nycklarna skickas aldrig till en annan adress (ingen omdirigering)."""
    nyckel, hemlighet = os.environ.get("BILLETTO_API_KEY"), os.environ.get("BILLETTO_API_SECRET")
    if not nyckel or not hemlighet:
        print("Billetto: nyckelparet saknas, hoppar över källan.", file=sys.stderr)
        return []
    from zoneinfo import ZoneInfo
    stockholm = ZoneInfo("Europe/Stockholm")
    opener = urllib.request.build_opener(_IngenOmdirigering)
    ut = []
    for domän in domaner:
        url = f"https://{domän}/api/v3/public/events?limit=100"
        for _ in range(10):  # högst 1000 evenemang per domän
            req = urllib.request.Request(url, headers={"Api-Keypair": f"{nyckel}:{hemlighet}", "Accept": "application/json"})
            with hamta_url(req, timeout=30, oppnare=opener) as svar:
                d = json.loads(svar.read(5_000_001))
            for e in d.get("data") or []:
                kat = e.get("categorization") or {}
                genre = BILLETTO_UNDERKAT.get(kat.get("subcategory")) if kat.get("category") == "music" else None
                if not genre or not e.get("startdate"):
                    continue
                plats = e.get("location") or {}
                land = {"SE": "Sverige", "DK": "Danmark"}.get((plats.get("country_code") or "").upper())
                if not land:
                    continue
                start = dt.datetime.fromisoformat(e["startdate"].replace("Z", "+00:00")).astimezone(stockholm)
                datum = start.date().isoformat()
                if datum < IDAG.isoformat():
                    continue
                titel = re.sub(r"\s+", " ", e.get("title") or "").strip()
                if not titel:
                    continue
                koord = plats.get("coordinates") or {}
                pris = e.get("minimum_price") or {}
                belopp = pris.get("amount_in_cents")
                ut.append({
                    "kalla": domän, "kalla_id": f"{domän}-{e['id']}",
                    "datum": datum, "namn": titel,
                    "band": billetto_band(titel, plats.get("location_name") or "",
                                          (e.get("headliners") or {}).get("data") or []),
                    "spotify": {},
                    "land": land, "stad": plats.get("city") or "",
                    "arena": plats.get("location_name") or "",
                    "lat": koord.get("latitude"), "lon": koord.get("longitude"),
                    "genrer": [genre],
                    "status": "Till salu" if e.get("availability") else "Slutsålt",
                    "pris": f"{belopp / 100:.0f} {pris.get('currency')}" if isinstance(belopp, int) and pris.get("currency") else None,
                    "biljett": e.get("branded_url") or e.get("url"),
                    "lank": e.get("url") or f"https://{domän}/",
                })
            nasta = d.get("next_url")
            if not d.get("has_more") or not nasta:
                break
            # API-svaret får aldrig styra nyckelparet till en annan värd.
            sida = urllib.parse.urlsplit(urllib.parse.urljoin(url, nasta))
            if sida.scheme != "https" or sida.netloc.lower() != domän:
                raise ValueError("Billetto gav en otillåten adress för nästa sida")
            url = sida.geturl()
        else:
            raise RuntimeError(f"{domän}: sidgränsen nåddes med fler sidor kvar")
    return ut


NORTIC_CACHE = os.path.join(DATA, "nortic_cache.json")


def hamta_nortic(_regler):
    import nortic

    try:
        cache = las(NORTIC_CACHE, {}) or {}
    except (OSError, ValueError):
        cache = {}
    ut, ny_cache, varningar = nortic.hamta(cache)
    skriv(NORTIC_CACHE, ny_cache)
    if hasattr(_kallresultat, "varningar"):
        _kallresultat.varningar.extend(varningar)
    return ut


TICKSTER_LISTCACHE = os.path.join(DATA, "tickster_listcache.json")


def hamta_tickster(regler):
    from grund import BAND
    from tickster import hamta_tickster as hamta

    try:
        cache = las(TICKSTER_LISTCACHE, {}) or {}
    except (OSError, ValueError):
        cache = {}
    if not isinstance(cache, dict):
        cache = {}
    ut, antal, fel = hamta(regler, cache, las(KAL), las(BAND, {}) or {})
    skriv(TICKSTER_LISTCACHE, cache)
    getattr(_kallresultat, "ln_sett", LN_SETT)["tickster.com"] = antal
    if fel:
        varning = f"Tickster: {len(fel)} detaljfel (första: {fel[0]})"
        print(f"VARNING {varning}", file=sys.stderr)
        if hasattr(_kallresultat, "varningar"):
            _kallresultat.varningar.append(varning)
    return ut


TICKSTER_DUMP = "https://api.tickster.com/sv/api/1.0/events/dump/upcoming"


def _hamta_tickster(url, nyckel):
    req = urllib.request.Request(url, headers={"x-api-key": nyckel, "Accept": "application/json"})
    with urllib.request.build_opener(_IngenOmdirigering).open(req, timeout=60) as svar:
        raw = svar.read(50_000_001)
    if raw[:2] == b"\x1f\x8b":
        import gzip
        raw = gzip.decompress(raw)
    return json.loads(raw)


# Koder från Ticksters dump -> biljettstatus, för varje evenemang i dumpen (sparas i kallor.json av cmd_hamta).
TICKSTER_STATUS = {}
ROCKTAGG = re.compile(r"(metal|punk|rock|hardcore|metalcore|deathcore|grindcore|grunge|stoner|doom)$")


def tickster_lagerstatus(e):
    """Biljettstatus ur dumpens biljettsorter. "Undefined" säger inget om lagret och räknas inte."""
    if re.search(r"\b(utsåld|utsålt|slutsåld|slutsålt)\b", e.get("name") or "", re.I):
        return "Slutsålt"
    lager = {g.get("stockStatus") for g in e.get("goods") or [] if g.get("type") in ("ticket", "package")}
    if lager & {"InStock", "Available"}:
        return "Till salu"
    if "FewLeft" in lager:
        return "Få biljetter kvar"
    return "Slutsålt" if "SoldOut" in lager else "Okänd"


def tickster_genrer(taggar, regler):
    """Arrangörens fria taggar -> genreord. Bara ord som slutar på en genre räknas, så att t.ex. lokalen
    "rockfickan" inte blir rock. Tom lista när ingen tagg säger rock, metal eller punk."""
    rena = [re.sub(r"[^a-zåäöæø&]", "", str(t).lower()) for t in taggar or []]
    rock = [t.replace("hårdrock", "hard rock").replace("hardrock", "hard rock") for t in rena if ROCKTAGG.search(t)]
    if not rock:
        return []
    mjuka = {re.sub(r"[^a-zåäöæø&]", "", m) for m in regler.get("mjuka_genre_ord", [])} | {"pop"}
    return unika(rock) + [t for t in dict.fromkeys(rena) if t in mjuka]


def hamta_tickster_api(regler, kal=None):
    """Tickster via dagens dump (ett anrop per dygn, alla kommande evenemang).

    Två sorters träffar: band som redan finns i kalendern, och okända artister när arrangörens taggar säger
    rock, metal eller punk. De okända går vidare till det vanliga urvalet (lyssnargräns, tribute m.m.).
    Artisterna tas ur spotifyArtists i första hand. performers är fritext (t.ex. "Meat Loaf" på en hyllningskväll)
    och räcker bara för band vi redan känner till.
    Träffarna skickas som vanliga källposter, och sla_ihop fyller i pris och biljettlänk där de saknas.
    Nyckeln läses ur TICKSTER_API_KEY; saknas den hoppas källan över utan fel."""
    TICKSTER_STATUS.clear()
    nyckel = os.environ.get("TICKSTER_API_KEY")
    if not nyckel:
        print("Tickster API: nyckeln saknas, hoppar över källan.", file=sys.stderr)
        return []
    from kvalitet import event_id
    from zoneinfo import ZoneInfo
    stockholm = ZoneInfo("Europe/Stockholm")
    kal = kal if kal is not None else las(KAL)
    kanda = {}
    for c in kal.get("C") or []:
        a = (c.get("a") or "").strip()
        if a and norm(a):
            kanda.setdefault(norm(a), a)
    index = _hamta_tickster(TICKSTER_DUMP, nyckel)
    dump = _hamta_tickster(index["uri"], nyckel)
    venues = {v.get("id"): v for v in dump.get("venues") or []}
    ut, okanda = [], 0
    for e in dump.get("events") or []:
        status = tickster_lagerstatus(e)
        if status != "Okänd":
            for u in (e.get("shopUri"), e.get("infoUri")):
                if (eid := event_id(u)) and eid[0] == "tickster":
                    TICKSTER_STATUS[eid[1]] = status
        if not e.get("published", True) or any(w in (e.get("eventState") or "").lower() for w in ("cancel", "avlys", "inställ")):
            continue
        if not e.get("start"):
            continue
        datum = dt.datetime.fromisoformat(e["start"].replace("Z", "+00:00")).astimezone(stockholm).date().isoformat()
        if datum < IDAG.isoformat():
            continue
        plats = venues.get(e.get("venueId")) or {}
        land = ISOLAND.get((plats.get("country") or "").upper())
        if not land:
            continue
        namn = " ".join((e.get("name") or "").split())
        spotify = {x["name"].strip(): x.get("id") for x in e.get("spotifyArtists") or []
                   if isinstance(x, dict) and (x.get("name") or "").strip()}
        artister = unika(list(spotify) or [a.strip() for a in e.get("performers") or [] if isinstance(a, str) and a.strip()])
        nt = norm(namn)
        traffar = unika([kanda[norm(a)] for a in artister if norm(a) in kanda] + ([kanda[nt]] if nt in kanda and len(nt) >= 4 else []))
        genrer = tickster_genrer(e.get("tags"), regler)
        if traffar:
            band = traffar
        # Samlingsposter har delarna som egna evenemang. Artisten ska stå i evenemangets namn: annars är det oftast en
        # festivaldag, där taggarna gäller festivalen och inte artisten (Röyksopp på Lyse Netter, taggad rock).
        elif genrer and spotify and not e.get("childEvents") and any(norm(a) and norm(a) in nt for a in spotify):
            band = artister
            okanda += 1
        else:
            continue
        priser = [g.get("price") or {} for g in e.get("goods") or []]
        belopp = []
        for p in priser:  # dumpen skickar priset som text, t.ex. "595"
            try:
                if float(p["includingVat"]) > 0:  # 0 är en platshållare, inte fri entré
                    belopp.append(float(p["includingVat"]))
            except (KeyError, TypeError, ValueError):
                pass
        valuta = next((p.get("currency") for p in priser if p.get("currency")), None)
        geo = plats.get("geo") or {}
        ut.append({
            "kalla": "Tickster API", "kalla_id": str(e.get("id")),
            "datum": datum, "namn": namn, "band": band,
            "spotify": {n: i for n, i in spotify.items() if i and n in band},
            "land": land, "stad": plats.get("city") or "", "arena": plats.get("name") or "",
            "lat": geo.get("latitude"), "lon": geo.get("longitude"),
            "genrer": genrer,
            "status": status,
            "pris": f"{min(belopp):.0f} {valuta}" if belopp and valuta else None,
            "biljett": e.get("shopUri") or e.get("infoUri"),
            "lank": e.get("infoUri") or e.get("shopUri") or "https://www.tickster.com/",
        })
    print(f"Tickster API: {len(ut) - okanda} med kända band, {okanda} nya via taggar, status för {len(TICKSTER_STATUS)} koder")
    return ut


def nyligen_hamtad(namn, dagar, halsa=None):
    """True om källan lästes utan fel för mindre än så många dagar sedan (kallhalsa.json)."""
    h = las(KALLHALSA, []) if halsa is None else halsa
    try:
        senast = dt.datetime.fromisoformat(h[-1]["senast_ok"][namn])
    except (IndexError, KeyError, TypeError, ValueError):
        return False
    # Ett halvt dygns marginal, för körningen startar inte på samma minut varje dag.
    return dt.datetime.now() - senast < dt.timedelta(days=dagar, hours=-12)


def kallor_att_hamta(regler, metalgigs_cache=None):
    """(namn, funktion) för varje källa. Live Nation SE och DK hämtas var för sig,
    så att ett fel på den ena inte tar bort den andra."""
    glesa = {s["domän"]: s["var_dag"] for s in regler["livenation"] if s.get("var_dag")}
    doman = [d for d in dict.fromkeys(s["domän"] for s in regler["livenation"])
             if not (d in glesa and nyligen_hamtad(KALLNAMN.get(d, d), glesa[d]))]
    FEST_ENDAST_NAMN.clear()
    FEST_ENDAST_NAMN.update({KALLNAMN.get(s["domän"], s["domän"]): s["domän"]
                             for s in regler["livenation"] if s.get("bara_festivaler")})
    ut = [(KALLNAMN.get(d, d), lambda r, d=d: [e for s in r["livenation"] if s["domän"] == d
                                                for e in hamta_livenation_sajt(s)])
          for d in doman]
    if regler.get("nortic", False):
        ut.append(("Nortic", hamta_nortic))
    if regler.get("tickster", True) and "Sverige" in regler.get("lander", ["Sverige"]):
        ut.append(("Tickster SE", hamta_tickster))
    return ut + [("spelning.se", hamta_spelning), ("VEGA", hamta_vega), ("Kafé de luxe", hamta_kafedeluxe),
                 ("All Things Live", hamta_allthingslive), ("metalgigs.se", lambda r: hamta_metalgigs(r, metalgigs_cache)),
                 ("Billetto SE", lambda r: hamta_billetto(r, ("billetto.se",))),
                 ("Tickster API", lambda r: hamta_tickster_api(r))]


def cmd_hamta(_args):
    regler = las(REGLER)
    alla, fel, antal, tider, forsok_per = [], [], {}, {}, {}
    try:
        metalgigs_cache = las(METALGIGS_CACHE, {}) or {}
    except (OSError, ValueError, AttributeError):
        metalgigs_cache = {}
    if not isinstance(metalgigs_cache, dict):
        metalgigs_cache = {}

    def hamta_kalla(kalla):
        namn, f = kalla
        start = time.time()
        for forsok in (1, 2):
            forsok_per[namn] = forsok
            tider[namn] = None
            _kallresultat.spelning, _kallresultat.livenation, _kallresultat.ln_sett, _kallresultat.varningar = [], [], {}, []
            try:
                ut = f(regler)
                tider[namn] = round(time.time() - start, 1)
                return namn, ut, None, _kallresultat.spelning, _kallresultat.livenation, _kallresultat.ln_sett, _kallresultat.varningar
            except Exception as e:  # noqa: BLE001
                tider[namn] = round(time.time() - start, 1)
                if forsok == 1 and not nat_slutprovat(e):
                    print(f"{namn} svarade inte ({e}). Provar igen om {OMFORSOK_KALLA} s.", file=sys.stderr)
                    time.sleep(OMFORSOK_KALLA)
                    continue
                print(f"FEL {namn}: {e}", file=sys.stderr)
                return namn, None, e, [], [], {}, []

    from concurrent.futures import ThreadPoolExecutor
    kallor = kallor_att_hamta(regler, metalgigs_cache)
    with ThreadPoolExecutor(max_workers=len(kallor) + 1) as ex:  # olika sajter, så de kan hämtas samtidigt
        fest_jobb = ex.submit(hamta_festivalsajter, regler, las(KAL))
        resultat = list(ex.map(hamta_kalla, kallor))
    festivaler_spelning, festivaler_livenation = [], []
    for namn, r, e, spelning_festivaler, livenation_festivaler, ln_sett, varningar in resultat:
        fel.extend(varningar)
        LN_SETT.update(ln_sett)
        festivaler_spelning.extend(spelning_festivaler)
        festivaler_livenation.extend(livenation_festivaler)
        if e is not None:
            fel.append(f"{namn}: {e}")
        if r is None:
            antal[namn] = None
            continue
        antal[namn] = LN_SETT.get("tickster.com", 0) if namn == "Tickster SE" else len(r)
        if namn in FEST_ENDAST_NAMN:  # ger bara festivaler: räkna lästa evenemang, 0 festivaler är normalt
            antal[namn] = LN_SETT.get(FEST_ENDAST_NAMN[namn], 0)
            print(f"{namn}: {antal[namn]} lästa, {len(r)} sparade")
            if not antal[namn]:
                fel.append(f"{namn}: 0 evenemang (har sidan ändrats?)")
            continue
        print(f"{namn}: {len(r)} evenemang")
        if not antal[namn]:
            fel.append(f"{namn}: 0 evenemang (har sidan ändrats?)")
        alla += r
    print(f"Festivaler från spelning.se: {len(festivaler_spelning)}")
    try:
        sajter, sajt_fel = fest_jobb.result()
    except Exception as e:  # noqa: BLE001
        sajter, sajt_fel = [], [f"Festivalsajterna: {e}"]
    print(f"Festivalernas egna sajter: {len(sajter)} av {len(regler.get('festivalsajter', []))} lästes"
          + "".join(f"\n  FEL {x}" for x in sajt_fel), file=sys.stderr if sajt_fel else sys.stdout)
    antal["Festivalsajter"] = len(sajter)
    skriv(KALLOR, {"hamtad": dt.datetime.now().isoformat(timespec="minutes"), "fel": fel, "evenemang": alla,
                   "festivaler": festivaler_spelning + list({(f["kalla"], f["kalla_id"]): f for f in festivaler_livenation}.values()),
                   "festivalsajter": sajter, "fest_fel": sajt_fel,
                   "antal": antal, "tickster_status": dict(TICKSTER_STATUS)})
    if metalgigs_cache:
        skriv(METALGIGS_CACHE, metalgigs_cache)
    spara_halsa(antal, tider, forsok_per)


KALLHALSA = os.path.join(DATA, "kallhalsa.json")


def spara_halsa(antal, tider=None, forsok=None):
    """Antal evenemang per källa för de senaste körningarna (kallhalsa.json), så att en källa
    som plötsligt ger mycket färre syns i nyhetsbrevet. Dessutom körtid (s), antal försök och
    senaste lyckade hämtning per källa. rapport.py lägger till "statistik" (unika bidrag m.m.)."""
    h = las(KALLHALSA, [])
    nu = dt.datetime.now().isoformat(timespec="minutes")
    senast = dict(h[-1].get("senast_ok") or {}) if h else {}
    senast.update({n: nu for n, a in antal.items() if a})  # bara källor som gav något räknas som lyckade
    h.append({"datum": nu, "antal": antal, "tid": tider or {}, "forsok": forsok or {}, "senast_ok": senast})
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
