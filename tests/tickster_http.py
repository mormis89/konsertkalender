"""Fristående stickprov på tre publika listor och högst en följdsida."""
import html
import re
import time
from html.parser import HTMLParser
from urllib.error import HTTPError
from urllib.parse import parse_qs, quote, unquote, urljoin, urlsplit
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
        self.nasta = None

    def handle_starttag(self, tag, attrs):
        if tag != "a":
            return
        href = dict(attrs).get("href") or ""
        url = urljoin(self.url, href)
        u = urlsplit(url)
        if u.scheme != "https" or u.netloc != "www.tickster.com":
            return
        m = re.match(r"/se/sv/events/([a-z0-9]+)/\d{4}-\d{2}-\d{2}/", u.path)
        if m:
            self.koder.add(m[1])
        if (unquote(u.path) == unquote(urlsplit(self.url).path) and not u.fragment
                and parse_qs(u.query, keep_blank_values=True) ==
                {"skip": ["16"], "take": ["16"], "sort": ["eventstart"]}):
            self.nasta = self.url.split("?")[0] + "?skip=16&take=16&sort=eventstart"


def hamta(url, typ):
    start = time.monotonic()
    try:
        with build_opener(IngenOmdirigering()).open(
                Request(url, headers={"User-Agent": UA}), timeout=15) as svar:
            data = svar.read(2_000_001)
            print(f"{url} HTTP {svar.status} {len(data)} byte {time.monotonic()-start:.3f} s")
            if svar.status != 200 or svar.headers.get_content_type() != typ or len(data) > 2_000_000:
                raise SystemExit("Stopp – oväntat svar")
            return data.decode("utf-8-sig")
    except HTTPError as fel:
        raise SystemExit(f"Stopp – HTTP {fel.code} efter {time.monotonic()-start:.3f} s") from None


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


def main():
    robot, forbud = regler(hamta(HOST + "/robots.txt", "text/plain"))
    paus = max(1, robot.crawl_delay(UA) or 0)
    print("Robots crawl-delay:", robot.crawl_delay(UA), "paus:", paus)
    start = time.monotonic()
    resultat = {}
    upptackta = set()
    anrop = 0
    for tagg in ("metal", "-rock", "hårdrock", "hardrock", "metalcore", "death-metal", "black-metal", "heavy-metal", "post-metalcore", "punk", "indierock", "progressive-metal", "thrash-metal"):
        bas = HOST + "/se/sv/events/tagged/" + quote(tagg)
        ids = set()
        skip = 0
        while anrop < 55:
            url = bas if not skip else bas + f"?skip={skip}&take=16&sort=eventstart"
            if not robot.can_fetch(UA, url) or any(m.match(url[len(HOST):]) for m in forbud):
                raise SystemExit("Stopp – robots.txt")
            time.sleep(paus)
            sida = hamta(url, "text/html")
            anrop += 1
            lista = Lista(url)
            lista.feed(sida)
            upptackta.update(unquote(x) for x in re.findall(r'/se/sv/events/tagged/([^"?#/<> ]+)', sida))
            antal = re.search(r"Vi hittade\s*<strong>([\d\s]+)</strong>", html.unescape(sida))
            total = int(re.sub(r"\s", "", antal[1])) if antal else None
            if skip == 0:
                print("LISTPROV", tagg, "antal", total, "ID", len(lista.koder))
                if tagg == "metal":
                    match = re.search(r'<a\b[^>]*href="[^"]*/se/sv/events/[a-z0-9]+/\d{4}-\d{2}-\d{2}/', sida)
                    if match:
                        print("HTMLPROV", sida[max(0, match.start()-300):match.start()+3500])
            nya = lista.koder - ids
            ids.update(lista.koder)
            if total is not None and len(ids) >= total:
                break
            if not nya or len(lista.koder) < 16:
                break
            skip += 16
        resultat[tagg] = ids
        print("TAGG", tagg, "unika", len(ids), "angivet", total if anrop < 55 else "budget", flush=True)
        if anrop >= 55:
            break
    basids = set().union(*(resultat.get(t, set()) for t in ("metal", "-rock", "hårdrock")))
    for tagg, ids in resultat.items():
        print("OVERLAPP", tagg, "metal", len(ids & resultat.get("metal", set())), "utanför bas", len(ids-basids))
    print("UPPTACKTA TAGGAR", sorted(upptackta))
    print("TOTALT", anrop, "anrop", round(time.monotonic()-start, 2), "sekunder", len(set().union(*resultat.values())), "unika")


if __name__ == "__main__":
    main()
