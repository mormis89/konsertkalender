#!/usr/bin/env python3
"""Hittar rock-/metalfestivaler i festivalländerna via Wikidata (gratis, ingen nyckel) som ännu inte finns i kalendern.

  python3 festivalkandidater.py        Skriver festivalkandidater.md (granskas av Tim, läggs inte in automatiskt)

Nästa steg för en godkänd kandidat: lägg dess line-up-sida i regler.json -> festivalsajter
eller låt Live Nation/spelning.se hitta den. Ett enda SPARQL-anrop."""
import json
import os
import sys
import urllib.parse
import urllib.request

from grund import DATA, KAL, las, norm

LAND = {"Q145": "Storbritannien", "Q55": "Nederländerna", "Q31": "Belgien", "Q36": "Polen", "Q213": "Tjeckien",
        "Q191": "Estland", "Q211": "Lettland", "Q37": "Litauen", "Q27": "Irland"}
FRAGA = """SELECT DISTINCT ?f ?namn ?land ?plats ?url WHERE {
  VALUES ?land { %s }
  ?f wdt:P31/wdt:P279* wd:Q132241; wdt:P17 ?land; wdt:P136/wdt:P279* ?g .
  VALUES ?g { wd:Q11399 wd:Q38848 wd:Q483251 wd:Q1640319 }
  FILTER NOT EXISTS { ?f wdt:P576 ?slut }
  OPTIONAL { ?f wdt:P856 ?url } OPTIONAL { ?f wdt:P276 ?plats }
  ?f rdfs:label ?namn FILTER(lang(?namn) = "en")
}"""


def hamta():
    q = FRAGA % " ".join("wd:" + k for k in LAND)
    u = "https://query.wikidata.org/sparql?format=json&query=" + urllib.parse.quote(q)
    r = urllib.request.Request(u, headers={"User-Agent": "konsertkalender/1.0", "Accept": "application/sparql-results+json"})
    return json.load(urllib.request.urlopen(r, timeout=90))["results"]["bindings"]


def main():
    kal = las(KAL)
    kanda = {norm(f["n"]) for f in kal["F"]}
    rader, sedda = [], set()
    for b in hamta():
        namn = b["namn"]["value"]
        if norm(namn) in kanda or norm(namn) in sedda:
            continue
        sedda.add(norm(namn))
        rader.append((LAND[b["land"]["value"].rsplit("/", 1)[1]], namn, b.get("url", {}).get("value", "")))
    rader.sort()
    ut = ["# Festivalkandidater från Wikidata", "", "Ej i kalendern ännu. Granska; inget läggs in automatiskt.", ""]
    ut += [f"- {land}: {namn} {url}".rstrip() for land, namn, url in rader]
    sokvag = os.path.join(DATA, "festivalkandidater.md")
    open(sokvag, "w", encoding="utf-8").write("\n".join(ut) + "\n")
    print(f"{len(rader)} kandidater -> {sokvag}")


if __name__ == "__main__":
    sys.exit(main())
