"""Ticksters publika svenska tagglistor och verifierade evenemangsdetaljer."""

import datetime as dt
import html
import re
import time
from html.parser import HTMLParser
from urllib.parse import quote, unquote, urljoin, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from urllib.robotparser import RobotFileParser

from grund import IDAG, UA_BOT, NatUttomt, hamta_url, norm, stad, unika
from kvalitet import event_id

HOST = "https://www.tickster.com"
TAGGAR = (
    "metal",
    "-rock",
    "hårdrock",
    "metalcore",
    "death-metal",
    "black-metal",
    "heavy-metal",
    "post-metalcore",
    "thrash-metal",
    "power-metal",
    "hardrock",
    "punk",
    "indierock",
    "punkrock",
)
SIDSTORLEK = 100
BUDGET = 72.0
MAX_LISTANROP = 45
CACHE_VERSION = 1
CACHE_DAGAR = 30
EVENT = re.compile(r"/se/sv/events/([a-z0-9]+)/([0-9]{4}-[0-9]{2}-[0-9]{2})/[^/]+/?$")


class IngenOmdirigering(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def text(s):
    return " ".join((s or "").split())


class Lista(HTMLParser):
    """Läs enbart data i kort med matchande evenemangs-ID."""

    def __init__(self):
        super().__init__()
        self.poster = {}
        self.kod = None
        self.falt = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        klasser = (a.get("class") or "").split()
        if tag == "div" and "c-tile" in klasser:
            self.kod = (a.get("data-requestcode") or "").lower()
            self.falt = None
            if self.kod:
                if self.kod in self.poster:
                    raise ValueError("Tickster: dubblerat kort")
                self.poster[self.kod] = {
                    "titel": "",
                    "plats": "",
                    "biljett": "",
                    "lank": "",
                }
        if not self.kod:
            return
        p = self.poster[self.kod]
        if tag == "h2" and "c-tile__title" in klasser:
            self.falt = ("h2", "titel")
        if tag == "span" and "c-tile__label" in klasser:
            self.falt = ("span", "plats")
        if tag == "a":
            u = urlsplit(urljoin(HOST, a.get("href") or ""))
            m = EVENT.fullmatch(u.path)
            if (
                u.scheme == "https"
                and u.netloc == "www.tickster.com"
                and m
                and m[1] == self.kod
            ):
                p["lank"] = HOST + u.path
                p["datum"] = m[2]
            if (
                (a.get("data-eventrequestcode") or "").lower() == self.kod
                and u.scheme == "https"
                and u.hostname
                and not u.username
                and not u.password
            ):
                p["biljett"] = u.geturl()

    def handle_endtag(self, tag):
        if self.falt and tag == self.falt[0]:
            self.falt = None

    def handle_data(self, data):
        if self.kod and self.falt:
            self.poster[self.kod][self.falt[1]] += data


class Detalj(HTMLParser):
    """Artistlänkar och platslänkar på själva evenemangssidan, aldrig sidfoten."""

    def __init__(self):
        super().__init__()
        self.falt = None
        self.buffer = []
        self.data = {
            "titel": [],
            "arena": [],
            "stad": [],
            "band": [],
            "datum": [],
            "url": [],
            "taggar": [],
        }

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        prop = a.get("itemprop")
        if tag == "span" and prop == "startDate" and a.get("content"):
            self.data["datum"].append(a["content"][:10])
        if tag == "meta" and prop == "url" and a.get("content"):
            self.data["url"].append(a["content"])
        if tag == "h1" and prop == "name":
            self.falt = (tag, "titel")
            self.buffer = []
        elif tag == "a":
            u = urlsplit(urljoin(HOST, a.get("href") or ""))
            if u.netloc != "www.tickster.com" or u.scheme != "https":
                return
            if "tag" in (a.get("rel") or "").split() and u.path.startswith(
                "/se/sv/events/tagged/"
            ):
                self.data["taggar"].append(unquote(u.path.rsplit("/", 1)[-1]))
            for prefix, nyckel in (
                ("at/", "arena"),
                ("in/", "stad"),
                ("with/", "band"),
            ):
                if u.path.startswith("/se/sv/events/" + prefix) and (
                    nyckel != "band" or "performer" in (a.get("class") or "").split()
                ):
                    self.falt = (tag, nyckel)
                    self.buffer = []
                    break

    def handle_data(self, data):
        if self.falt:
            self.buffer.append(data)

    def handle_endtag(self, tag):
        if self.falt and tag == self.falt[0]:
            v = text("".join(self.buffer))
            if v:
                self.data[self.falt[1]].append(v)
            self.falt = None
            self.buffer = []


def robots(s):
    r = RobotFileParser()
    r.parse(s.splitlines())
    # Nyare Python (3.13) lägger "*"-posten i entries i stället för default_entry.
    har_stjarna = r.default_entry or any("*" in e.useragents for e in r.entries)
    if not har_stjarna or r.request_rate(UA_BOT):
        raise ValueError("Tickster: okända robotregler")
    forbud = []
    for rad in s.splitlines():
        k, _, v = rad.split("#")[0].partition(":")
        if k.strip().lower() == "disallow" and v.strip():
            forbud.append(
                re.compile(re.escape(v.strip().rstrip("$")).replace(r"\*", ".*"))
            )
    # En längre eller icke-heltals Crawl-delay hanteras konservativt.
    pauser = re.findall(
        r"^\s*crawl-delay\s*:\s*([0-9]+(?:\.[0-9]+)?)", s, re.IGNORECASE | re.MULTILINE
    )
    return r, forbud, max([2.0] + [float(p) for p in pauser])


def listposter(s):
    lista = Lista()
    lista.feed(s)
    m = re.search(r"Vi hittade\s*<strong>([\d\s]+)</strong>", html.unescape(s))
    total = int(re.sub(r"\s", "", m[1])) if m else None
    poster = lista.poster
    # En explicit nollträffstext krävs när sidans träffantal saknas.
    if not poster and (
        total == 0
        or (
            total is None
            and re.search(
                r"(?:inga (?:evenemang|träffar)|hittade inga|hittade inte några)",
                s,
                re.IGNORECASE,
            )
        )
    ):
        return 0, {}
    if total is None or any(
        not p.get("datum") or not text(p["titel"]) or not text(p["plats"])
        for p in poster.values()
    ):
        raise ValueError("Tickster: okänd liststruktur")
    for p in poster.values():
        p["titel"], p["plats"] = text(p["titel"]), text(p["plats"])
        dt.date.fromisoformat(p["datum"])
    return total, poster


def eventpost(kod, p, sida):
    d = Detalj()
    d.feed(sida)
    v = {k: unika(l) for k, l in d.data.items()}
    for k in ("titel", "arena", "stad", "datum", "url"):
        if len(v[k]) != 1:
            raise ValueError(f"Tickster: oklar {k}")
    if v["datum"][0] != p["datum"] or event_id(v["url"][0]) != ("tickster", kod):
        raise ValueError("Tickster: detaljens datum eller ID stämmer inte")
    titel = v["titel"][0]
    # Samma försiktiga reserv som andra källor när arrangören saknar artistlista.
    reserv = re.sub(r"^\d{1,2}/\d{1,2}\s+|\s+\d{1,2}/\d{1,2}$", "", titel).strip()
    if not v["band"] and not reserv:
        raise ValueError("Tickster: artistnamn saknas")
    return {
        "kalla": "tickster.com",
        "kalla_id": kod,
        "datum": p["datum"],
        "namn": titel,
        "band": v["band"] or [reserv],
        "spotify": {},
        "land": "Sverige",
        "stad": stad(v["stad"][0]),
        "arena": v["arena"][0],
        "lat": None,
        "lon": None,
        "genrer": v["taggar"],
        "status": "Okänd",
        "pris": None,
        "biljett": p["biljett"] or p["lank"],
        "lank": p["lank"],
    }


def finger(p):
    return [p[k] for k in ("titel", "plats", "lank", "biljett")]


def prioritet(kod, p, taggar, kanda, band):
    # Prioritera kända kvalificerade artister, sedan metal/hårdrock, sedan övriga.
    # Påverkar endast kön för verifiering; ordinarie urval avgör fortfarande vilka som visas.
    titel = norm(
        re.split(r"\s+[–—-]\s+", re.sub(r"\s+\d{1,2}/\d{1,2}$", "", p["titel"]))[0]
    )
    redan = kod in kanda or p["biljett"] in kanda
    hard = any(t not in ("-rock", "indierock", "punk", "punkrock") for t in taggar)
    return redan, not (titel in band), not hard, p["datum"], kod


def hamta_tickster(regler, cache, kalender, banddb):
    """Returnera verifierade poster, antal list-ID:n och eventuella detaljfel.

    Varje dag läses kompletta listor. En cache och en tidsbudget begränsar
    detaljhämtningen; ofullständigt verifierade poster köas till senare dagar.
    """
    start = time.monotonic()
    deadline = start + BUDGET
    oppnare = build_opener(IngenOmdirigering)
    senaste = None
    paus = 2.0
    kontroll = None
    forbud = []

    def hamta(url, typ):
        nonlocal senaste
        if kontroll and (
            not kontroll.can_fetch(UA_BOT, url)
            or any(m.match(url[len(HOST) :]) for m in forbud)
        ):
            raise NatUttomt("Tickster: robots.txt tillåter inte adressen")
        vanta = (
            max(0, paus - (time.monotonic() - senaste)) if senaste is not None else 0
        )
        kvar = deadline - time.monotonic() - vanta
        if kvar < 1:
            raise NatUttomt("Tickster: tidsbudget uttömd")
        time.sleep(vanta)
        senaste = time.monotonic()
        with hamta_url(
            Request(url, headers={"User-Agent": UA_BOT}),
            timeout=min(8, kvar),
            oppnare=oppnare,
        ) as svar:
            raw = svar.read(2_000_001)
            if (
                svar.status != 200
                or svar.headers.get_content_type() != typ
                or len(raw) > 2_000_000
            ):
                raise ValueError("Tickster: oväntat HTTP-svar")
            return raw.decode("utf-8-sig")

    try:
        kontroll, forbud, paus = robots(hamta(HOST + "/robots.txt", "text/plain"))
        poster, taggar = {}, {}
        anrop = 0
        for tagg in TAGGAR:
            ids = set()
            total = None
            while total is None or len(ids) < total:
                if anrop >= MAX_LISTANROP:
                    raise ValueError("Tickster: listbudget uttömd")
                url = (
                    HOST
                    + "/se/sv/events/tagged/"
                    + quote(tagg)
                    + f"?skip={len(ids)}&take={SIDSTORLEK}&sort=eventstart"
                )
                antal, sida = listposter(hamta(url, "text/html"))
                anrop += 1
                if (
                    (total is not None and total != antal)
                    or ids.intersection(sida)
                    or len(ids) + len(sida) > antal
                    or (not sida and antal)
                ):
                    raise ValueError(
                        "Tickster: ofullständig eller förändrad listpaginering"
                    )
                total = antal
                ids.update(sida)
                for kod, p in sida.items():
                    if kod in poster and finger(poster[kod]) != finger(p):
                        raise ValueError("Tickster: listdata skiljer mellan taggar")
                    poster[kod] = p
                    taggar.setdefault(kod, []).append(tagg)
    except Exception as e:
        # Ingen ny helhämtning vid ett listfel: samma värd, samma budget.
        raise NatUttomt(f"Tickster: {e}") from e

    gamla = cache.get("poster", {}) if cache.get("version") == CACHE_VERSION else {}
    if not isinstance(gamla, dict):
        gamla = {}
    nya = {}
    resultat = []
    fel = []
    idag = IDAG.isoformat()
    granskning = (IDAG - dt.timedelta(days=CACHE_DAGAR)).isoformat()
    kanda = set()
    for c in kalender.get("C", []) + kalender.get("F", []):
        u = c.get("u", "")
        eid = event_id(u)
        if eid and eid[0] == "tickster":
            kanda.add(eid[1])
        if u:
            kanda.add(u)
    band = {
        norm(n)
        for n, b in banddb.items()
        if isinstance(b, dict) and (b.get("lyssnare") or 0) >= regler["lyssnare_min"]
    }
    ko = []
    giltiga = 0
    for kod, p in poster.items():
        if not regler["fran"] <= p["datum"] <= regler["till"] or p["datum"] < idag:
            continue
        giltiga += 1
        gammal = gamla.get(kod, {})
        if (
            isinstance(gammal, dict)
            and gammal.get("finger") == finger(p)
            and gammal.get("datum", "") <= idag
        ):
            nya[kod] = gammal
            if gammal.get("datum", "") > granskning and gammal.get("event"):
                continue
            if gammal.get("retry", "") > idag:
                continue
        ko.append(kod)

    # Första gången först. Befintliga, oförändrade detaljer behöver sällan läsas om.
    ko.sort(
        key=lambda k: (
            bool(nya.get(k, {}).get("event")),
            *prioritet(k, poster[k], taggar[k], kanda, band),
        )
    )
    detaljanrop = 0
    for kod in ko:
        if deadline - time.monotonic() < paus + 2:
            break
        p = poster[kod]
        try:
            sida = hamta(p["lank"], "text/html")
            detaljanrop += 1
            event = eventpost(kod, p, sida)
            nya[kod] = {"finger": finger(p), "datum": idag, "event": event}
        except ValueError as e:
            # Felaktig metadata blir inte en konsert; pröva på nytt efter en vecka.
            fel.append(str(e))
            nya[kod] = {
                "finger": finger(p),
                "datum": idag,
                "retry": (IDAG + dt.timedelta(days=7)).isoformat(),
            }
        except Exception as e:  # noqa: BLE001
            fel.append(str(e))
            break
    genreord = {
        norm(t)
        for nyckel in (
            "genre_ord",
            "hard_genre_ord",
            "mjuka_genre_ord",
            "icke_rock_genre_ord",
        )
        for t in regler.get(nyckel, [])
    }
    genreord.update(norm(t) for t in TAGGAR)
    alias = {
        "hårdrock": "hard rock",
        "hardrock": "hard rock",
        "altpop": "alternative pop",
        "folkmusik": "folk",
        "eurodisco": "eurodisco",
        "eurodance": "eurodance",
    }
    for kod, post in nya.items():
        if "event" in post:
            detaljtaggar = [
                t
                for t in post["event"].get("genrer", [])
                if norm(t) in genreord or t.lower() in alias
            ]
            genrer = unika(
                [
                    alias.get(t.lower(), t.lstrip("-"))
                    for t in taggar[kod] + detaljtaggar
                ]
            )
            resultat.append({**post["event"], "genrer": genrer})
    cache.clear()
    cache.update({"version": CACHE_VERSION, "poster": nya})
    print(
        f"Tickster: {len(poster)} list-ID:n, {anrop} listanrop, {detaljanrop} detaljanrop, "
        f"{len(resultat)} verifierade, {giltiga - len(resultat)} väntar på verifiering, "
        f"{time.monotonic() - start:.1f} s"
    )
    return resultat, len(poster), fel
