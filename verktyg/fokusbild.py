"""Högupplösta bilder (Deezer, 1000 px) bara för kandidaterna till fokusbilden på startsidan.

Spotify ger som mest 640 px för artistbilder. Fokusbilden visas stor, så för de få band som kan
hamna där (toppbanden bland konserterna och festivalernas huvudband) hämtas Deezers 1000 px-bild.
Rätt artist kontrolleras: i första hand via MusicBrainz (Spotify-ID -> Deezer-ID, samma länk som
övrig berikning använder), annars exakt namnträff med tydligt flest fans. Allt annat ger ingen bild
och sidan använder då Spotify-bilden som förut. Resultatet sparas i fokusbild_cache.json och
skrivs som HI i data.js (bygg läser bara cachen och gör inga nätanrop).
"""
import datetime as dt
import os
import re
import sys
from grund import DATA, IDAG, hamta_json, las, norm, skriv, KAL
from bandinfo import band_db, deezer_via_musicbrainz

CACHE = os.path.join(DATA, "fokusbild_cache.json")
ANTAL_KONSERTBAND = 12
ANTAL_FESTIVALER = 6
TTL_DAGAR = 90  # lyckad bild
TTL_MISSLYCKAD = 7  # inget fynd/fel: prova igen snart
MIN_FANS_NAMN = 50000  # vid ren namnträff
TOM_BILD = "d41d8cd98f00b204e9800998ecf8427e"  # Deezers tomma standardbild
ARTIST_URL = "https://api.deezer.com/artist/{}"
SOK_URL = "https://api.deezer.com/search/artist?limit=5&q="


def lyssnare(kal, db, band):
    """Månadslyssnare som tal: band.json först, annars texten i LS ("cirka 6,4 miljoner")."""
    n = db.get(band, {}).get("lyssnare")
    if n:
        return n
    t = str(kal["LS"].get(band) or "").lower()
    m = re.search(r"([\d,.]+)\s*miljon", t)
    if m:
        try:
            return float(m.group(1).replace(",", ".")) * 1e6
        except ValueError:
            return 0
    m = re.search(r"\d[\d\s\u00a0]*", t)
    return int(re.sub(r"\D", "", m.group(0)) or 0) if m else 0


def kandidater(kal, db):
    """Banden som kan visas i fokusbilden: toppband (konserter) och huvudband för stora festivaler."""
    idag = IDAG.isoformat()
    bandvis = {}
    for c in kal["C"]:
        if c["i"] >= idag and kal["IB"].get(c["a"]):
            bandvis[c["a"]] = lyssnare(kal, db, c["a"])
    topp = sorted(bandvis, key=lambda b: -bandvis[b])[:ANTAL_KONSERTBAND]
    fest = sorted((f for f in kal["F"] if f.get("b")), key=lambda f: -len(f["b"]))
    sv = next((f for f in fest if f["co"] == "Sverige"), None)  # sidan väljer störst svensk först
    for f in ([sv] if sv else []) + fest[:ANTAL_FESTIVALER]:
        huvud = max((b for b in f["b"] if kal["IB"].get(b)), key=lambda b: lyssnare(kal, db, b), default=None)
        if huvud and huvud not in topp:
            topp.append(huvud)
    return topp


def bild_fran_deezer(did):
    """picture_xl för ett Deezer-ID, eller None om bilden saknas eller är standardbilden."""
    d = hamta_json(ARTIST_URL.format(did))
    url = d.get("picture_xl") or ""
    if not re.search(r"/images/artist/[0-9a-f]{32}/", url) or TOM_BILD in url:
        return None  # tom bild (utan hash) eller Deezers standardbild
    return url


def hitta(band, sid, db):
    """(url, kalla) eller (None, orsak). MusicBrainz-länken går före namnträff."""
    if sid:
        did = deezer_via_musicbrainz(db, band, sid)
        if did:
            url = bild_fran_deezer(did)
            if url:
                return url, "musicbrainz"
    from urllib.parse import quote
    traffar = [x for x in hamta_json(SOK_URL + quote(band)).get("data", []) if norm(x.get("name", "")) == norm(band)]
    if not traffar:
        return None, "ingen träff"
    bast = max(traffar, key=lambda x: x.get("nb_fan") or 0)
    andra = sorted((x.get("nb_fan") or 0 for x in traffar), reverse=True)[1:2]
    if (bast.get("nb_fan") or 0) < MIN_FANS_NAMN or (andra and andra[0] * 5 > bast["nb_fan"]):
        return None, "osäker träff"
    url = bild_fran_deezer(bast["id"])
    return (url, "namn") if url else (None, "ingen bild")


def foralder(post):
    ttl = TTL_DAGAR if post.get("url") else TTL_MISSLYCKAD
    return post.get("datum", "") < (IDAG - dt.timedelta(days=ttl)).isoformat()


def uppdatera(kal, db, cache):
    """Fyller cachen för kandidaterna. Returnerar antalet nya sökningar."""
    gjort = 0
    for band in kandidater(kal, db):
        post = cache.get(band)
        if post and not foralder(post):
            continue
        try:
            url, kalla = hitta(band, kal["SID"].get(band), db)
        except Exception as e:  # noqa: BLE001  fel ska inte stoppa uppdateringen
            print(f"Fokusbild {band}: {e}", file=sys.stderr)
            continue
        cache[band] = {"url": url, "kalla": kalla, "datum": IDAG.isoformat()}
        gjort += 1
    return gjort


def hi_karta(kal, cache=None):
    """Band -> bild-URL för data.js (HI). Bara aktuella kandidater, bara riktiga https-bilder."""
    cache = las(CACHE, {}) if cache is None else cache
    ok = {}
    for band, post in sorted(cache.items()):
        url = post.get("url") if isinstance(post, dict) else None
        if band in kal["IB"] and isinstance(url, str) and url.startswith("https://cdn-images.dzcdn.net/"):
            ok[band] = url
    return ok


def cmd_fokusbild(_args):
    kal, db = las(KAL), band_db()
    cache = las(CACHE, {}) or {}
    n = uppdatera(kal, db, cache)
    skriv(CACHE, cache)
    skriv(os.path.join(DATA, "band.json"), db)
    print(f"Fokusbilder: {n} nya uppslag, {len(hi_karta(kal, cache))} högupplösta bilder i cachen")
