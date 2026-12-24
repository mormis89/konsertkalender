#!/usr/bin/env python3
"""Hämtar Spotify-data via SpotAPI (inofficiellt, anonym webbspelartoken, ingen inloggning) och
skriver spotapi.json. Körs i ett EGET jobb utan hemligheter och utan skrivrättigheter, eftersom
SpotAPI är tredjepartskod. Uppdateringen (konsert.py) läser filen och faller tillbaka på Deezer,
streamclout och Music Metrics Vault för det som saknas, så sajten går aldrig sönder om detta fallerar.

Hämtar bara det som behövs: full artistinfo för NYA band (och kandidatband som inte är med än) samt för band
vars siffror är äldre än UPPDATERA_EFTER dagar (högst MAX_UPPDATERA per körning, äldst först). Resten sparas
redan i band.json/kalender.json och behöver inte hämtas om varje gång.

Användning: python3 verktyg/spotapi_hamta.py [utfil]
Innehåll: band (per Spotify-ID: lyssnare, följare, topplåtar, liknande, bild), sok (bandnamn -> ID för
band utan ID) och spellistor (festival -> kandidater)."""
import asyncio, datetime as dt, hashlib, json, os, re, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import konsert as K  # bara hjälpfunktioner (norm, huvudband); gör inga anrop vid import
from festivalband import spotapi_ko

UT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(K.DATA, "spotapi.json")
MAX_MIN = float(os.environ.get("SPOTAPI_MAX_MIN", "25"))
MAX_I_RAD_FEL = 8
UPPDATERA_EFTER = int(os.environ.get("SPOTAPI_UPPDATERA_EFTER", "25"))  # dagar; månadsgränsen i konsert.py är 30
MAX_UPPDATERA = int(os.environ.get("SPOTAPI_MAX_UPPDATERA", "60"))  # per körning, så att en månads band sprids ut
# Delning mellan parallella jobb (matris i workflowen): SPOTAPI_DEL="i/N" gör att det här jobbet bara tar
# varje N:te post (position i de redan sorterade listorna, som är lika i alla jobb) och skriver sin del.
# Ingen del-variabel betyder 0/1, alltså allt, precis som förut. Delarna slås ihop av spotapi_ihop.py.
_del = os.environ.get("SPOTAPI_DEL") or "0/1"
DEL_NR, DEL_ANTAL = (int(x) for x in _del.split("/"))
if not (DEL_ANTAL >= 1 and 0 <= DEL_NR < DEL_ANTAL):
    sys.exit(f"Ogiltig SPOTAPI_DEL: {_del}")


def min_del(lista):
    """Den del av listan som tillhör det här jobbet (varannan, var tredje ... efter position)."""
    return [x for i, x in enumerate(lista) if i % DEL_ANTAL == DEL_NR]


MAX_KANDIDATER = 250  # första körningen tar flest; funna band sparas i band.json och är sedan klara
KANDIDATFIL = os.path.join(K.DATA, "spotapi-kandidater.json")
START = time.time()
sys.stdout.reconfigure(line_buffering=True)  # loggen visar tid per steg medan jobbet går, inte först i slutet


def fas(namn, t0):
    """Tidslogg: hur länge ett steg tog (för att se var tiden går)."""
    print(f"[tid] {namn}: {time.time() - t0:.0f} s (totalt {time.time() - START:.0f} s)")


def bestaende_fel(e):
    """Fel som inte beror på nätet eller en utgången nyckel: Spotify skickade en artist som SpotAPI inte kan
    tolka (till exempel ovanlig biografi). Att vänta och öppna ny session hjälper inte; bandet hoppas över."""
    return "invalid artist" in str(e)


def ogiltiga_nyligen():
    """Normaliserade namn på band som SpotAPI inte kunde tolka för mindre än OMFORSOK dagar sedan
    (spotapi_ogiltiga.json, sparas av konsert.py). De hoppas över så att de inte försöks om varje körning."""
    d = K.las(K.SPOTAPI_OGILTIGA, {}) or {}
    gräns = (K.IDAG - dt.timedelta(days=K.OGILTIG_OMFORSOK_DAGAR)).isoformat()
    return {k for k, v in d.items() if v > gräns}


OGILTIGA = ogiltiga_nyligen()


def tid_kvar():
    return time.time() - START < MAX_MIN * 60


def rensa_lat(namn):
    """Spotify ger remasters och dubbletter ("Song - Remastered 2012"); samma låt räknas en gång."""
    return re.sub(r"\s+-\s+(remaster\w*|\d{4}\s+(re)?master\w*|\d{4}\s+remix|live\b.*|radio edit|single version|"
                  r"album version|12\"? version).*$", "", namn, flags=re.I).strip()


def toppar(lista, n=3):
    sett, ut = set(), []
    for namn in lista:
        r = rensa_lat(namn)
        if r and K.norm(r) not in sett:
            sett.add(K.norm(r))
            ut.append(r)
    return ut[:n]


class Klient:
    """En webbspelarsession som återanvänds (en anonym nyckel i stället för en per anrop). Öppnas på nytt
    efter ett fel eller var 150:e anrop, så att en utgången nyckel inte stoppar resten."""

    def __init__(self, Catalogue):
        self.Catalogue, self.cat, self.n = Catalogue, None, 0

    async def __call__(self):
        if self.cat is None or self.n >= 150:
            await self.stang()
            self.cat = self.Catalogue()
            await self.cat.__aenter__()
            self.n = 0
        self.n += 1
        return self.cat

    async def stang(self):
        if self.cat is not None:
            try:
                await self.cat.__aexit__(None, None, None)
            except Exception:  # noqa: BLE001
                pass
        self.cat = None


async def band_data(kl, sid):
    a = await (await kl()).get_artist(sid)
    ut = {"namn": a.profile.name}
    if a.stats:
        ut["lyssnare"], ut["foljare"] = a.stats.monthly_listeners, a.stats.followers
    tt = a.discography.top_tracks.items if a.discography and a.discography.top_tracks else []
    ut["top"] = toppar([i.track.name for i in tt], 5)
    rel = a.related_content.related_artists.items if a.related_content and a.related_content.related_artists else []
    ut["lika"] = [r.name for r in rel if r.name and K.norm(r.name) != K.norm(a.profile.name)][:10]
    kall = a.visuals.avatar_image.sources if a.visuals and a.visuals.avatar_image else []
    if kall:
        ut["bild"] = max(kall, key=lambda s: s.width or 0).url
    return ut


def att_hamta(kommande, kal, db):
    """Band som behöver full hämtning: nya (inga SpotAPI-data sparade) först, sedan de som är äldre än
    UPPDATERA_EFTER dagar, äldst först och högst MAX_UPPDATERA. Ger (band->ID, antal nya, antal uppdateringar)."""
    gräns = (K.IDAG - dt.timedelta(days=UPPDATERA_EFTER)).isoformat()
    nya, gamla, bildlosa = [], [], []
    for b in kommande:
        sid = kal["SID"].get(b) or db.get(b, {}).get("spotify")
        if not sid:
            continue
        post = db.get(b, {})
        senast = post.get("hamtad") if post.get("kalla") == "spotapi" and post.get("lyssnare") else None
        if not senast:
            nya.append((b, sid))
        elif str(kal["IB"].get(b) or "").startswith("bilder/") and not kal["IMG"].get(b):
            bildlosa.append((b, sid))  # bilden ligger som fil i repot: hämta Spotifys bildadress i stället
        elif senast < gräns:
            gamla.append((senast, b, sid))
    gamla = sorted(gamla)[:MAX_UPPDATERA]
    return dict(nya + bildlosa + [(b, sid) for _, b, sid in gamla]), len(nya) + len(bildlosa), len(gamla)


async def sok_artist(kl, namn):
    """Spotify-ID för exakt namnträff i sökningen (första träffen), annars None."""
    res = await (await kl()).search(namn, types="artist", limit=10)
    for h in res.artists:
        if K.norm(h.name) == K.norm(namn):
            return h.uri.rsplit(":", 1)[-1]
    return None


async def hamta_band(kl, kal, db, ut):
    kommande = sorted({K.akt(c["a"], kal["SID"]) for c in kal["C"] if c["i"] >= K.IDAG.isoformat()})
    t0 = time.time()
    alla, n_nya, n_gamla = att_hamta(kommande, kal, db)
    fest = {b: sid for b, sid in spotapi_ko(kal, db).items() if b not in alla}
    print(f"Festivalband: {len(fest)} lyssnarsiffror förnyas (alla delar tillsammans).")
    sidar = dict(min_del(list(alla.items()) + list(fest.items())))  # konsertbanden först
    ut["band"], fel_i_rad, fel, klara = {}, 0, 0, 0
    for b, sid in sidar.items():
        if K.norm(b) in OGILTIGA:
            continue  # SpotAPI kunde inte läsa bandet nyligen; försöks igen först efter omförsöksperioden
        if not tid_kvar() or fel_i_rad >= MAX_I_RAD_FEL:
            print(f"Avbryter bandhämtning efter {klara} band (tid eller för många fel i rad).")
            break
        try:
            ut["band"][sid] = await band_data(kl, sid)
            fel_i_rad, klara = 0, klara + 1
        except Exception as e:  # noqa: BLE001
            fel += 1
            print(f"  {b}: {type(e).__name__}: {str(e)[:120]}")
            if bestaende_fel(e):
                ut.setdefault("ogiltiga", []).append(b)
                continue  # inget som en ny session eller en paus fixar, och det räknas inte som serie av fel
            fel_i_rad += 1
            await kl.stang()
            await asyncio.sleep(3)
        await asyncio.sleep(0.4)
    ut["statistik"] = {"band_efterfragade": len(sidar), "band_klara": klara, "fel": fel,
                       "nya": n_nya, "uppdateringar": n_gamla,
                       "hoppade_over": len(kommande) - len(alla)}
    print(f"Band: {klara} av {len(sidar)} hämtade ({n_nya} nya, {n_gamla} månadsuppdateringar), "
          f"{fel} fel. {len(kommande) - len(alla)} band hoppades över, de är redan sparade.")
    fas(f"bandhämtning ({klara} band)", t0)
    t0 = time.time()
    # band utan Spotify-ID: exakt namnträff i sökningen (samma regel som förut)
    ut["sok"] = {}
    saknas = [b for b in kommande if not kal["SID"].get(b) and not db.get(b, {}).get("spotify")
              and not db.get(b, {}).get("spotify_fel")]
    for b in min_del(saknas[:60]):
        if not tid_kvar() or fel_i_rad >= MAX_I_RAD_FEL:
            break
        try:
            sid = await sok_artist(kl, b)
            if sid:
                ut["sok"][b] = sid
            fel_i_rad = 0
        except Exception as e:  # noqa: BLE001
            fel_i_rad += 1
            print(f"  sökning {b}: {type(e).__name__}")
            await kl.stang()
        await asyncio.sleep(0.4)
    fas("sökning av band utan ID", t0)


def kandidat_underlag():
    """Kontrollera att kandidaterna beräknats från samma data som det här jobbet använder."""
    filer = (K.KAL, K.BAND, K.KALLOR, K.REGLER, K.HOPPADE, K.FAVORITER)
    underlag = {"datum": K.IDAG.isoformat(), "commit": os.environ.get("GITHUB_SHA")}
    for fil in filer:
        try:
            with open(fil, "rb") as f:
                underlag[os.path.basename(fil)] = hashlib.sha256(f.read()).hexdigest()
        except FileNotFoundError:
            underlag[os.path.basename(fil)] = None
    return underlag


def forbered_kandidater():
    """Beräkna hela listan en gång i källjobbet, utan SpotAPI eller nätanrop."""
    t0 = time.time()
    band = sorted(K.cmd_rapport(["--samla"]) or [])
    K.skriv(KANDIDATFIL, {"version": 1, "underlag": kandidat_underlag(), "band": band})
    print(f"Gemensam kandidatlista: {len(band)} band på {time.time() - t0:.2f} s.")


def kandidatlista():
    """Använd den delade listan bara om den är giltig; annars beräkna lokalt som tidigare."""
    try:
        sparad = K.las(KANDIDATFIL)
        if sparad is not None:
            band = sparad.get("band")
            if (sparad.get("version") == 1 and sparad.get("underlag") == kandidat_underlag()
                    and isinstance(band, list) and all(isinstance(b, str) and b for b in band)
                    and band == sorted(set(band))):
                print(f"Återanvänder gemensam kandidatlista ({len(band)} band).")
                return band
            print("Gemensam kandidatlista har fel format eller ändrat underlag; beräknar lokalt.")
    except (OSError, ValueError, AttributeError) as e:
        print(f"Gemensam kandidatlista kunde inte läsas; beräknar lokalt ({type(e).__name__}).")
    return sorted(K.cmd_rapport(["--samla"]) or [])


async def hamta_kandidater(kl, kal, db, ut):
    """Nya band från konsertkällorna (inte med i kalendern än): lyssnare från Spotify i stället för Deezer.
    Bandlistan kommer från konsert.py rapport --samla. Resultat: sok (namn -> ID) och band (ID -> data)."""
    try:
        bandlista = kandidatlista()
    except (Exception, SystemExit) as e:  # noqa: BLE001  (inga kandidater betyder bara att Deezer används som förut)
        print(f"Kandidatlistan kunde inte tas fram ({type(e).__name__}: {e}); Deezer används för nya band.")
        return
    bandlista = [b for b in bandlista if not db.get(b, {}).get("spotify_fel") and K.norm(b) not in OGILTIGA][:MAX_KANDIDATER]
    bandlista = min_del(bandlista)
    t0 = time.time()
    fel_i_rad, klara, hittade = 0, 0, 0
    for b in bandlista:
        if not tid_kvar() or fel_i_rad >= MAX_I_RAD_FEL:
            print("Avbryter kandidatkontrollen (tid eller för många fel i rad).")
            break
        sid = ut["sok"].get(b) or db.get(b, {}).get("spotify")
        try:
            if not sid:
                sid = await sok_artist(kl, b)
                await asyncio.sleep(0.4)
            if sid:
                if sid not in ut["band"]:
                    ut["band"][sid] = await band_data(kl, sid)
                    await asyncio.sleep(0.4)
                ut["sok"][b] = sid
                hittade += 1
            fel_i_rad, klara = 0, klara + 1
        except Exception as e:  # noqa: BLE001
            print(f"  kandidat {b}: {type(e).__name__}: {str(e)[:100]}")
            if bestaende_fel(e):
                ut.setdefault("ogiltiga", []).append(b)
                continue
            fel_i_rad += 1
            await kl.stang()
            await asyncio.sleep(3)
    print(f"Kandidatband: {klara} av {len(bandlista)} kontrollerade mot Spotify, {hittade} hittades.")
    fas("kandidatband", t0)


MAX_SPELLISTOR = int(os.environ.get("SPOTAPI_MAX_SPELLISTOR", "16"))  # festivaler per körning (alla jobb tillsammans)


def att_soka_spellistor(kal):
    """Festivaler vars spellista behöver sökas om. konsert.py använder ändå inte ett resultat för en festival
    vars lista kollades för färre än SPELLISTA_MAX_ALDER dagar sedan, så de hoppas över här (sökningen är den
    långsammaste delen av jobbet). Högst MAX_SPELLISTOR per körning. Är de fler turas de om dag för dag: en sökning
    utan träff sparas inte, så annars skulle samma festivaler ta platserna varje dag. Samma lista i alla jobb."""
    grans = (K.IDAG - dt.timedelta(days=K.SPELLISTA_MAX_ALDER)).isoformat()
    sp = kal.get("SP") or {}
    stale = [f for f in kal["F"] if (sp.get(f["n"]) or {}).get("kollad", "") <= grans]
    stale.sort(key=lambda f: ((sp.get(f["n"]) or {}).get("kollad", ""), f["n"]))
    if len(stale) > MAX_SPELLISTOR:
        start = K.IDAG.toordinal() * MAX_SPELLISTOR % len(stale)
        stale = stale[start:] + stale[:start]
    print(f"Spellistor: {len(stale)} av {len(kal['F'])} festivaler behöver sökas, högst {MAX_SPELLISTOR} tas nu.")
    return stale[:MAX_SPELLISTOR]


async def hamta_spellistor(kl, kal, ut):
    ut["spellistor"] = {}
    fel_i_rad, t0 = 0, time.time()
    for f in min_del(att_soka_spellistor(kal)):
        if not tid_kvar() or fel_i_rad >= MAX_I_RAD_FEL:
            break
        ar = f["i"][:4]
        karn = K.festival_karnord(f["n"])
        kort = re.sub(r"\s+(festivalen|festival|open air|metal festival)$", "", karn, flags=re.I)
        fragor = [f"{karn} {ar}"] + ([f"{kort} {ar}"] if kort != karn and len(K.norm(kort)) >= 6 else [])
        traffar = {}
        try:
            for q in fragor:
                res = await (await kl()).search(q, types="playlist", limit=10)
                for p in res.playlists:
                    d = p.owner_v2.data if p.owner_v2 and p.owner_v2.data else None
                    traffar[p.uri.rsplit(":", 1)[-1]] = {
                        "id": p.uri.rsplit(":", 1)[-1], "name": p.name,
                        "owner": {"display_name": d.name if d else "", "id": d.username if d else ""}}
                await asyncio.sleep(0.4)
            fel_i_rad = 0
        except Exception as e:  # noqa: BLE001
            fel_i_rad += 1
            print(f"  spellistesökning {f['n']}: {type(e).__name__}: {str(e)[:100]}")
            continue
        # antal låtar och senast tillagd bara för kandidater som klarar namn- och årskraven
        kand = []
        for p in traffar.values():
            if K.spellista_poang(f, p, ar):
                try:
                    det = await (await kl()).get_playlist(p["id"])
                    p["items"] = {"total": det.total_count}
                    tot = det.total_count or 0
                    senast = ""
                    if tot:
                        async for sida in (await kl()).get_playlist_items(p["id"], limit=100):
                            senast = max([(e.added_at or "")[:10] for e in sida] or [""])  # sista sidan gäller
                    p["senast"] = senast
                except Exception as e:  # noqa: BLE001
                    p["items"], p["senast"] = {}, ""
                    print(f"  spellista {p['id']}: {type(e).__name__}")
                kand.append(p)
                await asyncio.sleep(0.4)
        ut["spellistor"][f["n"]] = kand[:8]
    print(f"Spellistor: kandidater för {sum(1 for v in ut['spellistor'].values() if v)} av {len(ut['spellistor'])} festivaler.")
    fas("spellistor", t0)


async def main():
    kal, db = K.las(K.KAL), K.band_db()
    ut = {"datum": K.IDAG.isoformat(), "kalla": "spotapi"}
    try:
        from spotapi import Catalogue
    except Exception as e:  # noqa: BLE001
        print(f"SpotAPI kunde inte läsas in ({e}); inga data hämtas, reservkällorna används.")
        ut["fel"] = str(e)
        json.dump(ut, open(UT, "w", encoding="utf-8"), ensure_ascii=False)
        return
    if DEL_ANTAL > 1:
        print(f"Del {DEL_NR + 1} av {DEL_ANTAL}.")
    kl = Klient(Catalogue)
    try:
        await hamta_band(kl, kal, db, ut)
        await hamta_kandidater(kl, kal, db, ut)
        await hamta_spellistor(kl, kal, ut)
    finally:
        await kl.stang()
    json.dump(ut, open(UT, "w", encoding="utf-8"), ensure_ascii=False)
    print(f"Skrev {UT} ({os.path.getsize(UT) // 1024} kB, {time.time() - START:.0f} s).")


if __name__ == "__main__":
    if sys.argv[1:] == ["--forbered-kandidater"]:
        forbered_kandidater()
        sys.exit(0)
    try:
        asyncio.run(main())
    except Exception as e:  # noqa: BLE001  (aldrig fälla jobbet: reservkällorna tar över)
        print(f"SpotAPI-hämtningen föll: {type(e).__name__}: {e}")
        if not os.path.exists(UT):
            json.dump({"fel": str(e)}, open(UT, "w", encoding="utf-8"))
