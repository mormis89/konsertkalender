"""Nätverksfri konsertidentitet och kvalitetskontroll. Osäkra fall rapporteras."""
import collections
import functools
import math
import os
import re
from urllib.parse import urlsplit

from grund import KAL, las, norm, stad, unika

MAPP = os.path.dirname(__file__)
SALUHALLEN = "Slagthuset – Saluhallen"


def event_id(url):
    """Matcha bara kända evenemangslänkar, aldrig artist-/turnésidor."""
    return _event_id(url) if isinstance(url, str) else None


@functools.lru_cache(maxsize=8192)
def _event_id(url):
    try:
        p = urlsplit(url or "")
        h = (p.hostname or "").removeprefix("www.")
    except ValueError:
        return None
    if p.scheme != "https":
        return None
    path = p.path.rstrip("/")
    regler = (
        (h == "secure.tickster.com", "tickster", r"/(?:[a-z]{2}/)?([a-z0-9]{10,})(?:/products)?"),
        (h == "tickster.com", "tickster", r"/[a-z]{2}/[a-z]{2}/events/([a-z0-9]{10,})(?:/[^/]+)*"),
        (h in {"ticketmaster.se", "ticketmaster.dk", "ticketmaster.no", "ticketmaster.fi", "ticketmaster.de"}, h, r"/event/(?:[^/]+/)?(\d+)"),
        (h in {"nortic.se", "tickets.nortic.se"}, "nortic", r"/ticket/event/(\d+)"),
        (h == "shop.showtic.se", h, r"/([a-z0-9]{10,})"),
        (h == "eventim.se", h, r"/(?:en/)?event/[^/]+-(\d+)"),
        (h == "billetlugen.dk", h, r"/event/(?:[^/]+-)?(\d+)"),
        (h in {"billetto.se", "billetto.dk", "billetto.no", "billetto.fi", "billetto.de"}, h, r"/e/[^/]+-(\d+)"),
        (h == "axs.com", h, r"/(?:[a-z]{2}/)?events/(\d+)(?:/[^/]+)*"),
        (h in {"livenation.se", "livenation.dk", "livenation.no", "livenation.fi", "livenation.de"}, h, r"/(?:en/)?event/[^/]+-edp(\d+)"),

        (h == "shop.dalhalla.se", h, r"/([a-z0-9]{10,})"),
        (h == "monument031.com", h, r"/event/([^/]+)"),
        (h == "voxhall.dk", h, r"/koncerter/([^/]+)"),
    )
    for tillaten, namn, monster in regler:
        if tillaten and (m := re.fullmatch(monster, path)):
            return namn, m[1]
    return None


def samma_event(a, b):
    x = event_id(a)
    return bool(x and x == event_id(b))


@functools.lru_cache(maxsize=8192)
def ortnyckel(ort, arena):
    """Kända ortsvarianter för samma fysiska arena, inte generella stadsbyten."""
    o, a = norm(stad(ort)), norm(arena)
    if a == "partillearena" and o in {"goteborg", "partille"}:
        return "partille"
    if a == "hammaroarena" and o in {"hammaro", "skoghall"}:
        return "skoghall"
    if a in {"hus7", "slaktkyrkan"} and o in {"stockholm", "johanneshov"}:
        return "stockholm"
    if a in {"kbhallen", "falkonersalen"} and o in {"kopenhamn", "frederiksberg"}:
        return "frederiksberg"
    if a in {"voxhall", "train"} and o in {"aarhus", "arhusc", "arhus", "aarhusc"}:
        return "aarhus"
    return o


# Prioritera ett tydligt, verifierbart lokalnamn framför en generisk scen.
ARENAER = {
    ("malmo", "saluhallen"): SALUHALLEN,
    ("malmo", "slagthusetsaluhallen"): SALUHALLEN,
    ("stockholm", "borsen"): "Hamburger Börs",
    ("goteborg", "monument031"): "Monument",
    ("umea", "energiarenavind"): "Umeå Energi Arena Vind",
    ("sandviken", "ferrumarena"): "Sandviken Ferrum Arena",
}
PREFERENS = {
    "slagthusetsaluhallen": 10, "hamburgerbors": 10, "nalen": 10,
    "kollektivetlivet": 10, "kollektivetlivetstadsgardsterminalen": 10,
    "circus": 10, "cirkus": 10, "aveny": 10, "liseberg": 10,
    "huskvarnafolketspark": 10,
    "umeaenergiarenavind": 10, "sandvikenferrumarena": 10,
    "katalinandallthatjazz": 10, "lillevega": 10,
    "pumpehusetkransalen": 10, "pumpehusetsortsal": 10,
    "scandinavium": 10, "monument": 10,
    "seorten": -10, "storascen": -5, "lillascen": -5, "storasalen": -5,
}


@functools.lru_cache(maxsize=1)
def fixregister():
    """Exakta, källverifierade korrigeringar. En ny, okänd länk träffas inte."""
    return las(os.path.join(MAPP, "kvalitetsfixar.json"), [])


def fixalias(konserter):
    """Källornas ursprungliga rader för konserter som redan rättats i kalendern. Används i urvalet, så att
    en rättad konsert känns igen och inte läggs in på nytt med källans gamla datum, namn eller lokal."""
    finns = {_radnyckel(c): c for c in konserter}
    ut = []
    for f in fixregister():
        rader = [dict(zip(("a", "i", "c", "v", "u"), rad)) for rad in f["rader"]]
        rattad = next((finns[k] for r in rader if (k := _radnyckel({**r, **f["satt"]})) in finns), None)
        if rattad:
            ut += [{**r, "co": rattad.get("co")} for r in rader]
    return ut


def _radnyckel(c):
    return (c["a"], c["i"], c["c"], c.get("v"), c.get("u"))


def _position(vp, c):
    return vp.get(f"{c.get('v')}|{c['c']}")


def _poang(c, vp):
    return (PREFERENS.get(norm(c.get("v")), 0), bool(_position(vp, c)), len(c.get("v") or ""))


def _merge(a, b, vp):
    # Välj visningsrad efter lokal, men behåll äldsta tilläggsdatum och alla supportband.
    bas, annan = (a, b) if _poang(a, vp) >= _poang(b, vp) else (b, a)
    c = {**annan, **bas}
    if a.get("ad") and b.get("ad"):
        c["ad"] = min(a["ad"], b["ad"])
    band = unika([n for r in (a, b) for n in re.split(r"\s*,\s*", (r.get("s") or "")) if n and norm(n) != norm(c["a"])])
    if band:
        c["s"] = ", ".join(band)
    elif "s" in c:
        del c["s"]
    return c


def lokalbas(v):
    """Lokalnamn utan sal-/scensuffix: 'Pumpehuset - Kransalen' -> 'pumpehuset'."""
    return norm(re.split(r"\s+[-–—]\s+|,\s*", (v or "").strip(), maxsplit=1)[0])


def samma_lokal_med_sal(a, b):
    """Samma lokal när bara ena raden har ett sal-/scensuffix (efter ' - ' eller ','). Kräver minst 5 tecken."""
    x, y = a.get("v") or "", b.get("v") or ""
    bx, by = lokalbas(x), lokalbas(y)
    return len(bx) >= 5 and bx == by and (norm(x) == bx or norm(y) == by)


def slå_ihop_salsuffix(ut, vp):
    """Samma artist, datum och ort på samma lokal där bara salen skiljer. Två olika event-ID:n
    (källan anger två shows) slås aldrig ihop."""
    ut2, index = [], {}
    for c in ut:
        nyckel = (norm(c["a"]), c["i"], norm(c.get("co")), ortnyckel(c["c"], c.get("v")))
        for j in index.get(nyckel, ()):
            g = ut2[j]
            e1, e2 = event_id(g.get("u")), event_id(c.get("u"))
            if samma_lokal_med_sal(g, c) and (not e1 or not e2 or e1 == e2):
                ut2[j] = _merge(g, c, vp)
                break
        else:
            index.setdefault(nyckel, []).append(len(ut2))
            ut2.append(c)
    return ut2


def slå_ihop_support(ut):
    """Ett band som redan står som support på en annan rad med samma event-ID, datum och lokal är samma
    konsert och behöver ingen egen rad. Anger båda raderna varandra som support rörs ingen av dem."""
    def support(c):
        return {norm(n) for n in re.split(r"\s*,\s*", c.get("s") or "") if norm(n)}

    per = collections.defaultdict(list)
    for c in ut:
        if (eid := event_id(c.get("u"))):
            per[(eid, c["i"], ortnyckel(c["c"], c.get("v")), norm(c.get("v")))].append(c)
    bort = {id(b) for rader in per.values() for a in rader for b in rader
            if a is not b and norm(b["a"]) in support(a) and norm(a["a"]) not in support(b)
            and support(b) <= support(a)}
    return [c for c in ut if id(c) not in bort]


def rensa_kalender(kal):
    """En linjär genomgång, utan nätverk. Endast säkra ID:n eller exakta verifierade rättningar."""
    vp = kal.setdefault("VP", {})
    fix = {}
    for nr, f in enumerate(fixregister()):
        for rad in f["rader"]:
            fix[tuple(rad)] = (nr, f)
            # Också den redan rättade raden måste matcha vid nästa körning.
            c = dict(zip(("a", "i", "c", "v", "u"), rad))
            c.update(f["satt"])
            fix[_radnyckel(c)] = (nr, f)
    grupper, ut = {}, []
    for original in kal["C"]:
        c = dict(original)
        if (match := fix.get(_radnyckel(c))):
            nr, f = match
            c.update(f["satt"])
            eid = event_id(c.get("u"))
            nyckel = (norm(c["a"]), c["i"], norm(c.get("co")), ortnyckel(c["c"], c.get("v")), eid) if eid else ("verifierad", nr)
        else:
            arena = ARENAER.get((norm(c["c"]), norm(c.get("v"))), c.get("v"))
            if arena != c.get("v"):
                gammal = f"{c.get('v')}|{c['c']}"
                ny = f"{arena}|{c['c']}"
                if gammal in vp and ny not in vp:
                    vp[ny] = vp[gammal]
                c["v"] = arena
            eid = event_id(c.get("u"))
            nyckel = (norm(c["a"]), c["i"], norm(c.get("co")), ortnyckel(c["c"], c.get("v")), eid) if eid else None
        if nyckel is not None and nyckel in grupper:
            i = grupper[nyckel]
            ut[i] = _merge(ut[i], c, vp)
        else:
            if nyckel is not None:
                grupper[nyckel] = len(ut)
            ut.append(c)

    ut = slå_ihop_support(slå_ihop_salsuffix(ut, vp))

    # Korrekt lokalförälder för namngivna rum. Återanvänd verifierade befintliga punkter.
    for barn, foralder in (
        (f"{SALUHALLEN}|Malmö", "Slagthuset|Malmö"),
        ("Nalen – Stora Salen|Stockholm", "Nalen|Stockholm"),
        ("Kollektivet Livet – Stora Scen|Stockholm", "Kollektivet Livet|Stockholm"),
        ("Kollektivet Livet – Lilla Scen|Stockholm", "Kollektivet Livet|Stockholm"),
        ("Pumpehuset - Kransalen|Köpenhamn", "Pumpehuset|Köpenhamn"),
        ("Pumpehuset - Sort sal|Köpenhamn", "Pumpehuset|Köpenhamn"),
        ("Lille VEGA|Köpenhamn", "VEGA|Köpenhamn"),
    ):
        if vp.get(foralder):
            vp[barn] = vp[foralder]
    # Generiska scennamn utan belagd adress får ortens reservpunkt, inte
    # de felaktiga specifika punkterna som hittades vid granskningen.
    for nyckel, felpunkt in (
        ("Stora Scen|Stockholm", [59.3231, 18.097]),
        ("Lilla Scen|Stockholm", [59.3231, 18.097]),
        ("Nya Cirkus|Stockholm", [59.3704, 18.0045]),
    ):
        if vp.get(nyckel) == felpunkt:
            vp[nyckel] = None
    for alias in ("Saluhallen", "Slagthuset Saluhallen"):
        if vp.get(f"{SALUHALLEN}|Malmö"):
            vp.pop(f"{alias}|Malmö", None)
    # Sätt rätt ortscentrum för Salo (Musine ligger i centrum); befintlig punkt.
    if kal.get("CO", {}).get("Salo") == [60.29, 23.27] and vp.get("Ravintola Musine|Salo") == [60.3864, 23.1299]:
        kal["CO"]["Salo"] = [round(x, 2) for x in vp["Ravintola Musine|Salo"]]
    bort = len(kal["C"]) - len(ut)
    kal["C"] = sorted(ut, key=lambda c: c["i"])
    return bort


def kvalitetsrapport(kal):
    """Skrivskyddad rapport för manuell separat körning; gissar aldrig bort poster."""
    grupper = collections.defaultdict(list)
    for c in kal["C"]:
        grupper[(norm(c["a"]), c["i"])].append(c)
    dubletter = [v for v in grupper.values() if len(v) > 1]
    print(f"{len(kal['C'])} konserter; {len(dubletter)} grupper med samma artist/datum (kontrollera ort/länk)")
    for rader in dubletter:
        print(" | ".join(f"{r['a']} {r['i']} {r['c']} {r.get('v')} {r.get('u')}" for r in rader))
    biljetter = collections.defaultdict(list)
    for c in kal["C"]:
        if (eid := event_id(c.get("u"))):
            biljetter[(eid, c["i"])].append(c)
    for rader in biljetter.values():
        if len({norm(c["a"]) for c in rader}) > 1:
            print("Kontrollera gemensam biljett för flera artister:", ", ".join(c["a"] for c in rader),
                  rader[0]["i"], rader[0].get("u"))
    vp = kal.get("VP", {})
    arenor = {(c.get("v") or "", c["c"]) for c in kal["C"]}
    saknas = 0
    for arena, ort in sorted(arenor):
        pos, mitt = vp.get(f"{arena}|{ort}"), kal["CO"].get(ort)
        if not pos:
            saknas += 1
            if norm(arena) in {"storascen", "lillascen", "storasalen", "nyacirkus", "seorten"}:
                print(f"Kontrollera lokalnamn {arena}, {ort}")
        elif mitt:
            d = math.hypot((pos[0]-mitt[0])*111, (pos[1]-mitt[1])*111*math.cos(math.radians(pos[0])))
            if d > 8:
                print(f"Kontrollera kartposition {arena}, {ort}: {d:.1f} km från orten")
    print(f"{saknas} arenor saknar specifik punkt")


if __name__ == "__main__":
    import sys
    kal = las(KAL)
    if "--prov" in sys.argv[1:]:
        import time
        start = time.perf_counter()
        bort = rensa_kalender(kal)
        print(f"Prov utan skrivning: {bort} sammanlagda poster, {(time.perf_counter()-start)*1000:.1f} ms")
    kvalitetsrapport(kal)
