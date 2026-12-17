#!/usr/bin/env python3
"""Kollar biljettlänkarna i kalender.json och skriver en rapport (lankrapport.md). Ändrar ingen data."""
import json, socket, urllib.parse, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor

def lankar():
    d = json.load(open("kalender.json", encoding="utf-8"))
    ut = {}
    for lista in ("C", "F"):
        for e in d.get(lista, []):
            u = e.get("u")
            if u and u.startswith("http"):
                ut.setdefault(u, []).append(f'{e.get("a") or e.get("n")} ({e.get("d")})')
    return ut

def kolla(u):
    url = urllib.parse.quote(u, safe=":/?#[]@!$&'()*+,;=%~")
    h = {"User-Agent": "Mozilla/5.0 (konsertkalender lankkoll)"}
    for metod in ("HEAD", "GET"):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=h, method=metod), timeout=20) as r:
                return u, r.status
        except urllib.error.HTTPError as e:
            if metod == "HEAD" and e.code in (403, 404, 405, 410, 501):
                continue  # vissa sajter svarar fel på HEAD
            return u, e.code
        except urllib.error.URLError as e:
            # Domänen finns inte / anslutning nekas = död länk. Timeout räknas inte (oftast botskydd).
            if isinstance(e.reason, socket.gaierror) or isinstance(e.reason, ConnectionRefusedError):
                return u, "finns inte"
            if metod == "GET":
                return u, None
        except Exception:
            if metod == "GET":
                return u, None
    return u, "?"

ut = lankar()
with ThreadPoolExecutor(8) as p:
    res = list(p.map(kolla, ut))
# Bara tydligt döda länkar rapporteras; 403/429/5xx är oftast botskydd eller tillfälligt
dar = [(u, s) for u, s in res if s in (404, 410, "finns inte")]
print(f"Kollade {len(ut)} länkar, {len(dar)} verkar trasiga.")
if dar:
    with open("lankrapport.md", "w", encoding="utf-8") as f:
        f.write(f"Veckokoll av biljettlänkar: {len(dar)} av {len(ut)} verkar trasiga. Ingen data har ändrats.\n\n")
        for u, s in dar:
            f.write(f"- {u} → {s}  \n  {'; '.join(ut[u][:3])}\n")
