"""Sammanslagning av källor, rapport, kandidater och manuella kommandon (lyssnare, lägg-till, hoppa)."""
import re
import sys
from grund import TRIBUTE_ORD, BAND, HOPPADE, IDAG, KAL, KALLOR, KAND, RAPPORT, REGLER, ar_icke_rock, ar_rock, favoriter, huvudband, las, lyssnare_text, norm, skriv, stad, svdatum, unika
from kallor import KALLHALSA, spelning_biljett
from kvalitet import event_id, fixalias, samma_event, ortnyckel, SALUHALLEN
from bandinfo import band_db, band_lyssnare, spotapi, spotapi_band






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
    namn = str(namn)
    m = re.search(r"\s+\((.*)\)\s*$", namn)
    if m and not TRIBUTE_ORD.search(m.group(1)):  # '(Tribute)' behålls: tributeband är inte originalbandet
        namn = namn[:m.start()]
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


def dela_gaster(e, kanda):
    """"SLASH featuring Myles Kennedy and The Conspirators" blir Slash med gästerna som support, så att bandet inte
    får en egen dubblett i kalendern. Bara när huvudakten är känd: den står själv i källans bandlista eller i kanda."""
    delar = re.split(r"\s+(?:featuring|feat\.?|ft\.?)\s+", e["band"][0], maxsplit=1, flags=re.I)
    if len(delar) < 2:
        return e
    hb, gaster = delar
    egen = next((b for b in e["band"][1:] if norm(b) == norm(hb)), None)
    if not norm(hb) or not egen and norm(hb) not in kanda:
        return e
    ovriga = [b for b in e["band"][1:] if norm(b) != norm(hb) and norm(b) not in norm(gaster)]
    return {**e, "band": [egen or hb, gaster] + ovriga}


KALLRANG = {"livenation.se": 0, "livenation.dk": 0, "livenation.no": 0, "livenation.fi": 0, "livenation.de": 0,
            "livenation.nl": 0, "livenation.be": 0, "livenation.pl": 0, "livenation.co.uk": 0, "livenation.fr": 0,
            "livenation.es": 0, "livenation.it": 0, "livenation.at": 0, "livenation.cz": 0, "vega.dk": 1, "kafedeluxe.se": 2, "allthingslive.se": 2,
            "metalgigs.se": 2, "spelning.se": 3}
STATUSRANG = {"Slutsålt": 0, "Få biljetter kvar": 1, "Till salu": 2, "Okänd": 3}


def basta_biljett(grupp):
    """Bästa biljettlänken i en grupp av samma konsert: en direktlänk till biljettsäljaren
    (Live Nation/Ticketmaster först), annars None så att arrangörens sida används."""
    for e in sorted(grupp, key=lambda e: KALLRANG.get(e["kalla"], 9)):
        b = e.get("biljett")
        if b and not ar_sammanstallning(b):
            return b
    return None




def saluhallen_namn(arena, ort):
    """Samla verifierade namnvarianter för Saluhallen i Malmö, inte andra orter."""
    if norm(ort) == "malmo" and norm(arena) in {"saluhallen", "slagthusetsaluhallen"}:
        return SALUHALLEN
    return arena


def samma_arena(a, b, ort, lank_a=None, lank_b=None):
    a, b = saluhallen_namn(a, ort), saluhallen_namn(b, ort)
    x, y = event_id(lank_a), event_id(lank_b)
    if x and y:
        if x == y:
            return True
        if x[0] == y[0]:
            return False  # två olika ID:n hos samma säljare kan vara separata föreställningar
    if not a or not b or norm(a) == norm(b):
        return True
    # "Stora salen" är "Kulturens Hus - Stora salen": källorna anger ibland bara salen, ibland lokal och sal.
    def delar(v):
        return {norm(d) for d in re.split(r"\s+[-–—]\s+|,\s*", re.sub(r"\s*\(.*?\)", "", v)) if len(norm(d)) >= 4}
    return norm(a) in delar(b) or norm(b) in delar(a)


def sammanslagna_bort(band, spotify):
    """Källor listar ibland en sammanslagen rad ("X & Y") och X och Y var för sig, med samma Spotify-ID som X
    (Live Nation Oslo). Då är raden bara en dubblett och tas bort. Ett riktigt bandnamn med "&" har eget ID eller
    står inte med delarna var för sig, och behålls."""
    ut = []
    for b in band:
        delar = [d.strip() for d in b.split(" & ")] if " & " in b else []
        if (len(delar) >= 2 and all(d in band for d in delar) and spotify.get(b)
                and spotify.get(b) == spotify.get(delar[0])):
            continue
        ut.append(b)
    return ut


def huvud_forst(band, n_hb, n, kval_band, lag):
    """Bandlistan med den akt som kvalificerar först, om huvudbandet saknar siffra eller är under gränsen (källans
    ordning är inte alltid huvudaktens ordning, t.ex. Doomopolis). Annars oförändrad. Okänd siffra räknas inte som 0."""
    if kval_band and kval_band != band[0] and (n_hb is None or n_hb < lag) and kval_band in band:
        return [kval_band] + [b for b in band if b != kval_band]
    return list(band)


def samma_akt_i_rad(c, huvud):
    """Finns akten redan på kalenderraden c, som huvudband eller som support? Källans ordning spelar ingen roll."""
    return any(samma_band(b, huvud) for b in [c["a"]] + re.split(r"\s*,\s*", c.get("s", "")) if b)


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
        e = {**e, "arena": saluhallen_namn(e.get("arena"), e.get("stad"))}
        lista = per_dag.setdefault((e["datum"], norm(e.get("land")), ortnyckel(e.get("stad"), e.get("arena"))), [])
        for g in lista:
            if ((g[0]["kalla"] != e["kalla"] or samma_event(g[0].get("biljett") or g[0].get("lank"),
                                                               e.get("biljett") or e.get("lank")))
                    and samma_band(g[0]["band"][0], e["band"][0])
                    and samma_arena(g[0].get("arena"), e.get("arena"), e.get("stad"),
                                    g[0].get("biljett") or g[0].get("lank"), e.get("biljett") or e.get("lank"))):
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
            if any(e.get("arena") == SALUHALLEN for e in g):
                bas["arena"] = SALUHALLEN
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


MAX_SUPPORT_UPPSLAG = 8  # nya Spotify-uppslag per evenemang (supportband efter huvudbandet); redan kända siffror läses alltid från cachen

def ar_tribute(e):
    """Tribute- och coverband: Live Nations tagg arts-and-culture, spelning.se:s tagg tribute eller tribute-ord i namnet."""
    tagg = {g.lower() for g in e.get("genrer") or []}
    return (bool(tagg & {"arts-and-culture", "tribute"})
            or bool(TRIBUTE_ORD.search(f"{e['namn']} {e['band'][0]}"))
            or bool(re.search(r"\bkrogshow(?:en|er|erna)?\b", e["namn"], re.I))
            # "The Very Best of Thin Lizzy" med Kee Marcello är en hyllning; bandets eget "Best of" är det inte
            or bool(re.search(r"\b(?:very )?best of\s+(?!" + re.escape(e["band"][0]) + r")\w", e["namn"], re.I)
                    and not re.search(r"\bbest of\s+(?:the\s+)?(?:\d|tour|hits|songs|years|all)", e["namn"], re.I))
            # "Celebrating Meat Loaf" är en hyllning, men "Celebrating 30 years" är bandets egen turné
            or bool(re.search(r"\bcelebrat(?:ing|ion of)\s+(?:the (?:music|songs) of\s+)?" + re.escape(e["band"][0]), e["namn"], re.I)))


def spotify_id_konflikt(db, band, sid):
    """En cached lyssnarsiffra får inte användas för en annan Spotify-artist."""
    sparat = (slå_upp(db, band) or {}).get("spotify") if sid else None
    return bool(sparat and sparat != sid)


def spotify_lyssnare_kandidat(db, hb, e):
    """Månadslyssnare på Spotify för ett nytt band, från SpotAPI-jobbets sökning (spotapi.json, "sok").
    Sparas i band.json. Ger None om SpotAPI saknades eller bandet inte hittades; då prövas bandet igen."""
    sok = spotapi().get("sok") or {}
    kallsid = slå_upp(e.get("spotify") or {}, hb)
    sids = [kallsid] if kallsid else [sok.get(v) for v in [hb] + list(e.get("namnvarianter") or [])]
    for sid in sids:
        if spotify_id_konflikt(db, hb, sid):
            continue
        sp = spotapi_band(sid)
        if sp and sp.get("lyssnare"):
            db.setdefault(hb, {}).setdefault("spotify", sid)
            return band_lyssnare(db, hb, sid)[0]
    return None


def kallstatistik(k, regler, grupper, kand, bort_per):
    """Nytta per källa: hämtade (i länderna/perioden), unika bidrag (bara den källan hade konserten),
    nya kandidater, samt bortfiltrerade per orsak. Används för att väga nytta mot underhåll."""
    kallor = {}
    for e in k["evenemang"]:
        if e["land"] in regler["lander"] and regler["fran"] <= e["datum"] <= regler["till"]:
            kallor.setdefault(e["kalla"], {"hamtade": 0, "unika": 0, "kandidater": 0})["hamtade"] += 1
    for e in grupper.values():
        ks = e.get("kallor") or [e["kalla"]]
        if len(ks) == 1 and ks[0] in kallor:
            kallor[ks[0]]["unika"] += 1
    for c in kand:
        for kk in c.get("kallor") or [c["kalla"]]:
            if kk in kallor:
                kallor[kk]["kandidater"] += 1
    return {"datum": IDAG.isoformat(), "kallor": kallor,
            "bortfiltrerade": {o: sum(d.values()) for o, d in bort_per.items()}}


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
    i_kalendern_band = {norm(c["a"]) for c in kal["C"]}
    sid_per_namn = {norm(b): sid for b, sid in kal["SID"].items()}
    bort_namn = {norm(x) for x in regler["uteslut_band"]}
    hoppade = set(las(HOPPADE, []))
    alltid = [norm(x) for x in regler["alltid_med_arena"]]
    fran, till = regler["fran"], regler["till"]
    gräns, lag, hog = regler["lyssnargrans"], regler["lyssnare_min"], regler["lyssnare_markera_under"]

    # samma konsert från flera källor slås ihop (Live Nation vinner, bästa biljettlänken behålls)
    grupper, sammanslagna = {}, 0
    for e in sla_ihop(x for x in k["evenemang"]
                      if x["land"] in regler["lander"] and fran <= x["datum"] <= till):
        sammanslagna += len(e["kallor"]) - 1
        e = dela_gaster(e, i_kalendern_band)
        nk = (nyckel(e["band"][0], e["datum"]), norm(stad(e["stad"])), norm(e.get("arena")),
              event_id(e.get("biljett") or e.get("lank")))
        if nk not in grupper or KALLRANG.get(e["kalla"], 9) < KALLRANG.get(grupper[nk]["kalla"], 9):
            grupper[nk] = e
    kal_per_dag = {}
    for c in kal["C"] + fixalias(kal["C"]):  # även källans rader för redan rättade konserter
        kal_per_dag.setdefault(c["i"], []).append(c)

    kand, saknar, under, dubbletter = [], {}, 0, 0
    bort_per = {}  # orsak -> {källa: antal}, för källstatistiken i rapporten

    def bort(orsak, e):
        d = bort_per.setdefault(orsak, {})
        d[e["kalla"]] = d.get(e["kalla"], 0) + 1

    def tal_for(namn_lista):
        """Högsta kända lyssnarsiffra bland banden (inte summa). None om ingen siffra finns: saknad data är inte 0."""
        v = [i["lyssnare"] for b in namn_lista if (i := slå_upp(db, b)) and i.get("lyssnare") is not None]
        return max(v) if v else None

    for key, e in sorted(grupper.items(), key=lambda kv: kv[1]["datum"]):
        e = {**e, "band": sammanslagna_bort(e["band"], e.get("spotify") or {})}
        if any(
            (not c.get("co") or norm(c.get("co")) == norm(e.get("land")))
            and ortnyckel(c["c"], c.get("v")) == ortnyckel(e["stad"], e.get("arena"))
            and samma_arena(c.get("v"), e.get("arena"), e.get("stad"), c.get("u"), e.get("biljett") or e.get("lank"))
            and samma_akt_i_rad(c, e["band"][0])
            or samma_event(c.get("u"), e.get("biljett") or e.get("lank")) and samma_band(c["a"], e["band"][0])  # samma biljett, annan ort
            for c in kal_per_dag.get(e["datum"], [])
        ):
            dubbletter += 1
            bort("redan i kalendern", e)
            continue
        if nyckel(e["band"][0], e["datum"]) in hoppade:
            bort("hoppad av ägaren", e)
            continue
        hb = e["band"][0]
        namn_hb = unika([hb] + list(e.get("namnvarianter") or []))
        if any(norm(v) in bort_namn for v in namn_hb):
            bort("uteslutet band", e)
            continue
        # Källa före kalenderns ID; undvik att en namne kvalificerar konserten.
        # Bara lokala data används i kontrollen, inga nya nätanrop.
        namn_alla = unika(namn_hb + e["band"])
        kall_id = e.get("spotify") or {}
        huvud_id = next((sid for b in namn_hb if (sid := slå_upp(kall_id, b))), None)
        referenser = {b: slå_upp(kall_id, b) or (huvud_id if b in namn_hb else None)
                      or kal["SID"].get(b) or sid_per_namn.get(norm(b))
                      for b in namn_alla if norm(b) not in bort_namn}
        konflikter = {b for b, sid in referenser.items() if spotify_id_konflikt(db, b, sid)}
        namn_alla = [b for b in namn_alla if b in referenser and b not in konflikter]
        if hb not in konflikter and ar_icke_rock((slå_upp(db, hb) or {}).get("genre"), regler) and norm(hb) not in favoriter():
            bort("genredatan säger inte rock", e)
            continue  # genredatan säger pop/hiphop/folk m.m. (t.ex. Role Model)
        genrer = " ".join(e["genrer"]).lower()
        if not genrer and any(norm(v) in i_kalendern_band for v in e.get("namnvarianter") or [hb]):
            genrer = "rock"  # källan saknar genrer (All Things Live, Kafé de luxe), men bandet finns redan
        if not any(g in genrer for g in regler["genre_ord"]):
            bort("ingen rock/metal-genre i källan", e)
            continue
        # pop med lite rock (James Blunt, Westlife) bort, om inget hårdare finns med
        hard = any(g in genrer for g in regler["hard_genre_ord"])
        # Källornas "pop/rock" räcker inte för att stoppa ett band vars egen genre redan är känd som rock.
        egen = (slå_upp(db, hb) or {}).get("genre") or slå_upp(kal["GN"], hb)
        if not hard and egen and "tribute" not in genrer and ar_rock(egen, regler):
            hard = True
        if not hard and (re.search(r"\bpop\b", genrer) or any(g in genrer for g in regler["mjuka_genre_ord"])):
            bort("pop/mjuk genre", e)
            continue
        if ar_tribute(e) and norm(hb) not in favoriter():
            bort("tribute/cover", e)
            continue
        arena_ok = any(a in norm(e["arena"]) for a in alltid)
        # Alla band på evenemanget räknas lika (inte bara huvudbandet). Det högsta talet gäller, aldrig summan.
        # Två olika tal hålls isär: bandets EGET (visas på kortet, sparas i LS) och evenemangets kvalificerande tal
        # (högsta bland alla band, avgör bara om evenemanget tas med).
        if not arena_ok and (tal_for(namn_alla) is None or tal_for(namn_alla) < lag):
            # Utfallet hänger på fler siffror. Uppslag görs bara för de band som saknar siffra (cachen används först).
            kolla = unika([hb] + e["band"][1:1 + MAX_SUPPORT_UPPSLAG])
            saknas = [b for b in kolla if b in namn_alla and tal_for([b]) is None]
            if samla is not None:  # samlingsläge (spotapi-jobbet): vilka band behöver en lyssnarsiffra?
                samla.update(saknas)
                continue
            for b in saknas:  # Spotify först (via SpotAPI-jobbet), saknade siffror prövas igen
                uppslag = dict(e) if b == hb else {}
                if referenser[b]:
                    uppslag["spotify"] = {b: referenser[b]}
                spotify_lyssnare_kandidat(db, b, uppslag)
                if (tal_for([b]) or 0) >= lag:
                    break  # ett kvalificerande band räcker, fler uppslag behövs inte
        elif samla is not None:
            continue
        n_hb = tal_for([b for b in namn_hb if b in namn_alla])
        n, kval_band = None, None
        for b in namn_alla:
            t = tal_for([b])
            if t is not None and (n is None or t > n):
                n, kval_band = t, b
        # Källans ordning är inte alltid huvudaktens ordning (ett festivalbill listas ibland med en mindre akt först).
        # Om huvudbandet är under gränsen och en annan akt kvalificerar, blir den akten kortets huvudband.
        if huvud_forst(e["band"], n_hb, n, kval_band, lag) != e["band"]:
            e = {**e, "band": huvud_forst(e["band"], n_hb, n, kval_band, lag)}
            n_hb = n
        eget = {"lyssnare": n_hb, "kval_lyssnare": n, "kval_band": kval_band}
        if arena_ok or (n is not None and n >= lag):
            kand.append({**e, **eget, "under_grans": (n_hb is not None and n_hb < hog),
                         "arena_undantag": arena_ok and (n is None or n < lag)})
            continue
        if n is not None:  # känd siffra men under 80 000 på samtliga band
            under += 1
            bort(f"under {lag:,} lyssnare på alla band".replace(",", " "), e)
            continue
        if hb in konflikter:
            bort("Spotify-ID-konflikt", e)
            continue  # samma namn är inte en säker matchning vid en känd identitetskonflikt
        saknar.setdefault(hb, []).append(f"{e['datum']}, saknar Spotify-lyssnare")  # prövas igen
        bort("saknar lyssnardata (prövas igen)", e)
    if samla is not None:
        return samla
    skriv(BAND, db)
    kand.sort(key=lambda c: c["datum"])
    for i, c in enumerate(kand, 1):
        c["id"] = f"K{i}"
    skriv(KAND, kand)

    rader = [f"# Konsertrapport {IDAG.isoformat()}", "",
             f"Källor hämtade {k['hamtad']}. {len(grupper)} rock/metal-evenemang i {', '.join(regler['lander'])} "
             f"{fran}–{till}. {sammanslagna} dubbletter mellan källor slogs ihop, {dubbletter} finns redan i kalendern, {under} har under {lag:,} lyssnare på alla band och {len(saknar)} band saknar verifierade lyssnardata.".replace(f"{lag:,}", f"{lag:,}".replace(",", " ")), ""]
    if k["fel"]:
        rader += ["**Fel vid hämtning:** " + "; ".join(k["fel"]), ""]
    rader += [f"## Nya konserter som klarar gränsen ({len(kand)})", "",
              "| id | datum | band | stad | arena | lyssnare | status | källa |", "|---|---|---|---|---|---|---|---|"]
    for c in kand:
        kv = ""
        if c.get("kval_band") and c["kval_band"] != c["band"][0]:  # evenemanget kvalificerade via ett annat band
            kv = f" (kval: {c['kval_band']} {c['kval_lyssnare']:,})".replace(",", " ")
        if c["arena_undantag"] and c["lyssnare"] is None:
            ly = "undantag (arena)"
        else:
            ly = (f"{c['lyssnare']:,}".replace(",", " ") if c["lyssnare"] else "okänd") + (" *" if c["under_grans"] else "")
        rader.append(f"| {c['id']} | {c['datum']} | {', '.join(c['band'][:3])} | {c['stad']} | {c['arena']} | "
                     f"{ly}{kv} | {c['status']} | {' + '.join(c.get('kallor') or [c['kalla']])} |")
    rader += ["", "\\* under 120 000: skriv ut siffran på kortet.", "",
              f"## Band som saknar lyssnarsiffra ({len(saknar)})", "",
              "Ingen verifierad Spotify-lyssnarsiffra. Kandidaterna prövas igen vid nästa körning.", ""]
    rader += [f"- {b} ({', '.join(d)})" for b, d in sorted(saknar.items())]
    stat = kallstatistik(k, regler, grupper, kand, bort_per)
    rader += ["", "## Källstatistik", "", "| källa | hämtade | unika bidrag | nya kandidater |", "|---|---|---|---|"]
    rader += [f"| {n} | {v['hamtade']} | {v['unika']} | {v['kandidater']} |" for n, v in sorted(stat["kallor"].items())]
    rader += ["", "Bortfiltrerade (efter ihopslagning): " + "; ".join(
        f"{o} {sum(d.values())}" for o, d in sorted(bort_per.items(), key=lambda x: -sum(x[1].values()))), ""]
    sh = las(KALLHALSA, [])
    if sh:  # statistiken sparas på den senaste hämtningen i kallhalsa.json
        sh[-1]["statistik"] = stat
        skriv(KALLHALSA, sh)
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
    """Lägger in kandidaterna. Ger id för dem som visade sig redan finnas: biljettlänken från spelning.se läses först
    här, och samma biljett kan ligga i kalendern med en annan stavning av lokalen."""
    kal, kand, db = las(KAL), {c["id"]: c for c in las(KAND, [])}, band_db()
    lagda, saknas, redan = [], [], []
    for kid in args:
        c = kand.get(kid)
        if not c:
            print(f"Okänt id: {kid}", file=sys.stderr)
            continue
        hb = kanon(kal, c["band"][0])
        if not c.get("biljett") and c["kalla"] == "spelning.se":
            c["biljett"] = spelning_biljett(c["lank"])
        if any(x["i"] == c["datum"] and samma_event(x.get("u"), c.get("biljett")) and samma_band(x["a"], hb)
               for x in kal["C"]):
            redan.append(kid)
            continue
        post = {"ad": IDAG.isoformat(), "a": hb, "co": c["land"], "c": c["stad"], "v": c["arena"],
                "d": svdatum(c["datum"]), "i": c["datum"], "u": c.get("biljett") or c["lank"]}
        if len(c["band"]) > 1:
            post["s"] = ", ".join(kanon(kal, b) for b in c["band"][1:])
        kal["C"].append(post)
        info = slå_upp(db, hb) or {}
        kallsid = slå_upp(c["spotify"], hb) or slå_upp(kal["SID"], hb)
        if spotify_id_konflikt(db, hb, kallsid):
            info = {}
        sid = kallsid or info.get("spotify")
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
    if redan:
        print("Fanns redan med samma biljettlänk: " + ", ".join(f"{kand[k]['band'][0]} {kand[k]['datum']}" for k in redan))
    if saknas:
        print("Topplåtar (TT) eller bild (IB) saknas för: " + ", ".join(sorted(set(saknas))))
    return redan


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
