"""Mät täckning och överlapp för publika Tickster-taggar utan API-nyckel."""

import html
import re
import sys
import time
from html.parser import HTMLParser
from urllib.error import HTTPError
from urllib.parse import quote, urljoin, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from urllib.robotparser import RobotFileParser

HOST = "https://www.tickster.com"
UA = "Konsertkalender/1.0 (+https://github.com/mormis89/konsertkalender)"


class IngenOmdirigering(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


class Lista(HTMLParser):
    def __init__(self, url):
        super().__init__()
        self.url = url
        self.koder = set()
        self.lankar = {}
        self.poster = {}
        self.kod = None
        self.falt = None

    def handle_starttag(self, tag, attrs):
        attr = dict(attrs)
        klasser = (attr.get("class") or "").split()
        if tag == "div" and "c-tile" in klasser:
            self.kod = (attr.get("data-requestcode") or "").lower()
            if self.kod:
                self.poster[self.kod] = {"titel": "", "plats": "", "biljett": ""}
            self.falt = None
        if self.kod and tag == "h2" and "c-tile__title" in klasser:
            self.falt = ("h2", "titel")
        if self.kod and tag == "span" and "c-tile__label" in klasser:
            self.falt = ("span", "plats")
        if tag != "a":
            return
        href = attr.get("href") or ""
        if self.kod and (attr.get("data-eventrequestcode") or "").lower() == self.kod:
            self.poster[self.kod]["biljett"] = urljoin(self.url, href)
        url = urljoin(self.url, href)
        u = urlsplit(url)
        if u.scheme != "https" or u.netloc != "www.tickster.com":
            return
        m = re.match(r"/se/sv/events/([a-z0-9]+)/\d{4}-\d{2}-\d{2}/", u.path)
        if m:
            self.koder.add(m[1])
            self.lankar[m[1]] = HOST + u.path

    def handle_data(self, data):
        if self.kod and self.falt:
            self.poster[self.kod][self.falt[1]] += data

    def handle_endtag(self, tag):
        if self.falt and tag == self.falt[0]:
            self.falt = None


BAS = ("metal", "-rock", "hårdrock")
UNDERGENRER = (
    "metalcore",
    "death-metal",
    "black-metal",
    "heavy-metal",
    "post-metalcore",
    "progressive-metal",
    "thrash-metal",
    "deathmetal",
    "blackmetal",
    "heavymetal",
    "thrashmetal",
    "melodic-death-metal",
    "post-metal",
    "deathcore",
    "power-metal",
)
OVRIGA = ("hardrock", "punk", "indierock", "punkrock", "rock")
BEKRAFTADE = BAS + (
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


def hamta(url, typ):
    start = time.monotonic()
    try:
        with build_opener(IngenOmdirigering()).open(
            Request(url, headers={"User-Agent": UA}), timeout=15
        ) as svar:
            data = svar.read(2_000_001)
            print(
                f"{url} HTTP {svar.status} {len(data)} byte {time.monotonic() - start:.3f} s"
            )
            if (
                svar.status != 200
                or svar.headers.get_content_type() != typ
                or len(data) > 2_000_000
            ):
                raise SystemExit("Stopp – oväntat svar")
            return data.decode("utf-8-sig")
    except HTTPError as fel:
        raise SystemExit(
            f"Stopp – HTTP {fel.code} efter {time.monotonic() - start:.3f} s"
        ) from None


def regler(text):
    robot = RobotFileParser()
    robot.parse(text.splitlines())
    if not robot.default_entry or robot.request_rate(UA):
        raise SystemExit("Kontrollera robots.txt manuellt")
    # Standardbiblioteket tolkar inte alla jokertecken. Stoppa även vid
    # möjliga träffar i Disallow, hellre för försiktigt än tvärtom.
    forbud = []
    for rad in text.splitlines():
        namn, _, varde = rad.split("#")[0].partition(":")
        if namn.strip().lower() == "disallow" and varde.strip():
            monster = re.escape(varde.strip().rstrip("$")).replace(r"\*", ".*")
            forbud.append(re.compile(monster))
    return robot, forbud


def main(alla_taggar=False):
    robot, forbud = regler(hamta(HOST + "/robots.txt", "text/plain"))
    paus = max(2, robot.crawl_delay(UA) or 0)
    print("Robots crawl-delay:", robot.crawl_delay(UA), "paus:", paus)
    start = time.monotonic()
    resultat = {}
    lankar = {}
    poster = {}
    sidantal = {}
    okanda = []
    anrop = 0
    for tagg in BAS + UNDERGENRER + OVRIGA if alla_taggar else BEKRAFTADE:
        fore = anrop
        bas = HOST + "/se/sv/events/tagged/" + quote(tagg)
        ids = set()
        skip = 0
        while True:
            if anrop >= 62:
                raise SystemExit("Stopp – 62 listanrop, ofullständigt prov")
            url = bas if not skip else bas + f"?skip={skip}&take=16&sort=eventstart"
            if not robot.can_fetch(UA, url) or any(
                m.match(url[len(HOST) :]) for m in forbud
            ):
                raise SystemExit("Stopp – robots.txt")
            time.sleep(paus)
            sida = hamta(url, "text/html")
            anrop += 1
            lista = Lista(url)
            lista.feed(sida)
            lankar.update(lista.lankar)
            poster.update(lista.poster)
            antal = re.search(
                r"Vi hittade\s*<strong>([\d\s]+)</strong>", html.unescape(sida)
            )
            total = int(re.sub(r"\s", "", antal[1])) if antal else None
            if not skip:
                angivet = total
                if total is None and not lista.koder and tagg not in BAS:
                    okanda.append(tagg)
                    print("OBEKRÄFTAD", tagg)
                    break
            if total is None or total != angivet:
                raise SystemExit(f"Stopp – saknat eller ändrat träffantal för {tagg}")
            nya = lista.koder - ids
            ids.update(lista.koder)
            if len(ids) == total:
                break
            if not nya or len(ids) > total or len(lista.koder) != 16:
                raise SystemExit(
                    f"Stopp – ofullständig lista för {tagg}: {len(ids)}/{total}"
                )
            skip += 16
        resultat[tagg] = ids
        sidantal[tagg] = anrop - fore
        print("TAGG", tagg, "unika", len(ids), "angivet", total)
        if tagg == BAS[-1]:
            print("BASTID", anrop, round(time.monotonic() - start, 2))

    basids = set().union(*(resultat[t] for t in BAS))
    under = set().union(*(resultat.get(t, set()) for t in UNDERGENRER))
    alla = set().union(*resultat.values())
    metal = resultat["metal"]
    for tagg, ids in resultat.items():
        if tagg not in okanda:
            print(
                "OVERLAPP",
                tagg,
                "metal",
                len(ids & metal),
                "utanför bas",
                len(ids - basids),
            )
    print("BAS", len(basids), "EXTRA", len(alla - basids))
    print(
        "UNDERGENRER",
        len(under),
        "utanför metal",
        len(under - metal),
        "utanför bas",
        len(under - basids),
    )
    for kod in sorted(under - basids)[:3]:
        print("EXEMPEL", lankar[kod])
    print(
        "TOTALT",
        anrop,
        "listanrop",
        round(time.monotonic() - start, 2),
        "sekunder",
        len(alla),
        "unika",
    )

    from tickster_jamfor import rapport

    rapport(resultat, sidantal, lankar, poster)


def integrationsprov():
    import datetime as dt
    from pathlib import Path
    from unittest.mock import patch

    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "verktyg"))
    import kallor
    import rapport
    from grund import KAL, KALLOR, KAND, REGLER, las, skriv

    r = kallor.hamta_tickster(las(REGLER))
    assert r, "Inga verifierade evenemang från Tickster"
    assert len({e["kalla_id"] for e in r}) == len(r)
    assert all(
        e["stad"] and e["arena"] and e["band"] and e["land"] == "Sverige" for e in r
    )
    # Isolerad runner. Spara inte data till GitHub och gör inga Spotify-anrop.
    skriv(KALLOR, {"hamtad": dt.datetime.now().isoformat(), "evenemang": r, "fel": []})
    print("SPOTIFY_KANDIDATER", len(rapport.cmd_rapport(["--samla"])))
    with patch.object(rapport, "spotify_lyssnare_kandidat", return_value=None):
        rapport.cmd_rapport([])
    kandidater = las(KAND)
    print("KVALIFICERADE", len(kandidater))
    for k in kandidater:
        print("KVAL", k["datum"], k["band"][0], k["stad"], k["arena"], k["lyssnare"])
    print("KALENDER_OFORANDRAD", len(las(KAL)["C"]))



def taggprov():
    robot, forbud = regler(hamta(HOST + "/robots.txt", "text/plain"))
    for url in ['https://www.tickster.com/se/sv/events/51fmrgky70c8nvh/2027-05-27/quicksand', 'https://www.tickster.com/se/sv/events/apkgh95kau68rme/2027-05-01/e-type', 'https://www.tickster.com/se/sv/events/d701pj68t72mg5j/2027-03-18/kalandra-18-3', 'https://www.tickster.com/se/sv/events/gvf0jcm4549c66m/2027-09-04/e-type']:
        if not robot.can_fetch(UA, url) or any(m.match(url[len(HOST):]) for m in forbud):
            raise SystemExit("Stopp – robots.txt")
        time.sleep(max(2, robot.crawl_delay(UA) or 0))
        sida = hamta(url, "text/html")
        for rad in sida.splitlines():
            if "/events/tagged/" in rad:
                print("DETALJTAGG", rad.strip()[:300])
if __name__ == "__main__":
    taggprov()
