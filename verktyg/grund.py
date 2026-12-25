"""Gemensamt: sökvägar, läs/skriv, nätanrop, namnhjälpare."""
import datetime as dt
import email.utils
import math
import json
import os
import re
import sys
import threading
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


class NatBlockerat(RuntimeError):
    """En värd har nekat eller bett om för lång paus: gör inga fler anrop under körningen."""


class NatUttomt(RuntimeError):
    """HTTP-hämtningens egna omförsök är uttömda; ladda inte om hela källan."""


def retry_after(e):
    """Sekunder enligt Retry-After (sekunder eller HTTP-datum); förkorta aldrig serverns väntan."""
    if not isinstance(e, urllib.error.HTTPError) or not e.headers:
        return None
    v = e.headers.get("Retry-After")
    if not v:
        return None
    try:
        v = v.strip()
        if v.isdigit():
            return int(v)
        return max(0, math.ceil(email.utils.parsedate_to_datetime(v).timestamp() - time.time()))
    except (ValueError, TypeError, OverflowError, OSError):
        return None


MAX_NAT_VANTA = 120  # längre uttryckliga pauser får vänta till nästa körning
SPELNING_PAUS = 1.5
TICKSTER_PAUS = 1.0
METALGIGS_PAUS = 0.5
_NAT_LAS = threading.Lock()
_NAT_VARDAR = {}


def _nat_vard(url):
    """Samla kända alias; inga delsträngsmatchningar av domännamn."""
    vard = (urllib.parse.urlsplit(url).hostname or "").lower().rstrip(".")
    for doman in ("spelning.se", "tickster.com"):
        if vard == doman or vard.endswith("." + doman):
            return doman
    return vard


class _NatVard:
    def __init__(self):
        self.las = threading.Lock()
        self.startlas = threading.Lock()
        self.senast = None
        self.vanta_till = 0.0
        self.blockerad = False
        self.antal_429 = 0


def _nat_tillstand(vard):
    with _NAT_LAS:
        return _NAT_VARDAR.setdefault(vard, _NatVard())


def nat_vanta(url):
    """Gemensam paus före anrop till samma värd, även mellan flera trådar.

    Håll bara den aktuella värdens lås vid väntan, så oberoende källor kan gå parallellt.
    Detta är processlokalt, inte en kvot över separata GitHub-jobb.
    """
    vard = _nat_vard(url)
    paus = {"spelning.se": SPELNING_PAUS, "tickster.com": TICKSTER_PAUS,
            "metalgigs.se": METALGIGS_PAUS}.get(vard, 0)
    tillstand = _nat_tillstand(vard)
    with tillstand.startlas:  # ordna anropsstart, men låt pågående anrop rapportera fel
        while True:
            with tillstand.las:
                if tillstand.blockerad:
                    raise NatBlockerat(f"{vard}: nätanrop pausade resten av körningen")
                nu = time.monotonic()
                vanta_till = tillstand.vanta_till
                # Avrunda en serverstyrd paus uppåt, aldrig nedåt.
                kvar = max(0, math.ceil(vanta_till - nu))
                if tillstand.senast is not None:
                    kvar = max(kvar, paus - (nu - tillstand.senast))
            if kvar > 0:
                time.sleep(kvar)
            with tillstand.las:
                if tillstand.blockerad:
                    raise NatBlockerat(f"{vard}: nätanrop pausade resten av körningen")
                if tillstand.vanta_till > vanta_till:
                    continue  # ett annat pågående anrop har fått en ny paus
                tillstand.senast = time.monotonic()
                return


def _nat_fel(url, e):
    """Dela en 429/503-paus med andra trådar; 403 eller upprepad 429 avbryter värden."""
    if e.code not in (403, 429, 503):
        return
    tillstand = _nat_tillstand(_nat_vard(url))
    vanta = retry_after(e)
    with tillstand.las:
        if e.code == 429:
            tillstand.antal_429 += 1
        if e.code == 403 or tillstand.antal_429 >= 2 or (vanta is not None and vanta > MAX_NAT_VANTA):
            tillstand.blockerad = True
        elif e.code == 429 or vanta is not None:
            tillstand.vanta_till = max(tillstand.vanta_till, time.monotonic() +
                                       (vanta if vanta is not None else 20))
        if tillstand.blockerad:
            raise NatBlockerat(f"{_nat_vard(url)}: HTTP {e.code}; avbryter värden denna körning") from e


def hamta_url(req, timeout=30, oppnare=None):
    """GET med gemensam takthållning. Befintlig urllib-proxy/TLS/cookie-hantering bevaras."""
    url = req.full_url if isinstance(req, urllib.request.Request) else req
    nat_vanta(url)
    try:
        return (oppnare.open if oppnare is not None else urllib.request.urlopen)(req, timeout=timeout)
    except urllib.error.HTTPError as e:
        # En omdirigering kan ha bytt värd; respektera i så fall värden som svarade.
        _nat_fel(e.url or url, e)
        raise


def nat_blockerat(e):
    """Använd i yttre omförsök: åtkomstnekad/rate-limit ska inte starta hela källan igen."""
    sedda = set()
    while e is not None and id(e) not in sedda:
        sedda.add(id(e))
        if isinstance(e, NatBlockerat) or (isinstance(e, urllib.error.HTTPError)
                and (e.code in (403, 429) or (e.code == 503 and (retry_after(e) or 0) > MAX_NAT_VANTA))):
            return True
        e = e.__cause__
    return False


def nat_slutprovat(e):
    if nat_blockerat(e):
        return True
    sedda = set()
    while e is not None and id(e) not in sedda:
        sedda.add(id(e))
        if isinstance(e, NatUttomt):
            return True
        e = e.__cause__
    return False


def tillfalligt(e):
    """Nätverk, tidsgräns, 5xx och ett första kort 429 får provas igen."""
    if isinstance(e, NatBlockerat):
        return False
    if isinstance(e, urllib.error.HTTPError):
        return (e.code >= 500 or e.code in (408, 425, 429)) and not (
            e.code in (429, 503) and (retry_after(e) or 0) > MAX_NAT_VANTA)
    return True


DEEZER_FEL = [0]  # fel i rad från Deezer; efter några hoppar vi över Deezer resten av körningen
DEEZER_MAX_FEL = 5


def hamta_json(url, forsok=4):
    """JSON med paus per värd. Tillfälliga fel provas med ökande väntan.
    Vid 429 eller 503 med Retry-After äger hamta_url pausen (ingen dubbel väntan).
    Deezer får ingen egen omkörning vid 403/429; övriga värdar provar max ett kort 429 igen.
    """
    deezer = _nat_vard(url) == "api.deezer.com"
    if deezer and DEEZER_FEL[0] >= DEEZER_MAX_FEL:
        raise RuntimeError(f"{url}: Deezer hoppas över (för många fel i rad)")
    req = urllib.request.Request(url, headers={"User-Agent": UA_HTML, "Accept": "application/json"})
    for n in range(forsok):
        try:
            with hamta_url(req, timeout=30) as r:
                d = json.load(r)
            if deezer:
                DEEZER_FEL[0] = 0
            return d
        except Exception as e:  # noqa: BLE001
            if deezer and nat_blockerat(e):
                DEEZER_FEL[0] += 1
                raise RuntimeError(f"{url}: {e}") from e
            if deezer and n == forsok - 1:
                DEEZER_FEL[0] += 1
            if n == forsok - 1 and n > 0:
                raise NatUttomt(f"{url}: {e}") from e
            if n == forsok - 1 or not tillfalligt(e):
                raise RuntimeError(f"{url}: {e}") from e
            vanta = VANTA[min(n, len(VANTA) - 1)]
            if isinstance(e, urllib.error.HTTPError) and (e.code == 429 or
                    (e.code == 503 and retry_after(e) is not None)):
                print(f"  servern begär paus; nytt försök ({e})", file=sys.stderr)
                continue  # samma väntan delas med värdens övriga trådar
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
    En parentes utan mellanslag före hör till namnet: "Queen(ares)" är inte Queen.
    En avslutande parentes med tribute/cover-ord behålls, så att 'Dead by April (Tribute)' inte blir samma band som Dead by April."""
    a = str(a)
    m = re.search(r"\s+\((.*)\)\s*$", a)
    if m and not TRIBUTE_ORD.search(m.group(1)):
        a = a[:m.start()]
    return re.split(r" & | – |: | \+ ", a)[0].strip()


def akt(a, sid):
    """Som huvudband, men en akt med "&" i namnet som har en egen Spotify-artist (annat ID än första delen)
    behåller hela namnet: "Sofie Svensson & Dom Där" är inte soloartisten Sofie Svensson, och "Adolphson & Falk"
    är inte "Adolphson". sid är kalenderns SID (namn -> Spotify-ID)."""
    hb = huvudband(a)
    hel = re.sub(r"\s+\((.*)\)\s*$", "", str(a)).strip()
    if hel != hb and " & " in hel and not re.search(r" – |: | \+ ", hel):
        egen = sid.get(hel)
        if egen and egen != sid.get(hb):
            return hel
    return hb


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
    if n < 1000:  # "cirka 0" vore fel för ett band som har lyssnare
        return f"cirka {round(n, -2) if n >= 100 else n}"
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


def ar_rock(genre, regler):
    """True om bandets egen genre innehåller ett tydligt rock-/metalord ("Post-grunge / Hårdrock", "Folkmetal")."""
    g = (genre or "").lower()
    return any(w in g for w in regler.get("rock_genre_skydd", []))
