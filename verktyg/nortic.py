"""Nortic: publik webbplatskarta och JSON-LD, med beständig, begränsad cache."""
import datetime as dt
import json
import re
import time
import urllib.error
import urllib.request
import urllib.robotparser
import xml.etree.ElementTree as ET
from html.parser import HTMLParser

from grund import IDAG, LANDNAMN, UA_BOT, retry_after, stad, unika

VARD = "https://tickets.nortic.se"
SITEMAP = VARD + "/sitemap-events.xml"
MAX_DETALJER = 180
MAX_SEKUNDER = 150
MAX_BYTE = 5_000_000
CACHE_VERSION = 1
EVENT_URL = re.compile(r"https://tickets\.nortic\.se/ticket/event/([0-9]+)\Z")


class _IngenOmdirigering(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class _Sida(HTMLParser):
    def __init__(self):
        super().__init__()
        self.data = []
        self.taggar = []
        self.typ = None
        self.text = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "script" and a.get("type") == "application/ld+json":
            self.typ = "json"
        elif tag == "a" and "n-chip" in a.get("class", "").split():
            self.typ = "tagg"
        else:
            return
        self.text = []

    def handle_data(self, data):
        if self.typ:
            self.text.append(data)

    def handle_endtag(self, tag):
        if (tag, self.typ) == ("script", "json"):
            self.data.append(json.loads("".join(self.text)))
        elif (tag, self.typ) == ("a", "tagg"):
            self.taggar.append(" ".join("".join(self.text).split()))
        else:
            return
        self.typ = None


def las_sitemap(xml):
    rot = ET.fromstring(xml)
    if rot.tag.rsplit("}", 1)[-1] != "urlset":
        raise ValueError("Nortic: oväntad sitemap")
    poster = {}
    for nod in rot.findall("{*}url"):
        url = nod.findtext("{*}loc", "")
        if EVENT_URL.fullmatch(url):
            poster[url] = nod.findtext("{*}lastmod", "")
    if not poster:
        raise ValueError("Nortic: inga evenemang i sitemap")
    return poster


def las_evenemang(html, url):
    """En eventsida kan ha flera föreställningar. Behåll varje faktisk datum/arena."""
    sida = _Sida()
    sida.feed(html)
    grupper = []
    for data in sida.data:
        grupper.extend(data if isinstance(data, list) else data.get("@graph", [data]))
    events = [j for j in grupper if isinstance(j, dict) and
              j.get("@type") in ("Event", "MusicEvent")]
    if not events:
        raise ValueError("Nortic: JSON-LD saknar event")
    ut = []
    for j in events:
        # Konsert-taggen är Nortics kategorisering; musik-event accepteras också.
        if (j["@type"] != "MusicEvent"
                and not str(j.get("description", "")).startswith("[Konsert]")
                and not any(t.casefold() == "konsert" for t in sida.taggar)):
            continue
        if "Cancelled" in str(j.get("eventStatus", "")):
            continue
        datum = dt.date.fromisoformat(j["startDate"][:10]).isoformat()
        if datum < IDAG.isoformat():
            continue
        plats = j.get("location") or {}
        adr = plats.get("address") or {}
        ort = stad(adr.get("addressLocality"))
        land = LANDNAMN.get(adr.get("addressCountry"), adr.get("addressCountry"))
        titel = " ".join(j["name"].split())
        arena = (plats.get("name") or "").strip()
        if ort and arena.endswith(" - " + ort):
            arena = arena[:-(len(ort) + 3)]
        if not (ort and land and titel and arena):
            raise ValueError("Nortic: saknar namn, plats eller land")
        perf = j.get("performer") or []
        if isinstance(perf, dict):
            perf = [perf]
        band = unika([p["name"] for p in perf if isinstance(p, dict) and p.get("name")])
        if not band:
            # Dela bara explicit '+'; '&' kan vara del av ett artistnamn.
            namn = re.sub(r"\s+\d{1,2}/\d{1,2}$", "", titel)
            # Ett explicit festivalnamn före lodstreck är inte artistnamnet.
            if " | " in namn and re.search(r"\bfest(?:ival)?\b", namn.split(" | ", 1)[0], re.I):
                namn = namn.split(" | ", 1)[1]
            band = unika([b.strip() for b in re.split(r"\s+\+\s+", namn) if b.strip()])
        if not band:
            raise ValueError("Nortic: saknar artist")
        off = j.get("offers") or {}
        if isinstance(off, list):
            off = off[0] if off else {}
        tillg = str(off.get("availability", ""))
        # Spara inte checkout-länkar. Den publika eventsidan är biljettlänken.
        pris = off.get("price")
        ut.append({
            "kalla": "nortic.se", "kalla_id": f"{EVENT_URL.fullmatch(url)[1]}-{datum}-{ort}-{arena}",
            "datum": datum, "namn": titel, "band": band, "spotify": {},
            "land": land, "stad": ort, "arena": arena, "lat": None, "lon": None,
            "genrer": unika([t for t in sida.taggar if t and t.casefold() != "konsert"]),
            "status": "Slutsålt" if "SoldOut" in tillg else "Till salu" if "InStock" in tillg else "Okänd",
            "pris": f"{pris} {off['priceCurrency']}" if pris is not None and off.get("priceCurrency") else None,
            "lank": url, "biljett": url,
        })
    return ut


def hamta(cache, max_detaljer=MAX_DETALJER, max_sekunder=MAX_SEKUNDER):
    """Förnya ändrade poster, behåll tidigare resultat vid fel. Aldrig en stor engångsskrapning."""
    if not isinstance(cache, dict) or cache.get("version") != CACHE_VERSION:
        cache = {}
    raw = cache.get("poster", {})
    if not isinstance(raw, dict):
        raw = {}
    poster = {u: p for u, p in raw.items()
              if EVENT_URL.fullmatch(u) and isinstance(p, dict)
              and isinstance(p.get("events"), list)
              and all(isinstance(e, dict) and isinstance(e.get("datum"), str) for e in p["events"])}
    varningar = []
    start = time.monotonic()
    idag = IDAG.isoformat()
    try:
        vila_till = max(0, float(cache.get("vila_till", 0)))
    except (TypeError, ValueError, OverflowError):
        vila_till = 0

    def resultat():
        ut = [e for p in poster.values() for e in p["events"] if e["datum"] >= idag]
        ny = {"version": CACHE_VERSION, "poster": poster}
        if vila_till > time.time():
            ny["vila_till"] = vila_till
        return ut, ny, varningar

    if vila_till > time.time():
        varningar.append("Nortic: väntar enligt tidigare HTTP-svar; inga anrop")
        return resultat()

    def registrera_vila(e):
        nonlocal vila_till
        if isinstance(e, urllib.error.HTTPError) and e.code in (403, 429, 503):
            # Även en ny GitHub-run respekterar serverns Retry-After.
            vila_till = time.time() + max(3600, retry_after(e) or 0)

    senast = [None]
    paus = 1.0
    opener = urllib.request.build_opener(_IngenOmdirigering)

    def las(url):
        if senast[0] is not None:
            time.sleep(max(0, paus - (time.monotonic() - senast[0])))
        senast[0] = time.monotonic()
        req = urllib.request.Request(url, headers={"User-Agent": UA_BOT})
        with opener.open(req, timeout=12) as svar:
            data = svar.read(MAX_BYTE + 1)
        if len(data) > MAX_BYTE:
            raise ValueError("Nortic: för stort svar")
        return data

    try:
        robot = urllib.robotparser.RobotFileParser()
        robot.parse(las(VARD + "/robots.txt").decode("utf-8").splitlines())
        takt = robot.request_rate(UA_BOT)
        paus = max(1.0, robot.crawl_delay(UA_BOT) or 0,
                   takt.seconds / takt.requests if takt and takt.requests else 0)
        if paus >= max_sekunder:
            raise ValueError("Nortic: robots.txt kräver längre paus än tidsbudgeten")
        if not robot.can_fetch(UA_BOT, SITEMAP):
            raise ValueError("Nortic: sitemap spärrad av robots.txt")
        karta = las_sitemap(las(SITEMAP))
    except Exception as e:
        # Inga omförsök när sajten nekar åtkomst. Återanvänd cache och larma.
        registrera_vila(e)
        varningar.append(f"Nortic: sitemap/robots kunde inte läsas ({e})")
        karta = None

    antal = 0
    if karta is not None:
        # Varje URL finns kvar tills den faktiskt har kontrollerats. En halv
        # kvot går till de äldsta väntande för att gammal backlog inte ska svälta.
        poster = {u: p for u, p in poster.items() if u in karta}
        granska = []
        for u, mod in karta.items():
            p = poster.get(u, {})
            try:
                alder = (IDAG - dt.date.fromisoformat(p.get("kontrollerad", ""))).days
            except (TypeError, ValueError):
                alder = 9999
            if not p or p.get("lastmod") != mod or alder >= (30 if mod else 7):
                granska.append(u)
        nya = sorted(granska, key=lambda u: karta[u], reverse=True)
        gamla = sorted(granska, key=lambda u: poster.get(u, {}).get("kontrollerad", ""), reverse=False)
        # Varva nyast ändrade med tidigare okontrollerade.
        ko = list(dict.fromkeys(u for par in zip(nya, gamla) for u in par))
        fel = 0
        for url in ko:
            if antal >= max_detaljer or time.monotonic() - start >= max_sekunder:
                break
            if not robot.can_fetch(UA_BOT, url):
                varningar.append("Nortic: en eventsida spärrad av robots.txt; avbryter")
                break
            antal += 1
            try:
                events = las_evenemang(las(url).decode("utf-8", "replace"), url)
                poster[url] = {"lastmod": karta[url], "kontrollerad": idag, "events": events}
            except Exception as e:
                fel += 1
                registrera_vila(e)
                if isinstance(e, urllib.error.HTTPError) and e.code in (403, 429, 503):
                    varningar.append(f"Nortic: HTTP {e.code}; avbryter till nästa körning")
                    break
                if fel >= 3:
                    varningar.append(f"Nortic: tre detaljfel; avbryter ({e})")
                    break
        kvar = len(granska) - antal + fel
        if fel:
            varningar.append(f"Nortic: {fel} detaljsidor kunde inte läsas")
        if kvar:
            print(f"Nortic: {kvar} poster väntar på kontroll (begränsad hämtning)")
        print(f"Nortic: {len(karta)} länkar, {antal} detaljanrop, {len(poster)} cacheposter, {kvar} kvar")
    return resultat()
