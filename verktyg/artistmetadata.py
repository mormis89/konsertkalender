"""Gemensamt, begränsat Wikidata-uppslag för artistland, fakta och genrer.

Cache gäller den aktuella körningen. Misslyckade anrop cachelagras inte som tomma träffar.
"""
import json
import re
import urllib.parse
import urllib.request
from grund import ISOLAND, UA_BOT

WD_CACHE = {}
WD_BATCH = 40
WD_TIMEOUT = 12
WD_MAX_ANROP = 4  # gemensam gräns för artistuppslag under en körning
WD_ANROP = [0]
WD_AV = [False]
ID_PATTERN = {
    "P1902": r"[A-Za-z0-9]{22}",
    "P434": r"[a-fA-F0-9]{8}(?:-[a-fA-F0-9]{4}){3}-[a-fA-F0-9]{12}",
    "P2722": r"[0-9]+",
    "qid": r"Q[1-9][0-9]*",
}


def artistnycklar(kal, db, namn, nyckel=None):
    """Enbart tidigare kopplade ID:n. Deezer-namnsökning är inte verifierad."""
    p = db.get(namn, {})
    sid = (kal.get("SID") or {}).get(namn) or p.get("spotify")
    par = {"P1902": sid if sid != p.get("spotify_fel") else None,
           "P434": p.get("mbid"), "P2722": p.get("mb_deezer"), "qid": p.get("wikidata")}
    return [(nyckel if nyckel is not None else namn, prop, str(i))
            for prop, i in par.items() if i and re.fullmatch(ID_PATTERN[prop], str(i))]


def _sparql(q):
    req = urllib.request.Request("https://query.wikidata.org/sparql",
                                 data=urllib.parse.urlencode({"query": q, "format": "json"}).encode(),
                                 headers={"User-Agent": UA_BOT, "Accept": "application/sparql-results+json"})
    with urllib.request.urlopen(req, timeout=WD_TIMEOUT) as r:
        return json.load(r)["results"]["bindings"]


def wd_fraga(q):
    """Gemensam budget och stopp för även namn- och festivalfrågor."""
    if WD_AV[0] or WD_ANROP[0] >= WD_MAX_ANROP:
        raise RuntimeError("Wikidata: budget slut eller källan otillgänglig")
    WD_ANROP[0] += 1
    try:
        return _sparql(q)
    except Exception:
        WD_AV[0] = True
        raise


# UNION istället för många OPTIONAL: land, genrer och länkar multiplicerar inte varandra.
FALT = {
    "c495": "?item wdt:P495/wdt:P297 ?value",
    "c740": "?item wdt:P740 ?ort . { ?ort wdt:P297 ?value } UNION { ?ort wdt:P17/wdt:P297 ?value }",
    "c27": "?item wdt:P31 wd:Q5 ; wdt:P27/wdt:P297 ?value",
    "gl": "?item wdt:P136/rdfs:label ?value . FILTER(LANG(?value)='en')",
    "inc": "?item wdt:P571 ?value",
    "plats": "?item wdt:P740/rdfs:label ?value . FILTER(LANG(?value)='en')",
    "dsv": "?item schema:description ?value . FILTER(LANG(?value)='sv')",
    "den": "?item schema:description ?value . FILTER(LANG(?value)='en')",
    "svw": "?value schema:about ?item ; schema:isPartOf <https://sv.wikipedia.org/>",
    "enw": "?value schema:about ?item ; schema:isPartOf <https://en.wikipedia.org/>",
    "P1902": "?item wdt:P1902 ?value", "P434": "?item wdt:P434 ?value",
    "P2722": "?item wdt:P2722 ?value",
}


def _fraga(grupper):
    idrader, qrader = [], []
    for n, ids in enumerate(grupper):
        for p, i in ids:
            if p == "qid":
                qrader.append(f'("{n}" wd:{i})')
            else:
                idrader.append(f'("{n}" wdt:{p} "{i}")')
    match = []
    if idrader:
        match.append("{ VALUES (?key ?prop ?id) { " + " ".join(idrader) + " } ?item ?prop ?id }")
    if qrader:
        match.append("{ VALUES (?key ?item) { " + " ".join(qrader) + " } }")
    fields = " UNION ".join(f'{{ {v} . BIND("{k}" AS ?field) }}' for k, v in FALT.items())
    return "SELECT DISTINCT ?key ?item ?field ?value WHERE { { " + " UNION ".join(match) + " } OPTIONAL { " + fields + " } }"


def _tolka(rader, grupper):
    per = {}
    for r in rader:
        key, qid = int(r["key"]["value"]), r["item"]["value"].rsplit("/", 1)[-1]
        f = per.setdefault(key, {}).setdefault(qid, {})
        if r.get("field") and r.get("value"):
            f.setdefault(r["field"]["value"], set()).add(r["value"]["value"])
    ut = []
    for n, ids in enumerate(grupper):
        kandidater = per.get(n, {})
        resultat = {}
        if len(kandidater) == 1:
            qid, f = next(iter(kandidater.items()))
            # Två motstridiga identifierare får inte ge fakta från ett annat band.
            if all(p == "qid" and i == qid or p != "qid" and (not f.get(p) or i in f[p]) for p, i in ids):
                def ensam(k):
                    v = f.get(k, set())
                    return next(iter(v)) if len(v) == 1 else None
                # Flera ursprungsländer är okända, fall inte vidare till ett annat land.
                kod = next((ensam(k) for k in ("c495", "c740", "c27") if f.get(k)), None)
                d = ensam("dsv") or ensam("den")
                inc = re.match(r"-?(\d{4})", ensam("inc") or "")
                fakta = {"q": qid, "d": d[:1].upper() + d[1:] if d else None,
                         "sv": bool(ensam("dsv")), "y": int(inc[1]) if inc else None,
                         "o": ensam("plats"), "w": ensam("svw") or ensam("enw")}
                resultat = {"qid": qid, "land": ISOLAND.get(kod, kod) if kod else None,
                            "fakta": {k: v for k, v in fakta.items() if v},
                            "genrer": sorted(f.get("gl", [])),
                            "mbid": ensam("P434"), "spotify": ensam("P1902"), "deezer": ensam("P2722")}
        ut.append(resultat)
    return ut


def wd_artister(nycklar, *, delresultat=False):
    """Cache per uppsättning ID:n, även för alias till samma artist. Fel kastas, inte tomma träffar."""
    per = {}
    for n, p, i in nycklar:
        if p in ID_PATTERN and re.fullmatch(ID_PATTERN[p], str(i)):
            per.setdefault(n, set()).add((p, str(i)))
    grupper = {n: frozenset(ids) for n, ids in per.items()}
    for ids in set(grupper.values()) - WD_CACHE.keys():
        # En tidigare träff kan ha gett fler identifierare än vad nästa steg sparat.
        kandidater = {p["qid"]: p for k, p in WD_CACHE.items() if p and ids <= k}
        if len(kandidater) == 1:
            WD_CACHE[ids] = next(iter(kandidater.values()))
    saknas = list(dict.fromkeys(ids for ids in grupper.values() if ids not in WD_CACHE))
    for a in range(0, len(saknas), WD_BATCH):
        if WD_AV[0] or WD_ANROP[0] >= WD_MAX_ANROP:
            if delresultat:
                break
            raise RuntimeError("Wikidata: artistbudget slut eller källan otillgänglig")
        delgrupp = saknas[a:a + WD_BATCH]
        try:
            svar = _tolka(wd_fraga(_fraga(delgrupp)), delgrupp)
        except Exception:
            WD_AV[0] = True
            if delresultat:
                break
            raise
        for ids, post in zip(delgrupp, svar):
            WD_CACHE[ids] = post
            if post:
                fler = frozenset((p, str(post[k])) for p, k in
                                 (("qid", "qid"), ("P434", "mbid"), ("P1902", "spotify"), ("P2722", "deezer"))
                                 if post.get(k))
                # Nästa steg får återanvända uppslaget om vi nyss sparat verifierade ID:n.
                WD_CACHE[ids | fler] = post
                WD_CACHE[ids | frozenset({("qid", post["qid"])})] = post
    return {n: WD_CACHE[ids] for n, ids in grupper.items()
            if ids in WD_CACHE and (delresultat or WD_CACHE[ids])}
