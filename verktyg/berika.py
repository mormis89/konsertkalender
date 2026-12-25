"""Berika nya band, spellistor, festivaler, biljettstatus."""
import datetime as dt
import os
import re
import sys
import unicodedata
from kvalitet import event_id
from grund import mat_steg, BAND, DATA, IDAG, KAL, KALLOR, MAN, MAPP, REGLER, hamta_json, akt, huvudband, las, lyssnare_tal, norm, skriv, svdatum, unika
from kallor import festival_match, liknar, spelning_biljett, tickster_kod, tickster_status
from rapport import KALLRANG, ar_sammanstallning, kanon, nyckel, sla_ihop
from bandinfo import band_db, deezer_fans, deezer_via_musicbrainz, land_och_lyssnare, liknande_artister, spotapi, spotapi_band, spotify_artist, uppgradera_bilder
from genre import genre_och_reserv, wikipedia_fakta
from festivalband import daglig as daglig_festivalband


IDOVERRIDES = os.path.join(MAPP, "id_overrides.json")
BILJETTLANKAR = os.path.join(MAPP, "biljettlankar.json")  # festival -> länk till biljettköp, handskriven och bevaras


def tillampa_overrides(kal, db):
    """Handskrivna rättelser av fel träffar: verktyg/id_overrides.json, t.ex.
    {"Chelsea": {"spotify": "22 tecken", "mbid": "uuid", "deezer": 12345, "land": "England"}}.
    Gäller före allt annat och skrivs över på det sparade värdet varje körning. "deezer": null betyder
    'bandet finns inte på Deezer'."""
    for band, o in (las(IDOVERRIDES, {}) or {}).items():
        if band.startswith("_"):
            continue
        post = db.setdefault(band, {})
        if o.get("spotify"):
            kal["SID"][band] = o["spotify"]
            post["spotify"] = o["spotify"]
        if o.get("mbid"):
            if post.get("mbid") != o["mbid"]:  # ny MusicBrainz-träff: gamla härledda värden är fel
                for k in ("mb_land_kod", "mb_omrade", "mb_deezer"):
                    post.pop(k, None)
            post["mbid"] = o["mbid"]
        if "deezer" in o:
            post["mb_deezer"] = o["deezer"]
            post["deezer_id"] = o["deezer"]
        if o.get("land"):
            post["land"] = o["land"]
            post["land_datum"] = IDAG.isoformat()
            post["land_kalla"] = "manuell"


def parallellt(jobb, trådar=None):
    """Kör funktionerna samtidigt. Första felet kastas om när alla är klara."""
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=trådar or len(jobb)) as ex:
        framtider = [ex.submit(j) for j in jobb]
        for f in framtider:
            f.result()


def topplatar_fran_spotapi(kal):
    """Byter topplåtar (TT) mot Spotifys egna för alla band som SpotAPI gav data för (annars stannar Deezers)."""
    nya = 0
    for hb, sid in kal["SID"].items():
        spd = spotapi_band(sid)
        if spd and len(spd.get("top") or []) >= 1 and hb in kal["TT"] and kal["TT"][hb] != spd["top"][:3]:
            kal["TT"][hb] = spd["top"][:3]
            nya += 1
    if nya:
        print(f"Topplåtar från SpotAPI: {nya} band uppdaterade")


def spotify_miniatyr(sid):
    """Bild för ett Spotify-ID via Spotifys öppna oEmbed (ingen nyckel): artistbilden, eller senaste omslaget
    när bandet inte har någon artistbild. Ger 640 px-adressen, annars None."""
    try:
        url = hamta_json(f"https://open.spotify.com/oembed?url=https://open.spotify.com/artist/{sid}").get("thumbnail_url") or ""
    except Exception:  # noqa: BLE001
        return None
    m = re.search(r"/image/(ab676161|ab67616d)\w{8}(\w{24})$", url)
    return m and f"https://i.scdn.co/image/{m[1]}{'0000e5eb' if m[1] == 'ab676161' else '0000b273'}{m[2]}"


def festivalbilder(kal, db, max_band=8):
    """Bild på varje festivals största band. Berika hämtar annars bara bilder för konsertband, så ett festivalband
    utan egen konsert fick aldrig bild. Går från bandet med flest lyssnare och nedåt tills ett har bild:
    Spotifys (SpotAPI, annars oEmbed) om Spotify-ID finns, sist Deezer med exakt namnträff och minst 500 fans.
    Sajten visar bandet med flest lyssnare som har bild (K.topBand), så bilden följer med när line-upen ändras."""
    def har_bild(b):
        return kal["IB"].get(b) or kal["IB"].get(huvudband(b))

    def lyssnare(b):
        return db.get(b, {}).get("lyssnare") or lyssnare_tal(kal.get("LS", {}).get(b) or "") or 0
    nya = 0
    for f in kal["F"]:
        for b in sorted(f.get("b") or [], key=lyssnare, reverse=True)[:max_band]:
            if har_bild(b):
                break
            hb = huvudband(b)
            sid = kal["SID"].get(b) or kal["SID"].get(hb)
            sp = spotapi_band(sid)
            url = (sp and sp.get("bild")) or (sid and spotify_miniatyr(sid))
            if not url:
                fans = deezer_fans(db, hb)
                did = db.get(hb, {}).get("deezer_id")
                if did and (fans or 0) >= 500:
                    try:
                        url = hamta_json(f"https://api.deezer.com/artist/{did}")["picture_big"]
                    except Exception:  # noqa: BLE001
                        url = None
            if url and url.startswith("https://") and "/artist//" not in url:
                kal["IB"][b] = url
                nya += 1
                break
    if nya:
        print(f"Festivalbilder: {nya} festivaler fick bild på sitt största band")
    return nya


def cmd_festivalbilder(_args):
    """Bild till varje festivals största band (Spotify, annars Deezer)."""
    kal, db = las(KAL), band_db()
    festivalbilder(kal, db)
    skriv(KAL, kal)
    skriv(BAND, db)


def komplettera_band(kal, db, band):
    klara = []
    for b in band:
        hb = huvudband(b)
        behov_tt, behov_ib = hb not in kal["TT"] and b not in kal["TT"], not (kal["IB"].get(b) or kal["IB"].get(hb))
        behov_sid = hb not in kal["SID"]
        if not (behov_tt or behov_ib or behov_sid):
            continue
        info = db.setdefault(hb, {})
        sid = kal["SID"].get(hb)
        did_cache = []

        def deezer_id():
            """Deezer är reserv: slås bara upp när Spotify (SpotAPI) saknar låtar eller bild.
            Via MusicBrainz när Spotify-ID finns, så att namnkrockar (som "Chelsea") inte ger fel band."""
            if not did_cache:
                if sid:
                    did_cache.append(deezer_via_musicbrainz(db, hb, sid))
                else:
                    if info.get("deezer_id") is None:
                        deezer_fans(db, hb)
                    did_cache.append(info.get("deezer_id"))
            return did_cache[0]
        sp = spotify_artist(hb, sid)
        if sp and sp["id"] == info.get("spotify_fel"):
            sp = None  # känt fel band med samma namn (se "spotify_fel" i band.json)
        if sp:
            kal["SID"].setdefault(hb, sp["id"])
            if sp["genrer"] and hb not in kal["GN"]:
                kal["GN"][hb] = sp["genrer"][0].capitalize()
        spd = spotapi_band(kal["SID"].get(hb))
        if behov_tt and spd and spd.get("top"):
            kal["TT"][hb] = spd["top"][:3]
            behov_tt = False
        if behov_tt and deezer_id():
            try:
                top = hamta_json(f"https://api.deezer.com/artist/{deezer_id()}/top?limit=3")["data"]
                if top:
                    kal["TT"][hb] = [t["title"] for t in top]
            except Exception:  # noqa: BLE001
                pass
        if behov_ib:
            url = sp and sp["bild"]
            if not url and deezer_id():
                try:
                    url = hamta_json(f"https://api.deezer.com/artist/{deezer_id()}")["picture_big"]
                except Exception:  # noqa: BLE001
                    url = None
            if url and url.startswith("https://") and "/artist//" not in url:
                kal["IB"][hb] = url
        klara.append(hb)
    return klara


def cmd_berika(_args):
    """Topplåtar (TT), bild (IB) och Spotify-ID (SID) för konsertband som saknar dem."""
    kal, db = las(KAL), band_db()
    tillampa_overrides(kal, db)
    band = sorted({c["a"] for c in kal["C"] if c["i"] >= IDAG.isoformat()})
    klara = mat_steg("Topplåtar, bilder och artist-ID", komplettera_band, kal, db, band)
    mat_steg("Festivalbilder", festivalbilder, kal, db)
    mat_steg("Bandbilder", uppgradera_bilder, kal, db)
    topplatar_fran_spotapi(kal)
    hb_lista = sorted({akt(b, kal["SID"]) for b in band})
    for hb in hb_lista:
        db.setdefault(hb, {})  # alla poster finns innan trådarna startar
    mat_steg("Land och lyssnare", land_och_lyssnare, kal, db, hb_lista)  # fyller i Spotify-ID som de andra stegen använder

    def fakta():
        mat_steg("Wikipedia", wikipedia_fakta, kal, db, hb_lista)
        mat_steg("Genrer", genre_och_reserv, kal, db, hb_lista)
    # Stegen använder olika tjänster (MusicBrainz/Deezer, Spotify, Wikidata) och kan gå samtidigt.
    parallellt([
        lambda: mat_steg("Liknande artister", liknande_artister, kal, db, hb_lista),
        lambda: mat_steg("Festivalspellistor", festival_spellistor, kal),
        fakta,
    ])
    mat_steg("Festivalband", daglig_festivalband, kal, db)  # sist: konsertbanden går före i MusicBrainz och Wikidata
    skriv(KAL, kal)
    skriv(BAND, db)
    print(f"Berikade {len(klara)} band" + (" (SpotAPI)" if not spotapi().get("tom") else " (SpotAPI saknades, reservkällor)")
          + ".")


SPELLISTA_FYLL = {"festival", "festivalen", "festivals", "official", "officiell", "unofficial", "inofficiell",
                  "playlist", "spellista", "lineup", "line", "up", "the", "edition", "of", "open", "air", "metal",
                  "fest", "rock", "music", "musik", "bands", "band", "confirmed", "artists", "and", "x"}
SPELLISTA_MIN_LATAR = 20
SPELLISTA_MAX_ALDER = 7  # dagar innan sökningen görs om för en festival som redan har en lista


def festival_karnord(namn):
    """Festivalens kärnnamn, t.ex. "Rock am Ring / Rock im Park" -> "Rock am Ring",
    "JÄRFÄLLA MANGELFEST @Klubb Fredagsmangel" -> "JÄRFÄLLA MANGELFEST", "Wacken Open Air" -> "Wacken Open Air"."""
    namn = re.split(r"\s*[/@(]\s*", namn)[0]
    return re.sub(r"\s+(19|20)\d\d$", "", namn).strip()


def ord_lista(s):
    s = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().lower()
    return re.findall(r"[a-z0-9]+", s)


def spellista_varianter(namn):
    """Namnformer som räknas som festivalen: hela namnet, och utan "Festival"/"Open Air" om resten är tydligt."""
    k = norm(festival_karnord(namn))
    v = {k}
    for svans in ("festivalen", "festival", "openair", "metalfestival", "fest"):
        if k.endswith(svans) and len(k) - len(svans) >= 6:
            v.add(k[:-len(svans)])
    return v


def spellista_poang(f, p, ar):
    """None om listan inte gäller festivalen och året, annars en rangordningsnyckel (högre är bättre)."""
    namn = p.get("name") or ""
    ar_i_namn = set(re.findall(r"(?<!\d)(?:19|20)\d\d(?!\d)", namn))
    ar_i_namn |= {"20" + x for x in re.findall(r"(?<![\d'])'(\d\d)(?!\d)", namn)}
    if ar_i_namn != {ar}:
        return None  # inget år, fel år eller flera år
    platt = norm(re.sub(r"(?<!\d)(?:19|20)\d\d(?!\d)|'\d\d", " ", namn))
    var = spellista_varianter(f["n"])
    traff = max((v for v in var if v in platt), key=len, default=None)
    if not traff:
        return None
    latar = (p.get("items") or p.get("tracks") or {}).get("total")
    if latar is not None and latar < SPELLISTA_MIN_LATAR:
        return None  # (saknas antalet helt, vilket Spotify aviserat för andras listor, godtas listan ändå)
    latar = latar or 0
    # ord som blir över när festivalnamn, år och fyllnadsord tagits bort ("Hellfest West 2027" ger "west")
    karn = set(ord_lista(festival_karnord(f["n"])))
    over = [w for w in ord_lista(namn) if w not in karn and w not in SPELLISTA_FYLL and not w.isdigit()
            and norm(w) not in traff]
    agare = p.get("owner") or {}
    officiell = any(v in norm(agare.get("display_name")) or v in norm(agare.get("id")) for v in var)
    hel = traff == norm(festival_karnord(f["n"]))  # hela namnet, inte bara "Inferno" för "Inferno Metal Festival"
    return {"officiell": officiell, "hel": hel, "ren": not over, "latar": latar}


def sok_spellista(f):
    """Bästa färdiga Spotify-spellista för festivalen: festivalens eget konto först, sedan listor med hela
    festivalnamnet, sedan listor där namnet bara är festival + år, sedan aktuella listor (låt tillagd senaste 60 dagarna), sist flest låtar.
    Kandidaterna kommer från SpotAPI-jobbet (spotapi.json)."""
    ar = f["i"][:4]
    kand = []
    for p in (spotapi().get("spellistor") or {}).get(f["n"], []):
        po = spellista_poang(f, p, ar)
        if po:
            po["senast"] = p.get("senast") or ""
            kand.append((p, po))
    if not kand:
        return None
    grans = (IDAG - dt.timedelta(days=60)).isoformat()
    bast = None
    for p, po in kand:
        nyckel_ = (po["officiell"], po["hel"], po["ren"], po["senast"] >= grans, po["latar"])
        if not bast or nyckel_ > bast[0]:
            bast = (nyckel_, p, po)
    _, p, po = bast
    return {"id": p["id"], "namn": p["name"], "av": (p.get("owner") or {}).get("display_name") or "",
            "latar": po["latar"], "officiell": po["officiell"], "senast": po["senast"], "kollad": IDAG.isoformat()}


def festival_spellistor(kal):
    """Letar färdiga Spotify-spellistor för festivalerna och sparar dem i kal["SP"] (festivalnamn -> lista)."""
    sp = kal.setdefault("SP", {})
    namn = {f["n"] for f in kal["F"]}
    for n in [n for n in sp if n not in namn]:
        del sp[n]  # festivalen är borta eller arkiverad
    if not (spotapi().get("spellistor")):
        return  # ingen SpotAPI-data den här körningen: behåll de gamla listorna
    hittade = 0
    for f in kal["F"]:
        gammal_ = sp.get(f["n"])
        if gammal_ and gammal_.get("kollad", "") > (IDAG - dt.timedelta(days=SPELLISTA_MAX_ALDER)).isoformat():
            continue
        if f["n"] not in spotapi()["spellistor"]:
            continue  # inte sökt den här körningen: behåll den gamla listan
        ny = sok_spellista(f)
        if ny:
            sp[f["n"]] = ny
            hittade += 1
        elif gammal_ and gammal_.get("kollad", "") < (IDAG - dt.timedelta(days=30)).isoformat():
            del sp[f["n"]]  # inte hittad på en månad: listan finns inte längre eller matchar inte
    print(f"Spellistor: {len(sp)} av {len(kal['F'])} festivaler har en färdig lista ({hittade} sökta nu).")


def cmd_spellistor(_args):
    """Bara festivalernas spellistor (kräver spotapi.json från spotapi_hamta.py)."""
    kal = las(KAL)
    festival_spellistor(kal)
    skriv(KAL, kal)
    for f in kal["F"]:
        s = kal["SP"].get(f["n"])
        print(f"  {f['n']}: " + (f"{s['namn']} av {s['av']} ({s['latar']} låtar, senast {s['senast'] or '?'})"
                                  + (" OFFICIELL" if s["officiell"] else "") if s else "–"))


def svdatum_spann(fran, till):
    a, b = dt.date.fromisoformat(fran), dt.date.fromisoformat(till)
    if a == b:
        return svdatum(fran)
    if a.month == b.month:
        return f"{a.day}–{b.day} {MAN[a.month - 1]} {a.year}"
    return f"{a.day} {MAN[a.month - 1]}–{b.day} {MAN[b.month - 1]} {b.year}"




def markera_nya_band(f, tillagda):
    """Sparar datum för band som kommit till en festivals line-up (f['bad']), så sajten kan visa en röd plupp en vecka.
    Festivaler som skapades i samma körning hoppas över: där är hela festivalen redan markerad som ny."""
    if not tillagda or f.get("ad") == IDAG.isoformat():
        return
    bad = f.setdefault("bad", {})
    for b in tillagda:
        bad.setdefault(b, IDAG.isoformat())


def fyll_festivalsidor(kal, regler):
    """Festivalsida (kal['W']) för festivaler som saknar en: startsidan för den line-up-sida som regler.json har.
    Redan ifyllda festivalsidor ändras inte."""
    from urllib.parse import urlsplit
    webb = kal.setdefault("W", {})
    for s in regler.get("festivalsajter", []):
        f = next((x for x in kal["F"] if norm(x["n"]) == norm(s["festival"])), None) or festival_match(kal, s["festival"])
        if not f or f["n"] in webb:
            continue
        p = urlsplit(s["url"])
        if p.scheme == "https" and p.netloc:
            webb[f["n"]] = f"{p.scheme}://{p.netloc}/"
    return webb


def cmd_festivaler(_args):
    """Uppdaterar line-up för svenska festivaler från spelning.se och lägger till nya rock-/metalfestivaler."""
    kal, k, regler = las(KAL), las(KALLOR), las(REGLER)
    bort = [norm(x) for x in regler.get("uteslut_festivaler", [])]
    min_band = regler.get("festival_min_band", 5)
    nya, uppd = [], []
    for e in k.get("festivaler", []):
        if not (regler["fran"] <= e["datum"] <= regler["till"]) or any(b in norm(e["namn"]) for b in bort):
            continue
        genrer = " ".join(e["genrer"]).lower()
        f = festival_match(kal, e["namn"])
        if f:
            fore = len(f["b"])
            tillagda = [b for b in e["band"] if norm(b) not in {norm(x) for x in f["b"] + [f["n"]]}]
            f["b"] = unika(f["b"] + tillagda)
            markera_nya_band(f, unika(tillagda))
            if len(f["b"]) > fore:
                uppd.append(f"{f['n']} (+{len(f['b']) - fore} band)")
            continue
        hard = any(g in genrer for g in regler["hard_genre_ord"])
        popfest = re.search(r"\bpop\b", genrer) and "metal" not in genrer
        if not hard or popfest or len(e["band"]) < min_band:
            continue
        namn = re.sub(r"\s+(19|20)\d\d$", "", e["namn"]).strip()
        # Fanns festivalen redan som en konsertpost, t.ex. "Judas Priest & In Flames (Göteborg Brinner)"?
        # Då var det en halv bild av festivalen: konsertposten tas bort och festivalen läggs in med hela line-upen.
        stubbar = [c for c in kal["C"] if len(norm(namn)) > 5 and norm(namn) in norm(c["a"]) and c["i"] == e["datum"]]
        for c in stubbar:
            kal["C"].remove(c)
            nya.append(f"(konsertposten '{c['a']}' ersätts av festivalen)")
        if any(len(norm(namn)) > 5 and norm(namn) in norm(c["a"]) for c in kal["C"]):
            continue  # liknande namn men annan dag: lämna, undvik dubbletter
        kal["F"].append({"n": namn, "co": e["land"], "pl": ", ".join(x for x in (e["arena"], e["stad"]) if x),
                         "d": svdatum_spann(e["datum"], e["slut"]), "i": e["datum"],
                         "p": e["pris"] or "Se festivalens sida.", "u": e["lank"], "b": e["band"],
                         "nt": "Hämtad automatiskt från " + ("Live Nation." if e["kalla"].startswith("livenation") else "spelning.se."), "ad": IDAG.isoformat()})
        if e.get("lat"):
            kal["FC"][namn] = [[round(e["lat"], 2), round(e["lon"], 2)]]
        for b, sid in e["spotify"].items():
            kal["SID"].setdefault(kanon(kal, b), sid)
        nya.append(f"{namn} {e['datum']} ({len(e['band'])} band)")
    for e in k.get("festivalsajter", []):  # line-up direkt från festivalernas egna sajter, bara tillägg
        f = next((x for x in kal["F"] if norm(x["n"]) == norm(e["festival"])), None) or festival_match(kal, e["festival"])
        if not f:
            continue
        fore = len(f["b"])
        har = [norm(x) for x in f["b"] + [f["n"]]]  # festivalens eget namn är inget band
        # stavfel i källan ("Kanonefieber") ska inte bli en dubblett av "Kanonenfieber"
        tillagda = [b for b in e["band"] if not liknar(norm(b), har)]
        f["b"] = unika(f["b"] + tillagda)
        markera_nya_band(f, unika(tillagda))
        if len(f["b"]) > fore:
            uppd.append(f"{f['n']} (+{len(f['b']) - fore} band)")
    fyll_festivalsidor(kal, regler)
    kal["F"].sort(key=lambda x: x["i"])
    skriv(KAL, kal)
    print(f"Nya festivaler: {len(nya)}" + ("\n  " + "\n  ".join(nya) if nya else ""))
    print(f"Utökad line-up: {len(uppd)}" + ("\n  " + "\n  ".join(uppd) if uppd else ""))
    return nya, uppd


def cmd_status(_args):
    """Uppdaterar TS (biljettstatus) för konserter som redan finns i kalendern."""
    kal, k = las(KAL), las(KALLOR)
    per = {}
    for e in sorted(sla_ihop(k["evenemang"]), key=lambda e: -KALLRANG.get(e["kalla"], 9)):
        per[nyckel(e["band"][0], e["datum"])] = e  # bästa källan skrivs sist och vinner
    andrat = []
    for c in kal["C"]:
        e = per.get(nyckel(c["a"], c["i"]))
        if not e:
            continue
        nyck = f"{c['a']}|{c['i']}"
        if e["status"] in ("Slutsålt", "Få biljetter kvar") and kal["TS"].get(nyck) != e["status"]:
            kal["TS"][nyck] = e["status"]
            andrat.append(f"{c['a']} {c['i']}: {e['status']}")
        bilj = e.get("biljett") or (spelning_biljett(e["lank"]) if e["kalla"] == "spelning.se"
                                     and ar_sammanstallning(c["u"]) else None)
        if bilj and ar_sammanstallning(c["u"]) and not ar_sammanstallning(bilj):
            c["u"] = bilj
            c.pop("l", None) if "sammanställning" in c.get("l", "") else None
            andrat.append(f"{c['a']} {c['i']}: direktlänk")
        if e.get("pris") and not kal["CP"].get(nyck):
            kal["CP"][nyck] = e["pris"]
    # Ticksters dump har lagerstatus för alla koder: den gäller i båda riktningarna, så att en konsert som får
    # nya biljetter inte står kvar som slutsåld. Bara koder som saknas i dumpen kontrolleras på webben.
    dumpstatus = k.get("tickster_status") or {}
    for c in kal["C"]:
        eid = event_id(c.get("u"))
        st = dumpstatus.get(eid[1]) if eid and eid[0] == "tickster" else None
        nyck = f"{c['a']}|{c['i']}"
        fore = kal["TS"].get(nyck)
        if st in ("Slutsålt", "Få biljetter kvar") and fore != st:
            kal["TS"][nyck] = st
            andrat.append(f"{c['a']} {c['i']}: {st} (Tickster)")
        elif st == "Till salu" and fore in ("Slutsålt", "Få biljetter kvar"):
            del kal["TS"][nyck]
            andrat.append(f"{c['a']} {c['i']}: biljetter finns igen (Tickster)")
    # Kontrollera varje unik Tickster-kod högst dagligen nära konsertdagen,
    # var tredje dag inom 90 dagar och varje vecka längre fram.
    cachefil = os.path.join(DATA, "tickster_cache.json")
    try:
        cache = las(cachefil, {}) or {}
    except (OSError, ValueError):
        cache = {}
    if not isinstance(cache, dict):
        cache = {}
    per_kod = {}
    for c in kal["C"]:
        kod = tickster_kod(c.get("u"))
        if kod and kod not in dumpstatus and kal["TS"].get(f"{c['a']}|{c['i']}") != "Slutsålt":
            per_kod.setdefault(kod, []).append(c)
    def aktuell(kod, konserter):
        post = cache.get(kod)
        if not isinstance(post, dict) or post.get("status") not in ("Kontrollerad", "Få biljetter kvar", "Slutsålt"):
            return False
        try:
            dagar = min((dt.date.fromisoformat(c["i"]) - IDAG).days for c in konserter)
            alder = (IDAG - dt.date.fromisoformat(post["datum"])).days
        except (ValueError, KeyError, TypeError):
            return False
        intervall = 1 if dagar <= 30 or post["status"] != "Kontrollerad" else 3 if dagar <= 90 else 7
        return 0 <= alder < intervall

    from concurrent.futures import ThreadPoolExecutor
    nya = [kod for kod, konserter in per_kod.items() if not aktuell(kod, konserter)]
    with ThreadPoolExecutor(max_workers=3) as ex:
        svar = dict(zip(nya, ex.map(tickster_status, (per_kod[k][0]["u"] for k in nya))))
    for kod, st in svar.items():
        if st in ("Kontrollerad", "Få biljetter kvar", "Slutsålt"):
            cache[kod] = {"datum": IDAG.isoformat(), "status": st}
    for kod, konserter in per_kod.items():
        st = svar.get(kod) if kod in svar else cache[kod]["status"]
        for c in konserter:
            nyck = f"{c['a']}|{c['i']}"
            if st in ("Slutsålt", "Få biljetter kvar") and kal["TS"].get(nyck) != st:
                kal["TS"][nyck] = st
                andrat.append(f"{c['a']} {c['i']}: {st} (Tickster)")
    skriv(cachefil, {k: v for k, v in cache.items() if k in per_kod})
    print(f"Tickster: {len(nya)} kontroller, {len(per_kod)-len(nya)} cacheträffar, "
          f"{sum(st is None for st in svar.values())} utan verifierat svar")
    skriv(KAL, kal)
    print(f"Ändrad status eller länk: {len(andrat)}" + ("\n  " + "\n  ".join(andrat) if andrat else ""))
