"""Manuellt prisprov: ändrar ingen data.

Tar några spelningar per biljettsäljare som saknar pris i kalender.json, läser deras publika
eventsidor (en sida i taget, minst 2 s mellan anrop, inga omdirigeringar till inloggning)
och rapporterar om sidan innehåller pris i öppen data (JSON-LD offers eller prisfält).
Körs från GitHub Actions (workflowen Prisprov) och skriver sammanfattning till stdout och
$GITHUB_STEP_SUMMARY.  Kör lokalt: python3 verktyg/prisprov.py [--antal N]
"""
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from collections import defaultdict
from urllib.parse import urlparse

HAR = os.path.dirname(os.path.abspath(__file__))
KAL = os.path.join(os.path.dirname(HAR), "kalender.json")
UA = "Mozilla/5.0 (compatible; konsertkalender/1.0; +https://github.com/mormis89/konsertkalender)"
PAUS = 2.0
LD = re.compile(r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>', re.S | re.I)
PRIS = re.compile(r'"(?:lowPrice|price|priceFrom|minPrice)"\s*:\s*"?(\d[\d.,]*)', re.I)


def varden(j):
    """Alla offers i en JSON-LD-post -> lista med (pris, valuta)."""
    ut = []
    if isinstance(j, list):
        for x in j:
            ut += varden(x)
    elif isinstance(j, dict):
        off = j.get("offers")
        for o in off if isinstance(off, list) else [off] if isinstance(off, dict) else []:
            p = o.get("price", o.get("lowPrice"))
            if p not in (None, "", 0, "0"):
                ut.append((str(p), o.get("priceCurrency") or ""))
        for v in j.values():
            if isinstance(v, (dict, list)):
                ut += varden(v)
    return ut


def prov(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html"})
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            kod, html, slut = r.status, r.read(2_000_000).decode("utf-8", "replace"), r.geturl()
    except urllib.error.HTTPError as e:
        return {"kod": e.code, "pris": [], "ld": 0, "fall": ""}
    except Exception as e:  # nätfel ska bara rapporteras
        return {"kod": type(e).__name__, "pris": [], "ld": 0, "fall": ""}
    pris = []
    ld = LD.findall(html)
    for rad in ld:
        try:
            pris += varden(json.loads(rad))
        except ValueError:
            pass
    fall = PRIS.findall(html)[:3] if not pris else []
    return {"kod": kod, "pris": pris[:3], "ld": len(ld), "fall": ",".join(fall), "slut": urlparse(slut).netloc}


def main():
    antal = int(sys.argv[sys.argv.index("--antal") + 1]) if "--antal" in sys.argv else 5
    kal = json.load(open(KAL, encoding="utf-8"))
    saknar = defaultdict(list)
    for x in kal["C"]:
        if not kal["CP"].get(f"{x['a']}|{x['i']}"):
            saknar[re.sub(r"^www\.", "", urlparse(x["u"]).netloc)].append(x)
    rader = ["| Säljare | Saknar pris | Provade | Pris i öppen data | Svarskoder |", "|---|---|---|---|---|"]
    detalj = []
    for dom, lista in sorted(saknar.items(), key=lambda kv: -len(kv[1])):
        if len(lista) < 2 and dom not in ("billetto.se", "eventim.se", "axs.com"):
            continue
        urls = lista[:antal]
        traff, koder = 0, []
        for x in urls:
            r = prov(x["u"])
            koder.append(str(r["kod"]))
            if r["pris"]:
                traff += 1
            detalj.append(f"- {dom} · {x['a']} {x['i']} · {r['kod']} · LD:{r['ld']} · pris:{r['pris'] or r['fall'] or '–'}")
            time.sleep(PAUS)
        rader.append(f"| {dom} | {len(lista)} | {len(urls)} | {traff} | {' '.join(koder)} |")
    ut = "\n".join(["## Prisprov", *rader, "", *detalj])
    print(ut)
    sam = os.environ.get("GITHUB_STEP_SUMMARY")
    if sam:
        open(sam, "a", encoding="utf-8").write(ut + "\n")


if __name__ == "__main__":
    main()
