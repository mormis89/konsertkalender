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
    paus = max(2, robot.crawl_delay(UA) or 0)
    print(f"Paus mellan anrop {paus} s")

    def las(url):
        if not robot.can_fetch(UA, url) or any(m.match(url[len(HOST):]) for m in forbud):
            raise SystemExit("Stopp – robots.txt")
        time.sleep(paus)
        sida = hamta(url, "text/html")
        lista = Lista(url)
        lista.feed(sida)
        if not lista.koder:
            raise SystemExit("Stopp – inga igenkända evenemangslänkar")
        antal = re.search(r"Vi hittade\s*<strong>([\d\s]+)</strong>", html.unescape(sida))
        print(f"Unika ID {len(lista.koder)}, angivet antal {antal[1] if antal else '?'}, länk med skip=16 {bool(lista.nasta)}")
        return lista

    for tagg in ("metal", "-rock", "hårdrock"):
        lista = las(HOST + "/se/sv/events/tagged/" + quote(tagg))
        if tagg == "metal":
            if not lista.nasta:
                raise SystemExit("Sidindelning kunde inte verifieras")
            nya = las(lista.nasta).koder - lista.koder
            print(f"Nya ID på sida 2 jämfört med sida 1 {len(nya)}")
            if not nya:
                raise SystemExit("Upprepad sida")


if __name__ == "__main__":
    main()
