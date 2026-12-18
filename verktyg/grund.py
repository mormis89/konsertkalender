"""Gemensamt: sökvägar, läs/skriv, nätanrop, namnhjälpare."""
import datetime as dt
import json
import os
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

MAPP = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.dirname(MAPP)  # repots rotmapp
KAL = os.path.join(DATA, "kalender.json")
BAND = os.path.join(DATA, "band.json")
KALLOR = os.path.join(DATA, "kallor.json")
KAND = os.path.join(DATA, "kandidater.json")
RAPPORT = os.path.join(DATA, "rapport.md")
DATAJS = os.path.join(DATA, "data.js")
REGLER = os.path.join(MAPP, "regler.json")
HOPPADE = os.path.join(DATA, "hoppade.json")
SPOTAPI_OGILTIGA = os.path.join(DATA, "spotapi_ogiltiga.json")  # band som SpotAPI inte kan läsa: namn -> datum
OGILTIG_OMFORSOK_DAGAR = 60  # så länge väntar vi innan ett sådant band försöks igen
BILDER = os.path.join(DATA, "bilder")

IDAG = dt.date.today()
MAN = ["jan", "feb", "mars", "apr", "maj", "juni", "juli", "aug", "sep", "okt", "nov", "dec"]
LANDNAMN = {"SE": "Sverige", "DK": "Danmark", "Sweden": "Sverige", "Denmark": "Danmark",
            "NO": "Norge", "Norway": "Norge", "FI": "Finland", "Germany": "Tyskland", "Switzerland": "Schweiz",
            "Netherlands": "Nederländerna", "Belgium": "Belgien", "Poland": "Polen", "United Kingdom": "England",
            "Ireland": "Irland", "France": "Frankrike", "Spain": "Spanien", "Italy": "Italien",
            "Austria": "Österrike", "Czech Republic": "Tjeckien",
            "Estonia": "Estland", "Latvia": "Lettland", "Lithuania": "Litauen"}
STADNAMN = {"København": "Köpenhamn", "Copenhagen": "Köpenhamn", "København K": "Köpenhamn",
            "København V": "Köpenhamn", "København N": "Köpenhamn", "København S": "Köpenhamn",
            "Gothenburg": "Göteborg", "Århus": "Aarhus", "Aarhus C": "Aarhus"}


# ---------- hjälpfunktioner ----------

def mat_steg(namn, funktion, *args):
    """Logga väggtid inklusive nätverksväntan. Parallella steg överlappar."""
    start = time.perf_counter()
    try:
        return funktion(*args)
    finally:
        sekunder = time.perf_counter() - start
        prefix = "::notice::" if os.environ.get("GITHUB_ACTIONS") == "true" else ""
        print(f"{prefix}[tid] {namn} {sekunder:.2f} s", file=sys.stderr, flush=True)


def las(p, standard=None):
    if not os.path.exists(p):
        return standard
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def skriv(p, d):
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(tmp, p)


UA_BOT = "konsertkalender/1.0 (+https://github.com/mormis89/konsertkalender; privat, ickekommersiell)"
UA_HTML = "Mozilla/5.0 (compatible; konsertkalender/1.0; +https://github.com/mormis89/konsertkalender)"
VANTA = (3, 10, 30, 60)  # sekunder mellan försöken: tillfälliga fel brukar gå över inom en minut


def tillfalligt(e):
    """Sant för fel som brukar gå över av sig själva: nätverk, tidsgräns, 5xx och 'för många anrop'."""
    if isinstance(e, urllib.error.HTTPError):
        return e.code >= 500 or e.code in (403, 408, 425, 429)
    return True


DEEZER_FEL = [0]  # fel i rad från Deezer; efter några hoppar vi över Deezer resten av körningen
DEEZER_MAX_FEL = 5


SPELNING_PAUS = 1.5  # sekunder mellan anrop till spelning.se, så att vi inte får 429 (för många anrop)
SPELNING_SENAST = [0.0]


def spelning_vanta():
    """Väntar så att det blir minst SPELNING_PAUS sekunder mellan två anrop till spelning.se."""
    kvar = SPELNING_PAUS - (time.time() - SPELNING_SENAST[0])
    if kvar > 0:
        time.sleep(kvar)
    SPELNING_SENAST[0] = time.time()


def retry_after(e):
    """Sekunder enligt Retry-After-huvudet i ett 429/503-svar (högst 120 s), annars None."""
    try:
        v = e.headers.get("Retry-After") if isinstance(e, urllib.error.HTTPError) else None
        return min(120, max(0, int(v))) if v and v.strip().isdigit() else None
    except Exception:  # noqa: BLE001
        return None


def hamta_json(url, forsok=4):
    """JSON från en adress. Tillfälliga fel provas igen med allt längre väntan (3, 10, 30 s).
    Vid 429 (för många anrop) väntar vi Retry-After om sajten anger det. spelning.se får en paus mellan anropen.
    Deezer: 403 (blockerad/för många anrop) provas inte om, och efter flera fel i rad pausas Deezer."""
    deezer = "api.deezer.com" in url
    if deezer and DEEZER_FEL[0] >= DEEZER_MAX_FEL:
        raise RuntimeError(f"{url}: Deezer hoppas över (för många fel i rad)")
    req = urllib.request.Request(url, headers={"User-Agent": UA_HTML,
                                               "Accept": "application/json"})
    for n in range(forsok):
        if "spelning.se" in url:
            spelning_vanta()
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                d = json.load(r)
            if deezer:
                DEEZER_FEL[0] = 0
            return d
        except Exception as e:  # noqa: BLE001
            if deezer and isinstance(e, urllib.error.HTTPError) and e.code in (403, 429):
                DEEZER_FEL[0] += 1
                raise RuntimeError(f"{url}: {e}") from e
            if deezer and n == forsok - 1:
                DEEZER_FEL[0] += 1
            if n == forsok - 1 or not tillfalligt(e):
                raise RuntimeError(f"{url}: {e}") from e
            vanta = VANTA[n]
            if isinstance(e, urllib.error.HTTPError) and e.code == 429:
                vanta = max(vanta, retry_after(e) or 0, 20 * (n + 1))
            print(f"  nytt försök om {vanta} s ({e})", file=sys.stderr)
            time.sleep(vanta)


_TECKEN = str.maketrans({"ø": "o", "Ø": "O", "æ": "ae", "Æ": "AE", "œ": "oe", "Œ": "OE", "ł": "l", "Ł": "L",
                         "ß": "ss", "þ": "th", "Þ": "Th", "ð": "d", "Ð": "D", "đ": "d", "Đ": "D", "ı": "i"})


def norm(s):
    """Normaliserat namn för jämförelser: små bokstäver, utan accenter och skiljetecken.
    Nordiska/polska tecken som NFKD inte delar upp (ø, æ, ł, ß, þ) skrivs om i stället för att försvinna.
    Namn helt utan latinska tecken (kyrilliska, japanska m.m.) behåller sina tecken i stället för att bli ''."""
    s = str(s or "")
    ascii_ = unicodedata.normalize("NFKD", s.translate(_TECKEN)).encode("ascii", "ignore").decode().lower()
    ascii_ = re.sub(r"^the\s+", "", ascii_)
    ut = re.sub(r"[^a-z0-9]+", "", ascii_)
    return ut or re.sub(r"\W+", "", s.lower())


def stad(namn):
    if not namn:
        return namn
    namn = re.sub(r"\s+[KkVvNnSsØø]$", "", namn.strip())
    return STADNAMN.get(namn, namn)


def unika(namn):
    """Tar bort dubbletter som bara skiljer i stavning eller skiljetecken ('AC/DC' och 'ACDC').
    Namn som börjar lika räknas INTE som samma band: 'Ghost' och 'Ghost Bath' är olika band,
    och ett utelämnat band i en line-up är en förlust som inte syns."""
    ut, sedda = [], set()
    for n in namn:
        k = norm(n) or n
        if k not in sedda:
            sedda.add(k)
            ut.append(n)
    return ut


TRIBUTE_ORD = re.compile(r"tribut|\bcover|hyllning|experience|\bshow\b|revival|\bplays\b|performs", re.I)


def huvudband(a):
    """'Judas Priest & In Flames (Göteborg Brinner)' -> 'Judas Priest'.
    En avslutande parentes med tribute/cover-ord behålls, så att 'Dead by April (Tribute)' inte blir samma band som Dead by April."""
    a = str(a)
    m = re.search(r"\s*\((.*)\)\s*$", a)
    if m and not TRIBUTE_ORD.search(m.group(1)):
        a = a[:m.start()]
    return re.split(r" & | – |: | \+ ", a)[0].strip()


def svdatum(iso):
    d = dt.date.fromisoformat(iso)
    return f"{d.day} {MAN[d.month - 1]} {d.year}"


def lyssnare_tal(txt):
    """'cirka 182 000' -> 182000, 'cirka 6,4 miljoner' -> 6400000"""
    if txt is None:
        return None
    t = str(txt).lower().replace(" ", " ")
    m = re.search(r"([\d,.]+)\s*miljon", t)
    if m:
        return int(float(m.group(1).replace(",", ".")) * 1_000_000)
    m = re.search(r"(\d[\d ]*\d|\d)", t)
    return int(m.group(1).replace(" ", "")) if m else None


def lyssnare_text(n):
    if n >= 1_000_000:
        return "cirka " + f"{n / 1_000_000:.1f}".replace(".", ",").replace(",0", "") + " miljoner"
    return "cirka " + f"{round(n, -3):,}".replace(",", " ")


# ---------- källor ----------


ISOLAND = {"SE": "Sverige", "NO": "Norge", "DK": "Danmark", "FI": "Finland", "IS": "Island", "DE": "Tyskland",
           "GB": "Storbritannien", "US": "USA", "CA": "Kanada", "FR": "Frankrike", "IT": "Italien", "ES": "Spanien",
           "PT": "Portugal", "NL": "Nederländerna", "BE": "Belgien", "CH": "Schweiz", "AT": "Österrike",
           "PL": "Polen", "CZ": "Tjeckien", "GR": "Grekland", "IE": "Irland", "AU": "Australien", "NZ": "Nya Zeeland",
           "JP": "Japan", "BR": "Brasilien", "MX": "Mexiko", "EE": "Estland", "LV": "Lettland", "LT": "Litauen",
           "HU": "Ungern", "RO": "Rumänien", "UA": "Ukraina", "RU": "Ryssland", "IL": "Israel", "ZA": "Sydafrika",
           "AR": "Argentina", "CL": "Chile", "FO": "Färöarna", "SK": "Slovakien", "SI": "Slovenien",
           "HR": "Kroatien", "RS": "Serbien", "BG": "Bulgarien", "TR": "Turkiet", "CN": "Kina", "KR": "Sydkorea",
           "IN": "Indien", "CO": "Colombia", "PE": "Peru", "BY": "Belarus", "LU": "Luxemburg",
           "XW": "Flera länder", "XE": "Europa"}


FAVORITER = os.path.join(DATA, "favoriter.txt")


def favoriter():
    """Banden i favoriter.txt (ett per rad, # för kommentarer), normaliserade."""
    if not os.path.exists(FAVORITER):
        return set()
    with open(FAVORITER, encoding="utf-8") as f:
        return {norm(r.split("#")[0]) for r in f if r.split("#")[0].strip()}


def ar_icke_rock(genre, regler):
    """True om genredatan tydligt säger pop/hiphop/folk m.m. och inget rock-/metalord finns med
    ("Pop music", "Rap/Hip Hop", men inte "Pop-punk", "Rock / pop" eller "Rap rock")."""
    g = (genre or "").lower()
    if not g or any(w in g for w in regler.get("rock_genre_skydd", [])):
        return False
    return any(w in g for w in regler.get("icke_rock_genre_ord", []))
