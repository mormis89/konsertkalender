#!/usr/bin/env python3
"""Kollar biljettlänkarna i kalender.json och skriver en rapport (lankrapport.md). Ändrar ingen data.

Rapporterar döda länkar, sidor som skriver att konserten är inställd och sidor vars egna
eventdata (schema.org) har ett annat datum. Sidor som inte går att läsa räknas aldrig som fel."""
import json, re, socket, urllib.parse, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor

MAX_SIDA = 2_000_000
# Bara tydliga besked om just den här konserten. Köpvillkor som "återbetalning vid inställda event" ska inte träffa.
INSTALLT = re.compile(r"event(?:et)? (?:är )?inställt|evenemanget? (?:är inställt|har ställts in)|konserten är inställd|"
                      r"this event (?:has been|is|was) cancell?ed|koncerten er aflyst|arrangementet er avlyst|"
                      r"die veranstaltung (?:ist|wurde) abgesagt|tapahtuma on peruttu", re.I)


def lankar():
    d = json.load(open("kalender.json", encoding="utf-8"))
    ut = {}
    for lista in ("C", "F"):
        for e in d.get(lista, []):
            u = e.get("u")
            if u and u.startswith("http"):
                ut.setdefault(u, []).append(e)
    return ut


def text(e):
    return f'{e.get("a") or e.get("n")} ({e.get("d")})'


def eventdata(html):
    """(startdatum, slutdatum, status) för varje evenemang i sidans schema.org-data."""
    ut = []

    def ga(o):
        if isinstance(o, list):
            for x in o:
                ga(x)
        elif isinstance(o, dict):
            if isinstance(o.get("startDate"), str) and re.match(r"\d{4}-\d\d-\d\d", o["startDate"]):
                start = o["startDate"][:10]
                ut.append((start, max(start, str(o.get("endDate") or "")[:10]), str(o.get("eventStatus") or "")))
            for v in o.values():
                ga(v)

    for block in re.findall(r"<script[^>]*ld\+json[^>]*>(.*?)</script>", html, re.S | re.I):
        try:
            ga(json.loads(block, strict=False))
        except ValueError:
            continue
    return ut


def granska(html, konserter):
    """Anmärkningar för konserterna som länkar till sidan. Tom lista när inget tydligt fel syns."""
    ut, data = [], eventdata(html)
    synligt = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"<(script|style)\b.*?</\1>", " ", html, flags=re.S | re.I)))
    for e in konserter:
        if not e.get("a"):  # festivalsidor har ofta egna datum för biljettsläpp och nyheter
            continue
        egna = [x for x in data if x[0] <= e["i"] <= x[1]]
        if any("EventCancelled" in x[2] for x in egna) or (len(konserter) == 1 and INSTALLT.search(synligt)):
            ut.append(f"{text(e)}: sidan säger inställt")
        elif data and not egna:
            ut.append(f"{text(e)}: sidan har datum {', '.join(sorted({x[0] for x in data})[:4])}")
    return ut


def kolla(u, konserter):
    """(länk, status, anmärkningar)"""
    url = urllib.parse.quote(u, safe=":/?#[]@!$&'()*+,;=%~")
    h = {"User-Agent": "Mozilla/5.0 (konsertkalender lankkoll)"}
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=20) as r:
            html = r.read(MAX_SIDA).decode("utf-8", "replace")
            return u, r.status, granska(html, konserter)
    except urllib.error.HTTPError as e:
        return u, e.code, []
    except urllib.error.URLError as e:
        # Domänen finns inte / anslutning nekas = död länk. Timeout räknas inte (oftast botskydd).
        if isinstance(e.reason, (socket.gaierror, ConnectionRefusedError)):
            return u, "finns inte", []
        return u, None, []
    except Exception:  # noqa: BLE001
        return u, None, []


def main():
    ut = lankar()
    with ThreadPoolExecutor(8) as p:
        res = list(p.map(lambda x: kolla(*x), ut.items()))
    # Bara tydligt döda länkar rapporteras; 403/429/5xx är oftast botskydd eller tillfälligt
    dar = [(u, s) for u, s, _ in res if s in (404, 410, "finns inte")]
    fel = [(u, a) for u, _, a in res if a]
    print(f"Kollade {len(ut)} länkar, {len(dar)} verkar trasiga, {len(fel)} sidor avviker från kalendern. "
          f"{sum(s == 200 for _, s, _ in res)} sidor gick att läsa.")
    if not dar and not fel:
        return
    with open("lankrapport.md", "w", encoding="utf-8") as f:
        f.write(f"Veckokoll av biljettlänkar: {len(dar)} av {len(ut)} verkar trasiga och {len(fel)} avviker från "
                "kalendern. Ingen data har ändrats.\n\n")
        for u, a in fel:
            f.write(f"- {u}  \n  {'; '.join(a[:3])}\n")
        for u, s in dar:
            f.write(f"- {u} → {s}  \n  {'; '.join(text(e) for e in ut[u][:3])}\n")


if __name__ == "__main__":
    main()
