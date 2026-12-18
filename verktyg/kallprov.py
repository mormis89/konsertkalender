"""Läs publika startsidor och rapportera tecken på evenemangsdata."""
import re
import time
from html.parser import HTMLParser
from urllib.parse import urlsplit
from urllib.request import Request, urlopen


class Startsida(HTMLParser):
    def __init__(self):
        super().__init__()
        self.lankar = set()
        self.jsonld = 0

    def handle_starttag(self, tag, attrs):
        attribut = dict(attrs)
        if tag == "script" and attribut.get("type") == "application/ld+json":
            self.jsonld += 1
        if tag == "a":
            lank = attribut.get("href") or ""
            if re.search(r"event|konsert|concert|spelning|biljett|ticket|show|gig", lank, re.IGNORECASE):
                self.lankar.add(lank)


def prova(doman):
    start = time.perf_counter()
    req = Request(f"https://{doman}/", headers={"User-Agent": "Konsertkalender/1.0"})
    with urlopen(req, timeout=12) as svar:
        html = svar.read(2_000_000).decode("utf-8", "replace")
        tid = time.perf_counter() - start
        sida = Startsida()
        sida.feed(html)
        titel = re.search(r"<title[^>]*>(.*?)</title>", html, re.IGNORECASE | re.DOTALL)
        if titel:
            rubrik = " ".join(titel[1].split())[:100].replace("%", "%25")
            print(f"::notice::{doman} {rubrik}, {html.count('<script')} skript")
        datum = html.count("startDate")
        print(f"::notice::{doman} HTTP {svar.status} via {urlsplit(svar.url).hostname}, "
              f"{tid:.2f} s, {sida.jsonld} JSON-LD, {datum} startDate, "
              f"{len(sida.lankar)} möjliga evenemangs- eller biljettlänkar")


if __name__ == "__main__":
    for doman in ("nortic.se", "digga.se", "triffidanddanger.com", "www.triffidanddanger.com"):
        try:
            prova(doman)
        except (OSError, ValueError) as fel:
            print(f"::warning::{doman} {type(getattr(fel, 'reason', fel)).__name__} {getattr(fel, 'code', '')}")
