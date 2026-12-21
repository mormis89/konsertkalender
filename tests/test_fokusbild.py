"""Test för verktyg/fokusbild.py (högupplösta fokusbilder). Inga nätanrop: Deezer och MusicBrainz ersätts med låtsassvar.
Körs: python3 tests/test_fokusbild.py"""
import os
import sys

ROT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROT, "verktyg"))
import fokusbild as F  # noqa: E402

fel = []


def kolla(villkor, text):
    if not villkor:
        fel.append(text)
        print("FEL:", text)


HASH = "a" * 32
BILD = f"https://cdn-images.dzcdn.net/images/artist/{HASH}/1000x1000-000000-80-0-0.jpg"
TOM = "https://cdn-images.dzcdn.net/images/artist//1000x1000-000000-80-0-0.jpg"

# lyssnare: band.json först, sedan texten i LS
kal = {"LS": {"A": "cirka 6,4 miljoner", "B": "cirka 181 000", "C": ""}, "IB": {}, "C": [], "F": [], "SID": {}}
kolla(F.lyssnare(kal, {"A": {"lyssnare": 5}}, "A") == 5, "band.json går före LS")
kolla(F.lyssnare(kal, {}, "A") == 6.4e6, "miljoner tolkas")
kolla(F.lyssnare(kal, {}, "B") == 181000, "tusental tolkas")
kolla(F.lyssnare(kal, {}, "C") == 0, "tom text blir 0")

# kandidater: bara framtida band med bild, störst först, högst ANTAL_KONSERTBAND, plus festivalernas huvudband
idag = F.IDAG.isoformat()
fram, forr = "2999-01-01", "2000-01-01"
kal = {
    "LS": {f"B{i}": f"cirka {i} 000" for i in range(30)},
    "IB": {f"B{i}": "https://i.scdn.co/x" for i in range(30)} | {"Huvud": "https://i.scdn.co/h"},
    "C": [{"a": f"B{i}", "i": fram} for i in range(30)] + [{"a": "Gammal", "i": forr}],
    "F": [{"n": "Liten", "co": "Tyskland", "b": ["x"]}, {"n": "Svensk", "co": "Sverige", "b": ["Huvud", "y"]}],
    "SID": {},
}
kal["IB"]["Gammal"] = "https://i.scdn.co/g"
k = F.kandidater(kal, {})
kolla(k[0] == "B29" and len([b for b in k if b.startswith("B")]) == F.ANTAL_KONSERTBAND, "toppband först och begränsat")
kolla("Gammal" not in k, "passerade spelningar ger ingen kandidat")
kolla("Huvud" in k, "svenska festivalens huvudband är kandidat")

# bild_fran_deezer avvisar tom bild och standardbild
svar = {}
F.hamta_json = lambda url: svar
svar.update({"picture_xl": BILD})
kolla(F.bild_fran_deezer(1) == BILD, "riktig bild godtas")
svar["picture_xl"] = TOM
kolla(F.bild_fran_deezer(1) is None, "tom hash avvisas")
svar["picture_xl"] = f"https://cdn-images.dzcdn.net/images/artist/{F.TOM_BILD}/1000x1000.jpg"
kolla(F.bild_fran_deezer(1) is None, "Deezers standardbild avvisas")

# hitta: MusicBrainz-länken går före namnträff
F.deezer_via_musicbrainz = lambda db, band, sid: 77
anrop = []
def deezer(url):
    anrop.append(url)
    return {"picture_xl": BILD}
F.hamta_json = deezer
kolla(F.hitta("X", "sid", {}) == (BILD, "musicbrainz") and len(anrop) == 1, "MusicBrainz-länk används utan namnsökning")

# namnträff: kräver exakt namn, tillräckligt många fans och tydlig vinnare
F.deezer_via_musicbrainz = lambda db, band, sid: None
def sok(url):
    if "search" in url:
        return {"data": sok.data}
    return {"picture_xl": BILD}
F.hamta_json = sok
sok.data = [{"name": "Toto", "id": 1, "nb_fan": 990000}, {"name": "Toto", "id": 2, "nb_fan": 94}]
kolla(F.hitta("Toto", None, {}) == (BILD, "namn"), "tydlig vinnare godtas")
sok.data = [{"name": "Genesis", "id": 3, "nb_fan": 1210246}]
kolla(F.hitta("Toto", None, {})[0] is None, "annat namn ger ingen bild")
sok.data = [{"name": "Chelsea", "id": 4, "nb_fan": 80000}, {"name": "Chelsea", "id": 5, "nb_fan": 60000}]
kolla(F.hitta("Chelsea", None, {})[0] is None, "två jämnstora namnkrockar ger ingen bild")
sok.data = [{"name": "Liten", "id": 6, "nb_fan": 900}]
kolla(F.hitta("Liten", None, {})[0] is None, "för få fans ger ingen bild")

# hi_karta: bara band med bild och Deezer-adress
cache = {"A": {"url": BILD}, "B": {"url": "https://exempel.se/x.jpg"}, "C": {"url": None}, "D": {"url": BILD}}
kolla(F.hi_karta({"IB": {"A": 1, "B": 1, "C": 1}}, cache) == {"A": BILD}, "hi_karta släpper bara igenom giltiga poster")

print("fokusbild:", "OK" if not fel else f"{len(fel)} fel")
sys.exit(1 if fel else 0)
