"""Regressionstest för genreklassificering, artistidentitet, cache och filtrering.
Körs: python3 tests/test_genre.py 2>&1 | tail -3   (inga nätanrop; MusicBrainz/Wikidata/Deezer ersätts med låtsassvar).
OBS: taggfixturerna är representativa låtsasdata, inte kopior av MusicBrainz – de testar viktningen, inte källornas innehåll."""
import datetime as dt, json, os, shutil, subprocess, sys, tempfile

HAR = os.path.dirname(os.path.abspath(__file__))
ROT = os.path.dirname(HAR)
sys.path.insert(0, os.path.join(ROT, "verktyg"))
import genretax as T, genre as G, grund  # noqa: E402

fel = []


def kolla(villkor, text):
    if not villkor:
        fel.append(text)
        print("FEL:", text)


def mb(*par):
    return {"musicbrainz": list(par)}


# ---------- 1. de tre kända felfallen ur granskningen ----------
kolla(G.valj_genre(["metalcore", "hardcore punk"]) not in (None, "Hardcore punk"), "valj_genre ska inte välja på ordlängd")
g = T.valj_genrer({"wikidata": [("metalcore", 0), ("hardcore punk", 0)]})
kolla(set(g) == {"Metalcore", "Hardcore punk"}, f"metalcore+hardcore punk ska ge båda, inte ordlängdsvinnare: {g}")
g = T.valj_genrer({"wikidata": [("black metal", 0), ("symphonic metal", 0)]})
kolla("Black metal" in g and "Symfonisk metal" in g, f"black metal+symphonic metal: {g}")
g = T.valj_genrer({"wikidata": [("djent", 0), ("blackgaze", 0), ("shoegaze", 0)]})
kolla(g and "Djent" in g and "Blackgaze" in g and "Shoegaze" not in g, f"djent/blackgaze/shoegaze ska ge genre: {g}")
kolla(T.valj_genrer({"wikidata": [("seen live", 0), ("swedish", 0), ("90s", 0)]}) == [], "okända taggar ska inte ge genre")

# ---------- 2. tabellen med band (representativa taggar) ----------
TAB = [
    ("Mork", {**mb(("black metal", 9), ("norwegian black metal", 4), ("metal", 3)), "wikidata": [("symphonic metal", 0), ("black metal", 0)]}, "Black metal", "Symfonisk metal"),
    ("Portrait", {**mb(("heavy metal", 10), ("nwobhm", 4), ("metal", 2)), "wikidata": [("heavy metal", 0)]}, "Heavy metal", "Dance"),
    ("Septicflesh", mb(("symphonic death metal", 6), ("death metal", 5), ("melodic death metal", 3)), "Symfonisk death metal", "Melodisk death metal"),
    ("Northlane", {**mb(("progressive metalcore", 5), ("metalcore", 4), ("djent", 3)), "wikidata": [("hardcore punk", 0)]}, "Progressiv metalcore", "Hardcore punk"),
    ("Pierce The Veil", {**mb(("post-hardcore", 9), ("emo", 4)), "wikidata": [("hardcore punk", 0)]}, "Post-hardcore", "Hardcore punk"),
    ("Neurosis", {**mb(("post-metal", 10), ("sludge metal", 8), ("hardcore punk", 3)), "wikidata": [("hardcore punk", 0)]}, "Postmetal", "Hardcore punk"),
    ("Boundaries", mb(("metalcore", 6), ("hardcore punk", 1)), "Metalcore", "Metal"),
    ("MØL", mb(("blackgaze", 7), ("shoegaze", 5), ("atmospheric black metal", 3), ("post-black metal", 4)), "Blackgaze", "Atmosfärisk black metal"),
    ("Meshuggah", mb(("progressive metal", 9), ("djent", 8), ("groove metal", 5), ("technical metal", 3)), "Djent", "Progressiv extrem metal"),
    ("Tarja Turunen", mb(("symphonic metal", 8), ("heavy metal", 4)), "Symfonisk metal", "Traditional heavy metal"),
]
for namn, k, vantat, ej_forst in TAB:
    g = T.valj_genrer(k)
    kolla(g and g[0] == vantat, f"{namn}: väntade först '{vantat}', fick {g}")
    kolla(g and g[0] != ej_forst and len(g) <= 3, f"{namn}: får inte börja med '{ej_forst}' och högst tre genrer: {g}")

# MusicBrainz: genre och tagg med samma namn får inte dubbelräknas
dub = T.slå_ihop_mb([{"name": "Death Metal", "count": 5}], [{"name": "death metal", "count": 5}, {"name": "seen live", "count": 9}])
kolla(dict(dub).get("death metal") == 5 and len([n for n, _ in dub if n == "death metal"]) == 1, "MB-taggar dubbelräknas")
# överensstämmelse mellan källor ger högre poäng än en ensam källa
p1 = T.poang({"musicbrainz": [("doom metal", 5)]})["doom metal"]
p2 = T.poang({"musicbrainz": [("doom metal", 5)], "wikidata": [("doom metal", 0)]})["doom metal"]
kolla(p2 > p1, "överensstämmelse ska höja poängen")
# Deezer räknas aldrig med i viktningen
kolla(T.poang({"deezer": [("pop", 1)]}) == {}, "Deezer ska inte påverka viktningen")
# ingen tvingad tredje genre
kolla(len(T.valj_genrer(mb(("thrash metal", 9)))) == 1, "bara en genre när källorna bara stödjer en")
kolla(len(T.valj_genrer(mb(("death metal", 9), ("doom metal", 8), ("black metal", 7), ("thrash metal", 8)))) == 3, "högst tre genrer")
# sparade svenska namn känns igen (omprövning av gamla GN)
kolla(T.kanon("Melodisk death metal") == "melodic death metal" and T.kanon("Pop-punk") == "pop punk", "svenska namn ska kunna läsas tillbaka")

# ---------- 3. säkerhet: nya genrer får inte få evenemang bortsorterade ----------
regler = json.load(open(os.path.join(ROT, "verktyg", "regler.json"), encoding="utf-8"))
for k, (sv, _f) in T.TAXONOMI.items():
    kolla(not grund.ar_icke_rock(sv, regler), f"taxonomin: '{sv}' skulle räknas som icke-rock")
    kolla(T.kanon(sv) == k, f"taxonomin: '{sv}' går inte att läsa tillbaka")
kolla(not grund.ar_icke_rock("Blackgaze / Djent", regler), "blackgaze/djent får inte ge icke-rock")

# ---------- 4. hela flödet med låtsaskällor: rättning, identitet, cache, nätfel ----------
tmp = tempfile.mkdtemp()
anrop = {"mb": 0}
MBSVAR = {
    "m-mork": ({"genres": [{"name": "black metal", "count": 9}], "tags": [{"name": "black metal", "count": 9}, {"name": "norwegian", "count": 3}]}),
    "m-tarja": ({"genres": [{"name": "symphonic metal", "count": 8}], "tags": []}),
    "m-fel": None,
}


def falsk_mb(url):
    anrop["mb"] += 1
    mbid = url.split("/artist/")[1].split("?")[0]
    if MBSVAR.get(mbid) is None:
        raise RuntimeError("502")
    return MBSVAR[mbid]


G.musicbrainz = falsk_mb
G.wd_genrer = lambda nyck: {}
G.wd_via_namn = lambda namn: {}
G.ma_genre = lambda namn, land: (None, None, True)
G.IDAG = dt.date.today()
kal = {"GN": {"Mork": "Symfonisk metal", "Tarja": "Symfonisk metal", "Tarja Turunen": "Traditional heavy metal", "Fel": "Hårdrock"},
       "SID": {"Tarja": "sp-t", "Tarja Turunen": "sp-t"}, "WP": {b: {"n": "x"} for b in ["Mork", "Tarja", "Tarja Turunen", "Fel"]}}
db = {"Mork": {"mbid": "m-mork"}, "Tarja": {"mbid": "m-tarja"}, "Tarja Turunen": {"mbid": "m-tarja"}, "Fel": {"mbid": "m-fel"}}
band = ["Mork", "Tarja", "Tarja Turunen", "Fel"]
G.genre_och_reserv(kal, db, band)
kolla(kal["GN"]["Mork"] == "Black metal", f"gammal specifik men fel genre ska rättas: {kal['GN']['Mork']}")
kolla(kal["GN"]["Tarja"] == kal["GN"]["Tarja Turunen"] == "Symfonisk metal", f"samma artist-ID ska ge samma genre: {kal['GN']}")
kolla(anrop["mb"] == 3, f"en artist med två namn slås upp en gång (3 anrop, fick {anrop['mb']})")
kolla(kal["GN"]["Fel"] == "Hårdrock", "nätfel får inte ta bort eller ändra befintlig genre")
kolla(db["Fel"]["genre_data"]["status"] == "natfel", "nätfel ska markeras som nätfel, inte som 'ingen genre'")
kolla(db["Mork"]["genre"] == kal["GN"]["Mork"] == "Black metal", "band.json och GN ska ha samma genre")
kolla(db["Mork"]["genre_data"]["status"] in ("ok", "osaker") and db["Mork"]["genre_data"]["ts"], "genre_data ska sparas med verifieringsdatum")
anrop["mb"] = 0
G.genre_och_reserv(kal, db, band)
kolla(anrop["mb"] == 0, f"cache: nätfelsartisten ska inte provas samma dag (fick {anrop['mb']} anrop)")
kolla(not G.genre_behov(db, "Fel", True, G.IDAG.isoformat()), "nätfel har beständig paus")
kolla(G.genre_behov(db, "Fel", True, (G.IDAG + dt.timedelta(days=1)).isoformat()), "prova igen efter första pausen")
G.genre_natfel(db["Fel"], (G.IDAG + dt.timedelta(days=1)).isoformat())
kolla(db["Fel"]["genre_data"]["prova_igen"] == (G.IDAG + dt.timedelta(days=3)).isoformat(), "nästa paus två dagar")
shutil.rmtree(tmp)

# ---------- 4b. Metal Archives: tolkning och träffregler (ingen nätåtkomst) ----------
kolla(T.ma_taggar("Symphonic Black/Death Metal") == ["symphonic black metal", "death metal"], f"MA-parsning: {T.ma_taggar('Symphonic Black/Death Metal')}")
kolla(T.ma_taggar("Hardcore Punk (early); Atmospheric Sludge/Post-Metal (later)") == ["hardcore punk", "sludge metal", "post-metal"], "MA-parsning med parentes och modifierare")
kolla(T.ma_taggar("Technical Groove/Thrash Metal (early); Djent (later)")[-1] == "djent", "MA djent")
rader = [("Mork", "Symphonic Black/Death Metal", "Brazil"), ("Mork", "Black Metal", "Norway")]
kolla(G.ma_traffar(rader, "Mork", "Norway") == ("Black Metal", "land"), "MA: rätt land ska ge rätt band")
kolla(G.ma_traffar(rader, "Mork", None) == (None, None), "MA: två namnlika band utan känt land ger ingen träff")
kolla(G.ma_traffar(rader[1:], "Mork", None) == ("Black Metal", "ensam"), "MA: ensam träff utan land")
kolla(G.ma_traffar(rader, "Mork", "Sweden") == (None, None), "MA: fel land ger ingen träff")
kolla(T.valj_genrer({"musicbrainz": [("black metal", 9)], "metalarchives": [("black metal", 0)]}) == ["Black metal"], "MA + MB samma genre")
# flödet: MA används för metal-artister, nätfel i MA stoppar inget
G.ma_genre = lambda namn, land: ("Atmospheric/Symphonic Death Metal", "land", False) if namn == "Septicflesh" else (None, None, True)
k2 = {"GN": {"Septicflesh": "Melodisk death metal"}, "SID": {}, "WP": {"Septicflesh": {"n": "x"}}}
d2 = {"Septicflesh": {"mbid": "m-sept", "land": "Grekland"}}
MBSVAR["m-sept"] = {"genres": [{"name": "death metal", "count": 5}], "tags": [{"name": "symphonic death metal", "count": 3}]}
G.genre_och_reserv(k2, d2, ["Septicflesh"])
kolla(k2["GN"]["Septicflesh"].startswith("Symfonisk death metal"), f"MA+MB ska rätta Septicflesh: {k2['GN']['Septicflesh']}")
kolla("metalarchives" in (d2["Septicflesh"]["genre_kalla"] or ""), "genre_kalla ska nämna metalarchives")

# ---------- 4c. prioritering, negativ cache och tidig avslutning ----------
from unittest.mock import patch
idag = G.IDAG.isoformat()
gamla = {f"Känd{i}": {"genre_data": {"status": "ok", "ts": "2000-01-01"}, "mbid": "m-mork"}
         for i in range(10)}
# Olika ID för underhållsgrupper, annars skulle de avsiktligt slås ihop.
for i, b in enumerate(gamla):
    gamla[b]["mbid"] = f"m-gammal{i}"
d3 = {**gamla, "Ny": {"mbid": "m-ny"}, "Okänd": {"genre_data": {"status": "ingen", "ts": idag}}}
k3 = {"GN": {b: "Black metal" for b in gamla}, "WP": {}, "SID": {}}
with patch.object(G, "musicbrainz", return_value={"genres": [{"name": "black metal", "count": 9}]}) as mbprov, \
     patch.object(G, "wd_genrer", return_value={}) as wdprov, \
     patch.object(G, "ma_genre", return_value=(None, None, False)) as maprov:
    G.genre_och_reserv(k3, d3, list(d3))
    kolla(mbprov.call_count == 1 and k3["GN"].get("Ny") == "Black metal", "ny artist får genre direkt; äldre väntar")
    kolla(wdprov.call_count == maprov.call_count == 0, "stark genre från MB räcker; inget reservanrop")
    mbprov.reset_mock()
    G.genre_och_reserv(k3, d3, list(d3))
    kolla(mbprov.call_count == G.GENRE_UNDERHALL_MAX, "högst fem äldre grupper på lugn dag")
kolla(not G.genre_behov(d3, "Okänd", False, idag), "negativ cache för okänd genre")
# Wikidatas fria namnfrågor ska inte upprepa ett känt nätfel.
import artistmetadata as AM
with patch.object(AM, "_sparql", side_effect=TimeoutError("timeout")) as sparql, \
     patch.object(AM, "WD_ANROP", [0]), patch.object(AM, "WD_AV", [False]):
    for _ in range(2):
        try:
            AM.wd_fraga("prov")
        except (TimeoutError, RuntimeError):
            pass
    kolla(sparql.call_count == 1 and AM.WD_ANROP[0] == 1, "Wikidata stopp efter timeout, även för nästa namnfråga")

# ---------- 5. frontend: undergenrer hamnar i rätt filterkategori, inte 'Annat' ----------
KAT = [("Black metal / Blackgaze", "Black metal"), ("Symfonisk death metal", "Death metal"), ("Djent", "Progressiv metal"),
       ("Progressiv metalcore", "Metalcore"), ("Postmetal / Sludge metal", "Doom metal"),
       ("Post-hardcore", "Post-hardcore"), ("Desert rock", "Stonerrock"), ("Crossover thrash", "Thrash metal"),
       ("Shoegaze", "Alternativ rock"), ("Heavy metal", "Heavy metal"), ("NWOBHM", "Heavy metal"),
       ("Arenarock", "Arenarock"), ("Folkmetal", "Folkmetal"), ("Mathcore", "Metalcore")]
js = """global.GN=%s;global.LS={};global.SID={};global.TT={};global.F=[];global.C=[];global.CO={};global.FC={};global.IMG={};global.IB={};global.W={};global.TS={};global.CP={};global.LB={};global.RA={};global.WP={};global.SP={};global.TK={};global.DF={};
const fs=require('fs');const vm=require('vm');vm.runInThisContext(fs.readFileSync(%s,'utf8')+';global.K=K;');
const ut={};for(const a of Object.keys(GN)){ut[a]=K.genOf(a);}console.log(JSON.stringify(ut));""" % (
    json.dumps({f"B{i}": g for i, (g, _) in enumerate(KAT)}), json.dumps(os.path.join(ROT, "sajt-logik.js")))
if shutil.which("node"):
    try:
        r = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=60)
        ut = json.loads(r.stdout)
        for i, (g, kat) in enumerate(KAT):
            kolla(kat in ut[f"B{i}"] and "Annat" not in ut[f"B{i}"], f"filter: '{g}' ska ge '{kat}', fick {ut[f'B{i}']}")
    except Exception as e:  # noqa: BLE001
        kolla(False, f"filtertest kunde inte köras: {e} {r.stderr[:200] if 'r' in dir() else ''}")

# ---------- MusicBrainz-säkring: för många fel i rad stänger av MB så att körningen inte hänger ----------
import bandinfo, urllib.error  # noqa: E402
bandinfo.MB_FEL[0] = 0
bandinfo._musicbrainz = lambda url: (_ for _ in ()).throw(urllib.error.HTTPError(url, 503, "busy", {}, None))
for _ in range(bandinfo.MB_MAX_FEL):
    try:
        bandinfo.musicbrainz("x")
    except urllib.error.HTTPError:
        pass
try:
    bandinfo.musicbrainz("x")
    kolla(False, "MB ska vara pausat efter för många fel")
except bandinfo.MBUpptaget:
    pass
bandinfo.MB_STOPP_TILL[0] = 0  # pausen löper ut
bandinfo._musicbrainz = lambda url: {"ok": 0}
kolla(bandinfo.musicbrainz("x") == {"ok": 0}, "efter pausen ska MB provas igen")
bandinfo.MB_FEL[0] = 0
bandinfo._mb_fel(bandinfo.MB_FELTID_MAX + 1)  # för mycket tid på fel: avstängt resten av körningen
bandinfo._mb_fel(0)
try:
    bandinfo.musicbrainz("x")
    kolla(False, "MB ska vara avstängt när felbudgeten är slut")
except bandinfo.MBUpptaget:
    pass
bandinfo.MB_STOPP_TILL[0] = 0
bandinfo.MB_FELTID[0] = 0
bandinfo.MB_FEL[0] = 0
bandinfo._musicbrainz = lambda url: {"ok": 1}
kolla(bandinfo.musicbrainz("x") == {"ok": 1} and bandinfo.MB_FEL[0] == 0, "lyckat anrop nollställer felräknaren")

print("OK" if not fel else f"{len(fel)} FEL")
sys.exit(1 if fel else 0)
