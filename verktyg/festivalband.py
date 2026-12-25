"""Genre och Spotify-lyssnare för festivalbanden (band som bara finns i en festivals line-up).

Line-uperna ger bara ett namn, och många mindre band delar namn. Därför identifieras bandet först i MusicBrainz
(`valj_artist`, vid behov med Metal Archives som vittne) och sedan följs artistens egna länkar till Spotify.
Ingen namnsökning på Spotify: hellre okänt än fel band.

Resultatet sparas i samma fält som för konsertbanden (GN, LS, SID). Läget per band ligger i band.json som "fest":
{"ts": datum, "status": "ok" | "tvetydig" | "ingen"}. Allt sparas i omgångar och kan avbrytas och återupptas.
Liknande artister, bilder och topplåtar hämtas inte här.

    python3 verktyg/konsert.py festivalband           hela kön, sparar var 25:e band
    python3 verktyg/konsert.py festivalband 100       högst 100 band
"""
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
from artistmetadata import WD_ANROP, WD_AV, artistnycklar, wd_artister
from bandinfo import band_db, gammal, musicbrainz, mb_artist_url, rockig, spotapi_band, spotify_sida
from genre import MA_LAND, genre_behov, genre_och_reserv, ma_rader
from genretax import genre_text, ma_taggar
from grund import BAND, IDAG, ISOLAND, KAL, akt, las, lyssnare_text, norm, skriv

PROVA_IGEN = {"ok": 180, "tvetydig": 60, "ingen": 60}  # dagar
SPOTAPI_ALDER = 25  # dagar innan siffran förnyas av de parallella SpotAPI-jobben
LYSSNARE_ALDER = 30  # dagar innan den i stället läses från bandets Spotify-sida
OMGANG = 25
DAG_SEKUNDER = 75  # tidsgräns i den dagliga körningen, så att den inte blir märkbart längre
DAG_BAND = 15  # nya band per dag (line-up-släpp); resten tas nästa dag
DAG_SIFFROR = 45  # siffror som förnyas per dag: alla hinner förnyas ungefär en gång i månaden


def soknamn(band):
    """Namnet att söka på: utan parentes och utan gäster ("Slash ft. Myles Kennedy" -> "Slash")."""
    s = re.sub(r"\s+\([^)]*\)\s*$", "", band)
    return re.split(r"\s+(?:ft\.?|feat\.?|featuring)\s+", s, flags=re.I)[0].strip() or band


def taggsumma(a):
    return sum(max(0, t.get("count") or 0) for t in a.get("tags") or [])


def skrivsatt(namn):
    """Namnet så som det skrivs, med "The" och punkter kvar: "The Bones" är inte "Bones" och "H.E.A.T" inte "Heat"."""
    t = unicodedata.normalize("NFKC", str(namn or "")).casefold()
    return " ".join(re.sub("[\u2010-\u2015]", "-", re.sub("[\u2018\u2019\u00b4`]", "'", t)).split())


def bokstaver(namn):
    """Skrivsättet utan "The" och punkter, men med accenter och mellanslag kvar."""
    return re.sub(r"[.'!?]", "", re.sub(r"^the ", "", skrivsatt(namn)))


def namnar(namn, artister):
    """(artisterna som heter så här, största taggsumman bland dem som bara nästan heter så). Exakt samma skrivsätt går
    före samma namn utan accenter, "The" och skiljetecken. Line-upens accenter måste finnas hos artisten ("Tröjan" är
    inte "Trojan"), men line-upen får sakna dem."""
    lika = [a for a in artister if norm(a.get("name")) == norm(namn)]
    exakt = [a for a in lika if skrivsatt(a.get("name")) == skrivsatt(namn)]
    if exakt:
        return exakt, max([taggsumma(a) for a in lika if bokstaver(a.get("name")) != bokstaver(namn)] or [0])
    if not skrivsatt(namn).isascii():
        lika = [a for a in lika if not skrivsatt(a.get("name")).isascii()]
    return lika, 0


def valj_artist(namn, artister, festivallander, metal_archives):
    """(artist, status) ur en MusicBrainz-sökning. artist är None när det är osäkert.

    festivallander: landkoder för festivalerna där bandet spelar. metal_archives: funktion som ger
    [(namn, genre, land)] med samma namn i Metal Archives, eller None vid nätfel; anropas bara när den behövs."""
    lika, nastan = namnar(namn, artister)
    if not lika:
        alias = [a for a in artister if any(norm(x.get("name")) == norm(namn) for x in a.get("aliases") or [])]
        if len(alias) == 1 and rockig(alias[0]) and taggsumma(alias[0]) >= 3:
            return alias[0], "ok"
        return None, "tvetydig" if alias else "ingen"
    if nastan >= 3 and nastan > max(map(taggsumma, lika)):
        return None, "tvetydig"  # mer känt band med nästan samma skrivsätt ("Bæst" och "Baest")
    rock = sorted((a for a in lika if rockig(a)), key=lambda a: -taggsumma(a))
    andra = max([taggsumma(a) for a in lika if not rockig(a)] or [0])
    if rock:
        bast, p = rock[0], taggsumma(rock[0])
        tvaan = taggsumma(rock[1]) if len(rock) > 1 else 0
        if andra >= 3 * max(p, 1):
            return None, "tvetydig"  # en betydligt mer känd artist utanför rocken har samma namn
        if (p >= 2 and p > max(tvaan, andra) and bast.get("country") in festivallander
                and sum(a.get("country") == bast["country"] for a in lika) == 1):
            return bast, "ok"  # mest känd och den enda från festivalens land
        if len(rock) == 1 and p >= 3 or p >= 20 and p >= 4 * tvaan:
            return bast, "ok"
        if len(rock) > 1 and not (p >= 5 and p >= 3 * tvaan):
            return None, "tvetydig"
    elif len(lika) == 1:
        bast, p = lika[0], 0
    else:
        return None, "tvetydig"
    # Ett särpräglat namn som bara en artist i hela MusicBrainz har
    ensam = len(lika) == 1 and not nastan and len(norm(namn)) >= 8
    # Tunt underlag eller flera rockband med samma namn: fråga Metal Archives.
    ma = metal_archives()
    if ma is None:
        return None, "natfel"
    land = (MA_LAND.get(ISOLAND.get(bast.get("country"))) or "").lower()
    if ma:
        fran_landet = [r for r in ma if land and r[2].lower() == land]
        if len(fran_landet) == 1 and (len(ma) == 1 or p >= 5) or (rock or ensam) and not land and len(ma) == 1:
            return bast, "ok"
        return None, "tvetydig"
    if rock and (len(lika) == 1 or len(rock) == 1 and p >= 2 or p >= 8):
        return bast, "ok"
    if ensam or len(lika) == 1 and (andra >= 5 or not andra and bast.get("country") in festivallander):
        return bast, "ok"  # unikt namn, välkänd artist utanför rocken eller lokalt band från festivalens land
    return None, "tvetydig"


def spotify_lankar(artist):
    return list(dict.fromkeys(
        m.group(1) for r in artist.get("relations") or []
        for m in [re.search(r"open\.spotify\.com/artist/([0-9A-Za-z]{22})", (r.get("url") or {}).get("resource", ""))]
        if m and not r.get("ended")))


def namn_stammer(sidnamn, namn, artist):
    godkanda = {norm(namn), norm((artist or {}).get("name"))} | {
        norm(x.get("name")) for x in (artist or {}).get("aliases") or []}
    return norm(sidnamn) in godkanda - {""}


def valj_spotify(lankar, namn, artist):
    """(id, lyssnare) för länken vars Spotify-sida har bandets namn; vid flera den med flest lyssnare.
    Kastar OSError vid nätfel, så att inget felaktigt "saknas" sparas."""
    traffar = []
    for sid in lankar:
        sida = spotify_sida(sid)
        if sida and namn_stammer(sida[0], namn, artist):
            traffar.append((sida[1] or 0, sid))
    if not traffar:
        return None, None
    n, sid = max(traffar)
    return sid, n or None


def spara_lyssnare(kal, post, band, n, kalla="spotify"):
    if n:
        post.update({"lyssnare": n, "datum": IDAG.isoformat(), "kalla": kalla, "hamtad": IDAG.isoformat()})
        kal["LS"][band] = lyssnare_text(n)


def festivalband(kal):
    """{band: landkoder för dess festivaler} i line-up-ordning, utan band som har egna konserter
    (de sköts av den vanliga berikningen)."""
    konsert = {norm(x) for c in kal["C"] for x in (c["a"], akt(c["a"], kal["SID"]))}
    kod = {v: k for k, v in ISOLAND.items()}
    kod["England"] = "GB"
    ut = {}
    for f in kal["F"]:
        for b in f.get("b") or []:
            if norm(b) and norm(b) not in konsert:
                ut.setdefault(b, set()).add(kod.get(f.get("co")))
    return ut


def behover_identitet(post):
    d = post.get("fest") or {}
    if post.get("mbid") and d.get("status") in ("tvetydig", "ingen"):
        return True  # rättat för hand i id_overrides.json
    return gammal(d.get("ts"), PROVA_IGEN.get(d.get("status"), 60))


def identifiera(kal, db, band, lander):
    """MusicBrainz-ID för ett band. Ger (artist, status, rader i Metal Archives eller None om de inte lästes)."""
    post, namn = db.setdefault(band, {}), soknamn(band)
    if post.get("mbid"):
        return musicbrainz(mb_artist_url(post["mbid"])), "ok", None
    ma = []

    def metal_archives():
        rader = ma_rader(namn)
        ma.append(None if rader is None else [r for r in rader if norm(r[0]) == norm(namn)])
        return ma[0]
    sid = kal["SID"].get(band) or post.get("spotify")
    if sid:  # källans egen Spotify-länk är säkrare än namnet
        q = urllib.parse.quote(f"https://open.spotify.com/artist/{sid}", safe="")
        svar = musicbrainz_lank(q)
        lika = [a for a in svar if norm(a.get("name")) == norm(namn)] or svar
        if len(lika) == 1:
            return musicbrainz(mb_artist_url(lika[0]["id"])), "ok", None
        return None, "ok", None  # Spotify-ID räcker för lyssnare
    fraga = urllib.parse.quote('artist:"' + namn.replace("\\", "").replace('"', "") + '"')
    r = musicbrainz(f"https://musicbrainz.org/ws/2/artist/?query={fraga}&limit=25&fmt=json")
    traff, status = valj_artist(namn, r.get("artists") or [], lander, metal_archives)
    if traff:
        full = musicbrainz(mb_artist_url(traff["id"]))
        return dict(full, aliases=traff.get("aliases") or []), "ok", ma[0] if ma else None
    if status == "ingen":
        if metal_archives() is None:
            return None, "natfel", None
    return None, status, ma[0] if ma else None


def musicbrainz_lank(q):
    """Artisterna som MusicBrainz kopplar till en webbadress (tom lista om adressen är okänd)."""
    try:
        u = musicbrainz(f"https://musicbrainz.org/ws/2/url?resource={q}&inc=artist-rels&fmt=json")
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return []
        raise
    return list({r["artist"]["id"]: r["artist"] for r in u.get("relations", []) if r.get("artist")}.values())


def omgang(kal, db, band, lander, statistik, klart_till=float("inf")):
    """Identitet, Spotify-ID, lyssnare och genre för en omgång band. Inga nya band påbörjas efter klart_till."""
    klara, wd_kvar = [], {}
    for b in band:
        if time.monotonic() > klart_till:
            break
        post = db.setdefault(b, {})
        try:
            artist, status, ma = identifiera(kal, db, b, lander[b])
            if status == "natfel":
                raise OSError("Metal Archives svarar inte")
            sid, n = kal["SID"].get(b) or post.get("spotify"), None
            if sid:
                sida = spotify_sida(sid)
                n = sida and sida[1]
            elif artist:
                sid, n = valj_spotify(spotify_lankar(artist), soknamn(b), artist)
        except Exception as e:  # noqa: BLE001  nätfel: inget sparas, bandet står kvar i kön
            print(f"  {b}: {type(e).__name__}: {str(e)[:100]}", file=sys.stderr)
            statistik["natfel"] += 1
            if statistik["natfel_i_rad"] >= 8:
                raise RuntimeError("för många nätfel i rad") from e
            statistik["natfel_i_rad"] += 1
            continue
        statistik["natfel_i_rad"] = 0
        statistik[status] += 1
        post["fest"] = {"ts": IDAG.isoformat(), "status": status}
        if artist:
            post["mbid"] = artist["id"]
            if artist.get("country"):
                post["mb_land_kod"] = artist["country"]
                if not post.get("land"):
                    post.update({"land": ISOLAND.get(artist["country"], artist["country"]),
                                 "land_datum": IDAG.isoformat(), "land_kalla": "musicbrainz"})
        if sid:
            kal["SID"][b] = post["spotify"] = sid
            spara_lyssnare(kal, post, b, n)
        elif artist:
            wd_kvar[b] = artist
        if artist or sid:
            klara.append(b)
        elif status == "ingen" and ma and len(ma) == 1 and not kal["GN"].get(b):
            # Okänt i MusicBrainz men ensamt om namnet i Metal Archives: genren räcker, ingen siffra.
            taggar = ma_taggar(ma[0][1])
            text = genre_text({"metalarchives": [(t, 0) for t in taggar]})
            if text:
                kal["GN"][b] = post["genre"] = text
                post["genre_kalla"] = "metalarchives"
                post["genre_data"] = {"mb": [], "wd": [], "ma": taggar[:6], "status": "osaker", "ts": IDAG.isoformat()}
    if wd_kvar:  # MusicBrainz saknar Spotify-länk: Wikidata via MusicBrainz-ID, ett samlat anrop
        try:
            wd = wd_artister([n for b in wd_kvar for n in artistnycklar(kal, db, b)], delresultat=True)
            for b, artist in wd_kvar.items():
                if (wd.get(b) or {}).get("spotify"):
                    sid, n = valj_spotify([wd[b]["spotify"]], soknamn(b), artist)
                    if sid:
                        kal["SID"][b] = db[b]["spotify"] = sid
                        spara_lyssnare(kal, db[b], b, n)
        except Exception as e:  # noqa: BLE001
            print(f"  Wikidata: {e}", file=sys.stderr)
    genre_band = [b for b in klara if genre_behov(db, b, bool(kal["GN"].get(b)), IDAG.isoformat())]
    if genre_band:
        genre_och_reserv(kal, db, genre_band)


def gamla_siffror(kal, db, band, dagar):
    """Band med Spotify-ID vars siffra saknas eller är äldre än dagar, äldst först."""
    ut = []
    for b in band:
        p = db.get(b) or {}
        senast = max(p.get("hamtad") or "", p.get("lyssnare_provad") or "")
        if (kal["SID"].get(b) or p.get("spotify")) and gammal(senast, dagar):
            ut.append((senast, b))
    return [b for _, b in sorted(ut)]


def spotapi_ko(kal, db):
    """{band: Spotify-ID} vars siffror de parallella SpotAPI-jobben ska förnya i dag."""
    return {b: kal["SID"].get(b) or db[b]["spotify"]
            for b in gamla_siffror(kal, db, festivalband(kal), SPOTAPI_ALDER)[:DAG_SIFFROR]}


def fornya_lyssnare(kal, db, band, max_antal, klart_till):
    """Siffror från SpotAPI-jobben först (inga anrop här). Det de inte klarat på LYSSNARE_ALDER dagar läses från
    bandets Spotify-sida, inom tidsgränsen."""
    antal = 0
    for b in band:
        sp = spotapi_band(kal["SID"].get(b) or (db.get(b) or {}).get("spotify"))
        if sp and sp.get("lyssnare"):
            spara_lyssnare(kal, db.setdefault(b, {}), b, sp["lyssnare"], "spotapi")
            antal += 1
    for b in gamla_siffror(kal, db, band, LYSSNARE_ALDER)[:max_antal]:
        if time.monotonic() > klart_till:
            break
        try:
            sida = spotify_sida(kal["SID"].get(b) or db[b]["spotify"])
        except OSError:
            break  # Spotify svarar inte: gamla siffror behålls, försök nästa dag
        post = db.setdefault(b, {})
        if sida and sida[1]:
            spara_lyssnare(kal, post, b, sida[1])
            antal += 1
        else:
            post["lyssnare_provad"] = IDAG.isoformat()
    return antal


def ny_statistik():
    return {"ok": 0, "tvetydig": 0, "ingen": 0, "natfel": 0, "natfel_i_rad": 0}


def daglig(kal, db):
    """Steget i den dagliga körningen: nya festivalband och en trettiondel av siffrorna, med tidsgräns."""
    slut, statistik = time.monotonic() + DAG_SEKUNDER, ny_statistik()
    try:
        lander = festivalband(kal)
        ko = [b for b in lander if behover_identitet(db.get(b, {}))][:DAG_BAND]
        for a in range(0, len(ko), 5):
            if time.monotonic() > slut:
                break
            omgang(kal, db, ko[a:a + 5], lander, statistik, slut)
        n = fornya_lyssnare(kal, db, lander, DAG_SIFFROR, slut)
        print(f"Festivalband: {statistik['ok']} av {len(ko)} nya identifierade, {n} lyssnarsiffror förnyade.")
    except Exception as e:  # noqa: BLE001  får aldrig stoppa uppdateringen
        print(f"Festivalband hoppades över: {e}", file=sys.stderr)


def cmd_festivalband(args):
    """Hela kön i omgångar. Kan avbrytas när som helst: det som är sparat hämtas inte igen."""
    from berika import tillampa_overrides  # berika använder den här modulen
    kal, db = las(KAL), band_db()
    tillampa_overrides(kal, db)
    lander = festivalband(kal)
    ko = [b for b in lander if behover_identitet(db.get(b, {}))]
    if args:
        ko = ko[:int(args[0])]
    statistik, t0 = ny_statistik(), time.monotonic()
    print(f"Festivalband: {len(ko)} av {len(lander)} i kö.", flush=True)
    try:
        for a in range(0, len(ko), OMGANG):
            WD_ANROP[0], WD_AV[0] = 0, False  # budgeten gäller per omgång här
            omgang(kal, db, ko[a:a + OMGANG], lander, statistik)
            skriv(BAND, db)
            skriv(KAL, kal)
            print(f"== {min(a + OMGANG, len(ko))}/{len(ko)} {statistik} {time.monotonic() - t0:.0f} s", flush=True)
    finally:
        skriv(BAND, db)
        skriv(KAL, kal)
    print(f"Klart. Genre: {sum(b in kal['GN'] for b in lander)}, lyssnare: {sum(b in kal['LS'] for b in lander)} "
          f"av {len(lander)} festivalband.")
