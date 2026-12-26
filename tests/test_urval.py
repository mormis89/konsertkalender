"""Regressionstest för urvalet av nya konserter (lyssnarregeln), namnmatchningen och källfelen i cmd_auto.
Körs: python3 tests/test_urval.py 2>&1 | tail -3   (inga nätanrop, allt sker i en tillfällig mapp)"""
import json, os, sys, tempfile

HAR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HAR), "verktyg"))
import grund, bandinfo, rapport, auto, berika, kvalitet  # noqa: E402
from unittest.mock import patch  # noqa: E402
from grund import norm, unika, huvudband  # noqa: E402

fel = []
# Testet får aldrig röra repots datafiler (2026-12-21 skrevs band.json över med testband).
REPOFILER = [os.path.join(grund.DATA, n) for n in ("band.json", "kalender.json", "data.js", "fokusbild_cache.json")]


def innehall():
    return [open(p, "rb").read() if os.path.exists(p) else None for p in REPOFILER]


FORE = innehall()


def kolla(villkor, text):
    if not villkor:
        fel.append(text)
        print("FEL:", text)


# ---------- namn ----------
kolla(norm("Møl") == "mol" and norm("Mgła") == "mgla" and norm("Æther Realm") == "aetherrealm", "norm: ø/æ/ł försvinner")
kolla(norm("БЫК") != "" and norm("メタル") != norm("БЫК"), "norm: icke-latinska namn blir tomma")
kolla(huvudband("Dead by April (Tribute)") == "Dead by April (Tribute)", "huvudband: tribute i parentes ska behållas")
kolla(huvudband("Judas Priest & In Flames (Göteborg Brinner)") == "Judas Priest", "huvudband: vanlig parentes ska bort")
for namn, svar in (("Celebrating Meat Loaf – Bat50", True), ("Meat Loaf: Celebrating 30 years", False)):
    kolla(rapport.ar_tribute({"namn": namn, "band": ["Meat Loaf"]}) is svar, f"ar_tribute: {namn}")
for namn, svar in (("The Very Best of Thin Lizzy, Phil Lynott and Gary Moore", True), ("Europe – Best of Tour", False),
                   ("Kee Marcello – The Best of Kee Marcello", False), ("Kee Marcello: Best of 40 years", False)):
    kolla(rapport.ar_tribute({"namn": namn, "band": ["Kee Marcello"]}) is svar, f"ar_tribute: {namn}")
from grund import akt  # noqa: E402
_sid = {"Sofie Svensson & Dom Där": "A", "Sofie Svensson": "B", "Uncle Acid & the Deadbeats": "C", "Uncle Acid": "C"}
kolla(akt("Sofie Svensson & Dom Där", _sid) == "Sofie Svensson & Dom Där", "akt: egen Spotify-artist behåller hela namnet")
kolla(akt("Uncle Acid & the Deadbeats", _sid) == "Uncle Acid", "akt: samma ID som första delen delas som förut")
kolla(akt("Graveyard & Blues Pills", _sid) == "Graveyard", "akt: utan eget ID delas som förut")
kolla(akt("Judas Priest & In Flames (Göteborg Brinner)", {"Judas Priest & In Flames": "X"}) == "Judas Priest & In Flames", "akt: parentes bort")
kolla(not rapport.samma_band("Dead By April", "Dead By April (Tribute)"), "samma_band: tributeband är inte originalet")
kolla(rapport.samma_band("Slash", "SLASH featuring Myles Kennedy"), "samma_band: featuring ska fortfarande matcha")
kolla(rapport.samma_band("Uncle Acid & The Deadbeats", "Uncle Acid and The Deadbeats"), "samma_band: & = and")
kolla(unika(["Ghost", "Ghost Bath"]) == ["Ghost", "Ghost Bath"], "unika: Ghost och Ghost Bath är olika band")
kolla(unika(["AC/DC", "ACDC", "Kiss"]) == ["AC/DC", "Kiss"], "unika: stavningsdubbletter ska bort")
kolla(not rapport.samma_band("Ghost", "Ghost Bath"), "samma_band: Ghost = Ghost Bath")

kolla([grund.lyssnare_text(n) for n in (23, 102, 463, 18703, 1524834)]
      == ["cirka 23", "cirka 100", "cirka 500", "cirka 19 000", "cirka 1,5 miljoner"], "lyssnare_text: små tal blir inte noll")

# ---------- urval i cmd_rapport ----------
tmp = tempfile.mkdtemp()


def sk(namn, data):
    p = os.path.join(tmp, namn)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(data, f)
    return p


def ev(i, band, genrer, namn=None, stad="Göteborg", datum="2027-03-10"):
    return {"kalla": "spelning.se", "kalla_id": f"t{i}", "datum": datum, "namn": namn or band[0], "band": band,
            "spotify": {}, "land": "Sverige", "stad": stad, "arena": f"Scen {i}", "lat": None, "lon": None,
            "genrer": genrer, "status": "Till salu", "pris": None, "lank": f"https://exempel.se/{i}", "biljett": None}

# Samma band samma dag kan spela i olika städer eller på olika arenor.
samma = ev(100, ["Band"], ["rock"])
annat_land = {**ev(101, ["Band"], ["rock"], stad="Malmö"), "kalla": "annan"}
annan_arena = {**ev(102, ["Band"], ["rock"]), "kalla": "annan"}
samma_arena = {**samma, "kalla": "annan", "kalla_id": "andra", "band": ["Band", "Support"]}
kolla(len(rapport.sla_ihop([samma, annat_land])) == 2, "olika städer får inte slås ihop")
kolla(rapport.samma_arena("Stora salen", "Kulturens Hus - Stora salen", "Luleå") and rapport.samma_arena("Idun", "Idun, Umeå Folkets Hus", "Umeå")
      and not rapport.samma_arena("Hus A - Stora salen", "Hus B - Stora salen", "Luleå"), "sal och lokal med sal är samma arena")
kolla(len(rapport.sla_ihop([samma, annan_arena])) == 2, "olika arenor får inte slås ihop")
dubblett = rapport.sla_ihop([samma, samma_arena])
kolla(len(dubblett) == 1 and "Support" in dubblett[0]["band"], "samma spelning slås ihop och support behålls")
flytt = {**samma_arena, "datum": "2027-03-11"}
kolla(len(rapport.sla_ihop([samma, flytt])) == 2, "olika datum får inte slås ihop")


# Malmös Saluhallen är en del av Slagthuset; en evenemangskod bekräftar
# att olika lokalnamn faktiskt avser samma spelning.
kod = "abcdef123456789"
direkt = "https://secure.tickster.com/" + kod
publik = "https://www.tickster.com/se/sv/events/" + kod + "/2027-03-10/band"
malmo = {**samma, "stad": "Malmö", "arena": "Slagthuset", "biljett": direkt}
saluhall = {**samma_arena, "stad": "Malmö", "arena": "Saluhallen", "biljett": publik}
ihop = rapport.sla_ihop([malmo, saluhall])
kolla(len(ihop) == 1 and ihop[0]["arena"] == rapport.SALUHALLEN
      and "Support" in ihop[0]["band"], "Saluhallen: samma Tickster-kod och support bevaras")
kolla(len(rapport.sla_ihop([malmo, {**saluhall, "biljett": direkt + "x"}])) == 2,
      "Saluhallen: olika Tickster-koder får inte slå ihop Slagthusets scener")
kolla(len(rapport.sla_ihop([malmo, {**saluhall, "arena": "Slagthuset", "biljett": direkt + "x"}])) == 2,
      "separata event-ID:n på samma arena samma dag bevaras")
kolla(rapport.saluhallen_namn("Saluhallen", "Lund") == "Saluhallen",
      "Saluhallen i Lund påverkas inte")
kal_test = {"C": [
    {"a": "Band", "c": "Malmö", "v": "Slagthuset", "i": "2027-03-10", "ad": "2026-12-16", "u": direkt},
    {"a": "Band", "c": "Malmö", "v": "Saluhallen", "i": "2027-03-10", "ad": "2026-12-18", "u": publik, "s": "Support"},
    {"a": "Band", "c": "Malmö", "v": "Slagthuset", "i": "2027-03-10", "ad": "2026-12-18", "u": direkt + "x"},
    {"a": "Band", "c": "Lund", "v": "Saluhallen", "i": "2027-03-10", "ad": "2026-12-18", "u": direkt},
], "VP": {"Saluhallen|Malmö": [55.7017, 13.1946], "Slagthuset|Malmö": [55.6112, 13.0019],
          "Saluhallen|Lund": [55.7017, 13.1946]}}
kvalitet.rensa_kalender(kal_test)
kolla(len(kal_test["C"]) == 3 and kal_test["C"][0]["v"] == rapport.SALUHALLEN
      and kal_test["C"][0]["s"] == "Support" and kal_test["C"][0]["ad"] == "2026-12-16",
      "Saluhallen: befintliga dubbletter sammanslås utan förlorad support")
kolla(kal_test["VP"][rapport.SALUHALLEN + "|Malmö"] == [55.6112, 13.0019]
      and kal_test["VP"]["Saluhallen|Lund"] == [55.7017, 13.1946]
      and "Saluhallen|Malmö" not in kal_test["VP"], "Saluhallen: felaktig Malmö-cache tas bort")
fore = json.dumps(kal_test, sort_keys=True)
kvalitet.rensa_kalender(kal_test)
kolla(fore == json.dumps(kal_test, sort_keys=True), "Saluhallen: rättningen är idempotent")


regler = json.load(open(grund.REGLER, encoding="utf-8"))
band_db = {b: {"lyssnare": n} for b, n in {"Stor Support": 200000, "Liten Rockare": 20000, "Sjunde Bandet": 300000}.items()}
band_db["Känt Rockband"] = {"lyssnare": 200000, "genre": "Hårdrock"}
band_db.update({"Angus": {"lyssnare": 297203, "spotify": "namne-id"},
                "Krogband": {"lyssnare": 200000}, "Fel Namne": {"lyssnare": 150000, "spotify": "fel-id"},
                "Riktigt Metalband": {"lyssnare": 200000}, "Rätt Namne": {"lyssnare": 150000, "spotify": "match-id"}})
kallor = {"hamtad": "2026-12-18T05:00", "fel": [], "evenemang": [
    ev(1, ["Okänd Head", "Stor Support"], ["rock"]),                         # huvudbandet okänt, support 200k: med
    ev(2, ["Okänt Metalband"], ["metal"], stad="Malmö"),                      # metal-tagg räcker inte: okänd siffra, ingen verifierad Spotify-siffra -> bort (prövas igen nästa körning)
    ev(3, ["Rumours of Fleetwood Mac"], ["arts-and-culture", "rock"], stad="Lund"),  # tribute: bort
    ev(4, ["Liten Rockare"], ["rock", "metal"], stad="Umeå"),                          # känd siffra under 80k, ingen tagg: bort
    ev(5, ["Popstjärna"], ["pop", "rock"], stad="Boden"),                     # pop: bort
    ev(14, ["Känt Rockband"], ["pop", "rock"], stad="Kalmar"),                # pop/rock i källan men egen genre är hårdrock: med
    ev(15, ["Känt Rockband"], ["pop", "rock", "tribute"], stad="Växjö"),       # tribute-taggen räddas inte
    ev(6, ["B1", "B2", "B3", "B4", "B5", "B6", "Sjunde Bandet"], ["rock"], stad="Luleå"),  # 7:e bandet kvalificerar
    ev(7, ["Ghost", "Ghost Bath"], ["metal"], stad="Visby"),
    ev(8, ["Svartlistat Stöd", "Angus"], ["rock"]),
    ev(9, ["Krogband"], ["rock"], namn="Krogshow AC/DC & EUROPE"),
    {**ev(10, ["Fel Namne"], ["metal"]), "spotify": {"Fel Namne": "ratt-id"}},
    {**ev(11, ["Okänt Head 2", "Fel Namne"], ["metal"]), "spotify": {"Fel Namne": "ratt-id"}},
    ev(12, ["Riktigt Metalband", "Angus"], ["metal"]),
    {**ev(13, ["Rätt Namne"], ["metal"]), "spotify": {"Rätt Namne": "match-id"}},
]}
rapport.KAL = sk("kal.json", {"C": [], "F": [], "SID": {}, "LS": {}, "GN": {}, "TT": {}, "IB": {}, "CO": {}, "TS": {}, "CP": {}, "TK": {}})
rapport.KALLOR = sk("kallor.json", kallor)
rapport.REGLER = sk("regler.json", regler)
rapport.HOPPADE = sk("hoppade.json", [])
rapport.KAND = os.path.join(tmp, "kand.json")
rapport.RAPPORT = os.path.join(tmp, "rapport.md")
rapport.KALLHALSA = sk("kallhalsa.json", [{"datum": "x", "antal": {}}])  # statistiken skrivs hit, inte till repots fil
rapport.BAND = bandinfo.BAND = grund.BAND = sk("band.json", band_db)

# Kandidatmatchningen får inte läsa en namnes Spotify-siffra.
rapport.spotapi = lambda: {"sok": {"Fel Namne": "annan-id"}}
rapport.spotapi_band = lambda sid: {"lyssnare": 200000}
kolla(rapport.spotify_lyssnare_kandidat(band_db, "Fel Namne", {}) is None,
      "sökresultat med annat ID får inte användas")
kolla(bandinfo.band_lyssnare(band_db, "Fel Namne", "ratt-id") == (None, False),
      "cachekonflikt får inte göra nätanrop eller returnera fel lyssnare")
rapport.spotify_lyssnare_kandidat = lambda db, b, e: None  # inga nätanrop
samla = rapport.cmd_rapport(["--samla"])
kolla("Angus" not in samla and "Fel Namne" not in samla, "uteslutna/mismatchade band får inte schemaläggas för lyssnaruppslag")
rapport.cmd_rapport([])
kolla(grund.ar_rock("Post-grunge / Hårdrock", grund.las(grund.REGLER)) and not grund.ar_rock("Synthpop", grund.las(grund.REGLER)),
      "ar_rock: egen genre")
kand = {c["band"][0]: c for c in json.load(open(rapport.KAND, encoding="utf-8"))}
kolla("Stor Support" in kand and "Okänd Head" not in kand, "stödband på 200k ska kvalificera evenemanget och bli kortets huvudband")
kolla("Popstjärna" not in kand and kand.get("Känt Rockband", {}).get("stad") == "Kalmar", "egen rockgenre går före källans pop-tagg")
c = kand.get("Stor Support") or {}
kolla(c.get("lyssnare") == 200000 and c.get("kval_lyssnare") == 200000 and c.get("kval_band") == "Stor Support",
      f"kortets siffra ska vara den kvalificerande aktens egen: {c.get('lyssnare')}, {c.get('kval_lyssnare')}")
kolla("Okänt Metalband" not in kand, "metal-tagg ger inget undantag från 80k-gränsen")
kolla(not any(c.get("metal_tagg") for c in kand.values()), "inga kandidater ska komma in via tagg")
kolla("Rumours of Fleetwood Mac" not in kand, "tribute ska bort")
kolla("Liten Rockare" not in kand, "känd siffra under 80k ska bort, även med metal-tagg")
kolla("Popstjärna" not in kand, "pop ska bort")
kolla("Sjunde Bandet" in kand and kand["Sjunde Bandet"].get("kval_band") == "Sjunde Bandet" and "B1" not in kand, "band långt ner i raden ska kunna kvalificera och bli huvudband")
kolla("Svartlistat Stöd" not in kand, "svartlistat supportband får inte kvalificera spelning")
kolla("Krogband" not in kand, "krogshow ska filtreras bort")
kolla("Fel Namne" not in kand and "Okänt Head 2" not in kand, "fel Spotify-ID får inte kvalificera huvud- eller supportband")
kolla("Riktigt Metalband" in kand and kand["Riktigt Metalband"]["kval_band"] == "Riktigt Metalband",
      "riktigt huvudband ska fortfarande kunna kvalificera oberoende av svartlistat supportband")
kolla("Rätt Namne" in kand, "matchande ID får fortfarande kvalificera")
kolla("Ghost" not in kand, "Ghost-evenemanget har okänd siffra och ska inte med utan 80k")
kolla(unika(["Ghost", "Ghost Bath"]) == ["Ghost", "Ghost Bath"], "båda banden i en line-up ska bevaras")
# siffran sparas på rätt band när kandidaten läggs in
with patch.object(rapport, "spelning_biljett", return_value=None):
    rapport.cmd_lagg_till([c["id"]] if c else [])
kal = json.load(open(rapport.KAL, encoding="utf-8"))
kolla("Okänd Head" not in kal["LS"], "stödbandets tal ska inte sparas som huvudbandets lyssnare (LS)")
kolla(any(x["a"] == "Stor Support" and "Okänd Head" in x["s"] for x in kal["C"]), "evenemanget ska läggas in med det kvalificerande bandet först")

# Samma band och datum på annan ort eller arena ska finnas kvar.
rapport.KAL = sk("kal-identitet.json", {
    "C": [{"a": "Stor Support", "i": "2027-03-10", "c": "Göteborg", "v": "Scen 1", "s": "Förband"}],
    "F": [], "SID": {}, "LS": {}, "GN": {}, "TT": {}, "IB": {}, "CO": {}, "TS": {}, "CP": {}, "TK": {},
})
poster = [
    {**ev(20, ["Stor Support"], ["rock"]), "arena": "Scen 1"},
    {**ev(21, ["Stor Support"], ["rock"]), "arena": "Scen 2"},
    {**ev(22, ["Stor Support"], ["rock"], stad="Malmö"), "arena": "Scen 3"},
    {**ev(23, ["Förband"], ["rock"]), "arena": "Scen 1"},
]
rapport.KALLOR = sk("kallor-identitet.json", {"hamtad": "x", "fel": [], "evenemang": poster})
rapport.cmd_rapport([])
resultat = json.load(open(rapport.KAND, encoding="utf-8"))
kolla({c["arena"] for c in resultat} == {"Scen 2", "Scen 3"},
      "befintlig konsert och support ska matchas medan andra arenor och städer behålls")

# ---------- gästnamn i huvudbandet ----------
_slash = {"band": ["SLASH featuring Myles Kennedy and The Conspirators", "SLASH", "Myles Kennedy", "The Conspirators", "Förband"]}
kolla(rapport.dela_gaster(_slash, set())["band"] == ["SLASH", "Myles Kennedy and The Conspirators", "Förband"],
      "gästerna ska bli support till huvudakten")
kolla(rapport.dela_gaster({"band": ["Slash ft. Myles Kennedy"]}, {"slash"})["band"] == ["Slash", "Myles Kennedy"],
      "gäster delas av när huvudakten finns i kalendern")
kolla(rapport.dela_gaster({"band": ["Okänd feat. Gäst"]}, {"slash"})["band"] == ["Okänd feat. Gäst"],
      "okänd huvudakt behåller hela namnet")

# ---------- samma biljettlänk men annan stavning av lokalen är ingen ny konsert ----------
_lank = "https://secure.tickster.com/h7bda12j1tf5rp8"
rapport.KAL = sk("kal-redan.json", {
    "C": [{"a": "Stor Support", "i": "2027-03-10", "c": "Linköping", "v": "Skyltenlkpg", "u": _lank}],
    "F": [], "SID": {}, "LS": {}, "GN": {}, "TT": {}, "IB": {}, "CO": {}, "TS": {}, "CP": {}, "TK": {},
})
_bas = {"kalla": "spelning.se", "band": ["Stor Support"], "spotify": {}, "land": "Sverige", "stad": "Linköping",
        "arena": "Skylten", "status": "Till salu", "lyssnare": 200000, "biljett": None}
rapport.KAND = sk("kand-redan.json", [{**_bas, "id": "K1", "datum": "2027-03-10", "lank": "https://exempel.se/1"},
                                      {**_bas, "id": "K2", "datum": "2027-03-11", "lank": "https://exempel.se/2"}])
with patch.object(rapport, "spelning_biljett", return_value=_lank):
    kolla(rapport.cmd_lagg_till(["K1", "K2"]) == ["K1"], "konserten som redan finns ska rapporteras som redan inlagd")
kolla([c["i"] for c in json.load(open(rapport.KAL, encoding="utf-8"))["C"]] == ["2027-03-10", "2027-03-11"],
      "bara den nya konserten ska läggas in")

# ---------- festivalens eget namn räknas inte som utökad line-up ----------
_fk = {"C": [], "F": [{"n": "Graspop Metal Meeting", "b": ["Ghost"], "i": "2027-06-17"}], "W": {}}
_fe = {"namn": "Graspop Metal Meeting 2027", "datum": "2027-06-17", "genrer": ["metal"], "band": ["Graspop Metal Meeting", "Ghost"]}
_fs = {"festival": "Graspop Metal Meeting", "band": ["Graspop Metal Meeting", "Mastodon"]}
_fr = {"fran": "2027-01-01", "till": "2028-12-31"}
with patch.object(berika, "las", side_effect=[_fk, {"festivaler": [_fe], "festivalsajter": []}, _fr]), patch.object(berika, "skriv"):
    kolla(berika.cmd_festivaler([]) == ([], []), "festivalens eget namn är inget nytt band")
with patch.object(berika, "las", side_effect=[_fk, {"festivaler": [], "festivalsajter": [_fs]}, _fr]), patch.object(berika, "skriv"):
    berika.cmd_festivaler([])
    kolla(_fk["F"][0]["b"] == ["Ghost", "Mastodon"], "nya band från festivalsajten ska fortfarande läggas till")

# ---------- cmd_auto: fungerande källor fortsätter när två fallerar ----------
anrop = []
for namn in ("cmd_status", "cmd_rapport", "cmd_festivaler", "cmd_berika", "cmd_bygg", "cmd_lagg_till", "cmd_hoppa"):
    setattr(auto, namn, (lambda n: lambda *a, **k: anrop.append(n) or ([], []))(namn))
auto.spara_ogiltiga = lambda: None
auto.kallor_farska = lambda: True
auto.skriv_mejl_html = lambda: None
auto.skriv_avisering = lambda *a, **k: None
auto.skriv_larm = lambda *a, **k: None
auto.halsorad = lambda: []
auto.AVISERING = auto.AVISERING_JSON = auto.AVISERING_HTML = os.path.join(tmp, "finns-inte")
auto.RAPPORT = os.path.join(tmp, "rapport-auto.md")
auto.KAND = sk("kand-auto.json", [])
auto.KAL = sk("kal-auto.json", {"C": []})
auto.KALLOR = sk("kallor-auto.json", {"hamtad": "x", "fel": ["A: nere", "B: nere"], "fest_fel": [], "evenemang": [{"kalla": "C"}]})
auto.cmd_fokusbild = lambda *a, **k: None  # skriver annars testets bandregister till repots band.json
auto.cmd_auto([])
kolla("cmd_rapport" in anrop and "cmd_status" in anrop, f"två trasiga källor ska inte stoppa tillägget: {anrop}")
anrop.clear()
auto.KALLOR = sk("kallor-tom.json", {"hamtad": "x", "fel": ["A: nere"], "fest_fel": [], "evenemang": []})
auto.cmd_auto([])
kolla("cmd_rapport" not in anrop and "cmd_bygg" in anrop, f"utan några evenemang ska inget läggas till men bygget köras: {anrop}")
# En konsert som redan fanns ska varken stå i körningens rapport eller i mejlet.
_mejl = []
auto.KALLOR = sk("kallor-redan.json", {"hamtad": "x", "fel": [], "fest_fel": [], "evenemang": [{"kalla": "C"}]})
auto.KAND = sk("kand-auto-redan.json", [{"id": f"K{n}", "namn": b, "arena": "Scen", "band": [b], "datum": "2027-03-10", "stad": "X"}
                                        for n, b in ((1, "Fanns Redan"), (2, "Helt Ny"))])
auto.cmd_lagg_till = lambda med: ["K1"]
auto.skriv_avisering = lambda kand, med, nya_f: _mejl.append(med)
auto.ta_bort_icke_rock = lambda band: _mejl.append(band) or []
auto.kanon = lambda kal, b: b
auto.cmd_auto([])
kolla(_mejl == [["K2"], ["Helt Ny"]], f"bara nya konserter ska mejlas: {_mejl}")
kolla("Fanns Redan" not in open(auto.RAPPORT, encoding="utf-8").read(), "redan inlagd konsert ska inte stå som inlagd")

# ---------- status: samma Tickster-länk hämtas en gång ----------
lank = "https://secure.tickster.com/abcdef123456"
kal = {"C": [{"a": "A", "i": "2027-01-01", "u": lank},
             {"a": "B", "i": "2027-01-02", "u": lank + "?ref=test"}], "TS": {}, "CP": {}}
with patch.object(berika, "las", side_effect=[kal, {"evenemang": []}, {}]), \
        patch.object(berika, "skriv"), patch.object(berika, "tickster_status", return_value="Få biljetter kvar") as tick:
    berika.cmd_status([])
    kolla(tick.call_count == 1, "samma Tickster-länk får bara läsas en gång")
    kolla(len(kal["TS"]) == 2, "båda konserterna ska få biljettstatus")

# ---------- beständig statuscache: färsk, utgången och nätfel ----------
import datetime as dt
kod = "abcdef123456"
far = (berika.IDAG + dt.timedelta(days=120)).isoformat()
kal = {"C": [{"a": "A", "i": far, "u": lank}], "TS": {}, "CP": {}}
post = {"datum": (berika.IDAG - dt.timedelta(days=2)).isoformat(), "status": "Kontrollerad"}
with patch.object(berika, "las", side_effect=[kal, {"evenemang": []}, {kod: post}]), \
        patch.object(berika, "skriv"), patch.object(berika, "tickster_status") as tick:
    berika.cmd_status([])
    kolla(tick.call_count == 0, "färsk kontroll av avlägsen konsert ska återanvändas")
kal["C"][0]["i"] = (berika.IDAG + dt.timedelta(days=10)).isoformat()
with patch.object(berika, "las", side_effect=[kal, {"evenemang": []}, {kod: post}]), \
        patch.object(berika, "skriv") as skriv, patch.object(berika, "tickster_status", return_value=None) as tick:
    berika.cmd_status([])
    kolla(tick.call_count == 1, "nära konsert ska läsas dagligen")
    kolla(skriv.call_args_list[0].args[1][kod] == post, "nätfel får inte förnya cache")
kolla(berika.tickster_kod("https://example.org/tickster.com/abcdef123456") is None,
      "endast Ticksters egna värdar")

# ---------- festivalens eget namn är inget band ----------
import bygg  # noqa: E402
_f = {"F": [{"n": "Download Festival", "b": ["Download Festival", "Download", "Ghost"], "bad": {"Download Festival": "2026-12-18"}}]}
kolla(bygg.rensa_festivalnamn(_f) == 1 and _f["F"][0]["b"] == ["Download", "Ghost"] and _f["F"][0]["bad"] == {},
      "bara exakt festivalnamn ska bort ur line-upen")

# ---------- nyhetsbrevet: favorit på festival och som förband, och aldrig så stort att Gmail klipper det ----------
import nyhetsbrev
_tomkal = {"SID": {}, "LS": {}, "TT": {}, "IB": {}}
_post = lambda i, band: {"datum": "2027-03-10", "alla": [band, "Favoritbandet"], "stad": "Umeå", "arena": f"Scen {i}",
                         "land": "Sverige", "status": "Till salu", "pris": "300 SEK", "lank": "https://exempel.se"}
_fest = lambda n: {"namn": f"Festival {n}", "datum": "1 juni 2027", "plats": "Borås", "land": "Sverige",
                   "lank": "https://exempel.se", "band": ["Favoritbandet"] + [f"Band {x}" for x in range(200)], "totalt": 201}
_html = nyhetsbrev.bygg_html({"fav": [_post(0, "Huvudakt")], "sv": [_post(0, "Huvudakt")], "fest": [], "uppd": [_fest(1)]},
                             _tomkal, {"favoritbandet"}, dt.date(2026, 12, 26))
kolla("1 ny spelning" in _html and "Nya spelningar" not in _html, "favoritens spelning ska bara stå en gång")
kolla("&#9733; Favoritbandet" in _html and "Spelar på Festival 1" in _html, "favoriten ska markeras, även på festival")
_stor = {"fav": [], "sv": [_post(n, f"Akt {n % 300}") for n in range(900)], "fest": [_fest(n) for n in range(100)], "uppd": []}
_html = nyhetsbrev.bygg_html(_stor, _tomkal, set(), dt.date(2026, 12, 26))
kolla(len(_html.encode()) <= nyhetsbrev.MAX_BYTE and "band till på sajten" in _html, f"stora mejl ska kortas: {len(_html)}")

kolla(innehall() == FORE, "testet ändrade repots datafiler")

print("OK urval" if not fel else f"{len(fel)} FEL")
sys.exit(1 if fel else 0)
