"""Sammanslagning av källor, rapport, kandidater och manuella kommandon (lyssnare, lägg-till, hoppa)."""
import re
import sys
from grund import BAND, HOPPADE, IDAG, KAL, KALLOR, KAND, RAPPORT, REGLER, ar_icke_rock, favoriter, huvudband, las, lyssnare_text, norm, skriv, stad, svdatum, unika
from kallor import spelning_biljett
from bandinfo import band_db, band_lyssnare, deezer_fans, spotapi, spotapi_band






def slå_upp(db, band):
    if band in db:
        return db[band]
    n = norm(band)
    for k, v in db.items():
        if norm(k) == n:
            return v
    return None


def nyckel(band, datum):
    return norm(huvudband(band)) + "|" + datum


def bandnyckel(namn):
    """Striktare än norm för jämförelse mellan källor: '&' och 'and' räknas som samma sak."""
    namn = re.sub(r"\s*\(.*\)\s*$", "", str(namn))
    return norm(re.sub(r"\s*&\s*|\s+and\s+|\s+och\s+", " ", namn, flags=re.I))


def samma_band(a, b):
    """Sant om två bandnamn är samma huvudakt, även med tillägg som 'featuring ...' eller 'with ...'
    ('Slash' = 'SLASH featuring Myles Kennedy', 'Uncle Acid & The Deadbeats' = 'Uncle Acid and The Deadbeats')."""
    if norm(huvudband(a)) and norm(huvudband(a)) == norm(huvudband(b)):
        return True
    x, y = bandnyckel(a), bandnyckel(b)
    if not x or not y:
        return False
    if x == y:
        return True
    kort, lang = sorted((x, y), key=len)
    return len(kort) >= 4 and lang.startswith(kort) and re.match(
        r"(featuring|feat|ft|with|med|plus|support|special|live|tour|\d{4})", lang[len(kort):]) is not None


KALLRANG = {"livenation.se": 0, "livenation.dk": 0, "livenation.no": 0, "livenation.fi": 0, "livenation.de": 0,
            "livenation.nl": 0, "livenation.be": 0, "livenation.pl": 0, "livenation.co.uk": 0, "livenation.fr": 0,
            "livenation.es": 0, "livenation.it": 0, "livenation.at": 0, "livenation.cz": 0, "vega.dk": 1, "kafedeluxe.se": 2, "allthingslive.se": 2,
            "spelning.se": 3}
STATUSRANG = {"Slutsålt": 0, "Få biljetter kvar": 1, "Till salu": 2, "Okänd": 3}


def basta_biljett(grupp):
    """Bästa biljettlänken i en grupp av samma konsert: en direktlänk till biljettsäljaren
    (Live Nation/Ticketmaster först), annars None så att arrangörens sida används."""
    for e in sorted(grupp, key=lambda e: KALLRANG.get(e["kalla"], 9)):
        b = e.get("biljett")
        if b and not ar_sammanstallning(b):
            return b
    return None


def sla_ihop(evenemang):
    """Slår ihop samma konsert från flera källor (samma dag, samma stad, samma huvudband).
    Posten från den bästa källan behålls (Live Nation, VEGA, Kafé de luxe, spelning.se),
    kompletterad med de andras genrer, Spotify-ID, pris, koordinater och känd biljettstatus.
    Bästa biljettlänken väljs bland alla källorna. 'kallor' listar var konserten hittades."""
    per_dag, sedda = {}, set()
    for e in sorted(evenemang, key=lambda e: KALLRANG.get(e["kalla"], 9)):
        if (e["kalla"], e["kalla_id"]) in sedda:  # samma post under två genrer på Live Nation
            continue
        sedda.add((e["kalla"], e["kalla_id"]))
        lista = per_dag.setdefault((e["datum"], norm(e.get("stad"))), [])
        for g in lista:
            if g[0]["kalla"] != e["kalla"] and samma_band(g[0]["band"][0], e["band"][0]):
                g.append(e)
                break
        else:
            lista.append([e])
    ut = []
    for lista in per_dag.values():
        for g in lista:
            if len(g) == 1:
                ut.append({**g[0], "kallor": [g[0]["kalla"]]})
                continue
            bas = dict(g[0])
            bas["kallor"] = sorted({e["kalla"] for e in g}, key=lambda k: KALLRANG.get(k, 9))
            bas["genrer"] = sorted({x for e in g for x in e.get("genrer") or [] if x})
            bas["spotify"] = {k: v for e in reversed(g) for k, v in (e.get("spotify") or {}).items()}
            bas["status"] = min((e["status"] for e in g), key=lambda x: STATUSRANG.get(x, 3))
            for falt in ("pris", "lat", "lon"):
                if bas.get(falt) is None:
                    bas[falt] = next((e[falt] for e in g if e.get(falt) is not None), None)
            bas["biljett"] = basta_biljett(g)
            # kortaste namnet på huvudbandet ('Slash' i stället för 'SLASH featuring Myles Kennedy ...'),
            # de andra sparas så att lyssnarsiffran hittas oavsett stavning
            namn = list(dict.fromkeys(e["band"][0] for e in g))
            stod = unika([b for e in g for b in e["band"][1:]])
            bas["band"] = [min(namn, key=len)] + [b for b in stod if not samma_band(b, min(namn, key=len))]
            bas["namnvarianter"] = namn
            ut.append(bas)
    return ut


def spotify_lyssnare_kandidat(db, hb, e):
    """Månadslyssnare på Spotify för ett nytt band, från SpotAPI-jobbets sökning (spotapi.json, "sok").
    Sparas i band.json. Ger None om SpotAPI saknades eller bandet inte hittades; då tar Deezer över."""
    sok = spotapi().get("sok") or {}
    for v in [hb] + list(e.get("namnvarianter") or []):
        sid = sok.get(v)
        sp = spotapi_band(sid)
        if sp and sp.get("lyssnare"):
            db.setdefault(hb, {}).setdefault("spotify", sid)
            return band_lyssnare(db, hb, sid)[0]
    return None


def cmd_rapport(args):
    """Rapport och kandidater. Med "--samla" skrivs inget; i stället ges mängden band som behöver en
    lyssnarsiffra (används av spotapi_hamta.py, så att nya band kan kontrolleras mot Spotify)."""
    samla = set() if "--samla" in (args or []) else None
    regler = las(REGLER)
    kal = las(KAL)
    db = band_db()
    k = las(KALLOR)
    if not k:
        sys.exit("Kör 'hamta' först.")
    i_kalendern = {nyckel(c["a"], c["i"]) for c in kal["C"]}
    # även support-band räknas, så att en förbandsspelning inte blir en dubblett
    for c in kal["C"]:
        for s in re.split(r"\s*,\s*", c.get("s", "")):
            if s:
                i_kalendern.add(nyckel(s, c["i"]))
    i_kalendern_band = {norm(c["a"]) for c in kal["C"]}
    bort = {norm(x) for x in regler["uteslut_band"]}
    hoppade = set(las(HOPPADE, []))
    alltid = [norm(x) for x in regler["alltid_med_arena"]]
    fran, till = regler["fran"], regler["till"]
    gräns, lag, hog = regler["lyssnargrans"], regler["lyssnare_min"], regler["lyssnare_markera_under"]

    # samma konsert från flera källor slås ihop (Live Nation vinner, bästa biljettlänken behålls)
    grupper, sammanslagna = {}, 0
    for e in sla_ihop(x for x in k["evenemang"]
                      if x["land"] in regler["lander"] and fran <= x["datum"] <= till):
        sammanslagna += len(e["kallor"]) - 1
        nk = nyckel(e["band"][0], e["datum"])
        if nk not in grupper or KALLRANG.get(e["kalla"], 9) < KALLRANG.get(grupper[nk]["kalla"], 9):
            grupper[nk] = e
    kal_per_dag = {}
    for c in kal["C"]:
        kal_per_dag.setdefault(c["i"], []).append(c)

    kand, saknar, under, dubbletter, smaband = [], {}, 0, 0, 0
    for key, e in sorted(grupper.items(), key=lambda kv: kv[1]["datum"]):
        if key in i_kalendern or any(samma_band(c["a"], e["band"][0]) and norm(stad(c["c"])) == norm(e["stad"])
                                     for c in kal_per_dag.get(e["datum"], [])):
            dubbletter += 1
            continue
        if key in hoppade:
            continue
        hb = e["band"][0]
        if any(norm(v) in bort for v in e.get("namnvarianter") or [hb]):
            continue
        genrer = " ".join(e["genrer"]).lower()
        if ar_icke_rock((slå_upp(db, hb) or {}).get("genre"), regler) and norm(hb) not in favoriter():
            continue  # genredatan säger pop/hiphop/folk m.m. (t.ex. Role Model)
        if not genrer and any(norm(v) in i_kalendern_band for v in e.get("namnvarianter") or [hb]):
            genrer = "rock"  # källan saknar genrer (All Things Live, Kafé de luxe), men bandet finns redan
        if not any(g in genrer for g in regler["genre_ord"]):
            continue
        # pop med lite rock (James Blunt, Westlife) bort, om inget hårdare finns med
        hard = any(g in genrer for g in regler["hard_genre_ord"])
        if not hard and (re.search(r"\bpop\b", genrer) or any(g in genrer for g in regler["mjuka_genre_ord"])):
            continue
        arena_ok = any(a in norm(e["arena"]) for a in alltid)
        info = next((i for v in [hb] + (e.get("namnvarianter") or []) if (i := slå_upp(db, v))
                     and i.get("lyssnare") is not None), None) or slå_upp(db, hb) or {}
        n = info.get("lyssnare")
        if n is None and not arena_ok:
            if samla is not None:  # samlingsläge (spotapi-jobbet): vilka band behöver en lyssnarsiffra?
                samla.add(hb)
                continue
            n = spotify_lyssnare_kandidat(db, hb, e)  # Spotify först (via SpotAPI-jobbet), Deezer är reserv
        if n is None and not arena_ok:
            fans = deezer_fans(db, hb)
            if fans is not None and fans < regler["deezer_fans_under_bort"]:
                smaband += 1
                continue
            if fans is not None and fans >= regler["deezer_fans_over_med"]:
                kand.append({**e, "lyssnare": None, "deezer_fans": fans, "under_grans": False,
                             "arena_undantag": False})
                continue
            if fans:  # gränsfall: med, enligt Tim (16 dec)
                kand.append({**e, "lyssnare": None, "deezer_fans": fans, "under_grans": False,
                             "arena_undantag": False, "gransfall": True})
                continue
            saknar.setdefault(hb, []).append(f"{e['datum']}, finns inte på Deezer")
            continue
        if not arena_ok and n < lag:
            under += 1
            continue
        kand.append({**e, "lyssnare": n, "under_grans": (n is not None and n < hog),
                     "arena_undantag": arena_ok})
    if samla is not None:
        return samla
    skriv(BAND, db)
    kand.sort(key=lambda c: c["datum"])
    for i, c in enumerate(kand, 1):
        c["id"] = f"K{i}"
    skriv(KAND, kand)

    rader = [f"# Konsertrapport {IDAG.isoformat()}", "",
             f"Källor hämtade {k['hamtad']}. {len(grupper)} rock/metal-evenemang i {', '.join(regler['lander'])} "
             f"{fran}–{till}. {sammanslagna} dubbletter mellan källor slogs ihop, {dubbletter} finns redan i kalendern, {under} är under {lag:,} lyssnare och {smaband} är små band enligt Spotify eller Deezer.".replace(f"{lag:,}", f"{lag:,}".replace(",", " ")), ""]
    if k["fel"]:
        rader += ["**Fel vid hämtning:** " + "; ".join(k["fel"]), ""]
    rader += [f"## Nya konserter som klarar gränsen ({len(kand)})", "",
              "| id | datum | band | stad | arena | lyssnare | status | källa |", "|---|---|---|---|---|---|---|---|"]
    for c in kand:
        if c["arena_undantag"] and c["lyssnare"] is None:
            ly = "undantag (arena)"
        elif c["lyssnare"] is None:
            ly = (f"? (Deezer {c['deezer_fans']:,} fans)".replace(",", " ")
                  + (" gränsfall" if c.get("gransfall") else ""))
        else:
            ly = f"{c['lyssnare']:,}".replace(",", " ") + (" *" if c["under_grans"] else "")
        rader.append(f"| {c['id']} | {c['datum']} | {', '.join(c['band'][:3])} | {c['stad']} | {c['arena']} | "
                     f"{ly} | {c['status']} | {' + '.join(c.get('kallor') or [c['kalla']])} |")
    rader += ["", "\\* under 120 000: skriv ut siffran på kortet.", "",
              f"## Band som saknar lyssnarsiffra ({len(saknar)})", "",
              "Banden hittades varken på Spotify eller Deezer. Ta med dem som verkar vara rock eller metal.", ""]
    rader += [f"- {b} ({', '.join(d)})" for b, d in sorted(saknar.items())]
    with open(RAPPORT, "w", encoding="utf-8") as f:
        f.write("\n".join(rader) + "\n")
    print("\n".join(rader[:6]))
    print(f"Rapport: {RAPPORT}")


def cmd_lyssnare(args):
    db = band_db()
    for a in args:
        b, _, n = a.rpartition("=")
        n = int(re.sub(r"\D", "", n))
        db.setdefault(b.strip(), {}).update({"lyssnare": n, "datum": IDAG.isoformat(), "kalla": "streamclout"})
    skriv(BAND, db)
    print(f"Sparade {len(args)} band.")


def kanon(kal, namn):
    """Använd kalenderns stavning om bandet redan finns ('KALEO' -> 'Kaleo')."""
    n = norm(namn)
    for falt in ("SID", "LS", "TT", "IB"):
        for k in kal[falt]:
            if norm(k) == n:
                return k
    return namn


def cmd_lagg_till(args):
    kal, kand, db = las(KAL), {c["id"]: c for c in las(KAND, [])}, band_db()
    regler = las(REGLER)
    lagda, saknas = [], []
    for kid in args:
        c = kand.get(kid)
        if not c:
            print(f"Okänt id: {kid}", file=sys.stderr)
            continue
        hb = kanon(kal, c["band"][0])
        if not c.get("biljett") and c["kalla"] == "spelning.se":
            c["biljett"] = spelning_biljett(c["lank"])
        post = {"ad": IDAG.isoformat(), "a": hb, "co": c["land"], "c": c["stad"], "v": c["arena"],
                "d": svdatum(c["datum"]), "i": c["datum"], "u": c.get("biljett") or c["lank"]}
        if len(c["band"]) > 1:
            post["s"] = ", ".join(kanon(kal, b) for b in c["band"][1:])
        kal["C"].append(post)
        info = slå_upp(db, hb) or {}
        sid = c["spotify"].get(hb) or info.get("spotify")
        if sid:
            kal["SID"].setdefault(hb, sid)
        for s, sid in c["spotify"].items():
            kal["SID"].setdefault(kanon(kal, s), sid)
        if c["lyssnare"]:
            kal["LS"].setdefault(hb, lyssnare_text(c["lyssnare"]))
        if info.get("genre"):
            kal["GN"].setdefault(hb, info["genre"])
        if c["status"] in ("Slutsålt", "Få biljetter kvar"):
            kal["TS"][f"{hb}|{c['datum']}"] = c["status"]
        if c["stad"] not in kal["CO"] and c.get("lat"):
            kal["CO"][c["stad"]] = [round(c["lat"], 2), round(c["lon"], 2)]
        lagda.append(f"{hb} {c['datum']} {c['stad']}")
        if hb not in kal["TT"] or hb not in kal["IB"]:
            saknas.append(hb)
    kal["C"].sort(key=lambda x: x["i"])
    skriv(KAL, kal)
    print("Inlagda:\n  " + "\n  ".join(lagda))
    if saknas:
        print("Topplåtar (TT) eller bild (IB) saknas för: " + ", ".join(sorted(set(saknas))))
    _ = regler


SAMMANSTALLNING = ("songkick.com", "hurbra.se", "eventworld.com", "concerts50", "mynewsdesk", "allthingslive")
# Länkar som bara pekar på en översiktssida (ingen enskild konsert) räknas också som sammanställning
OVERSIKTSLANKAR = (re.compile(r"ticketsweden\.se/evenemang/ar/\d{4}/?$"),
                   re.compile(r"ticketsweden\.se/?$"), re.compile(r"axs\.com/se/?$"))


def ar_sammanstallning(url):
    """True om länken är en aggregator eller en generell översiktssida, inte säljarens egen eventsida."""
    return bool(url) and (any(x in url for x in SAMMANSTALLNING) or any(r.search(url) for r in OVERSIKTSLANKAR))


def cmd_hoppa(args):
    """Kandidater som inte ska med. De visas inte i kommande rapporter."""
    kand = {c["id"]: c for c in las(KAND, [])}
    h = las(HOPPADE, [])
    for kid in args:
        if kid in kand:
            h.append(nyckel(kand[kid]["band"][0], kand[kid]["datum"]))
    skriv(HOPPADE, sorted(set(h)))
    print(f"Hoppar över {len(args)} kandidater framöver.")
