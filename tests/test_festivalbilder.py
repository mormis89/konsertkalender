"""Test för festivalbilder i verktyg/berika.py: festivaler med bokade band får bild på sitt största band. Inga nätanrop.
Körs: python3 tests/test_festivalbilder.py"""
import os
import sys

ROT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROT, "verktyg"))
import berika as B  # noqa: E402

fel = []


def kolla(villkor, text):
    if not villkor:
        fel.append(text)
        print("FEL:", text)


SVAR = {"stor": "https://image-cdn-fa.spotifycdn.com/image/ab67616d00001e02" + "a" * 24,
        "foto": "https://image-cdn-fa.spotifycdn.com/image/ab67616100005174" + "b" * 24, "konstig": "https://example.com/x.jpg"}


def json_svar(url):
    if "oembed" not in url:
        raise AssertionError("oväntat anrop " + url)
    return {"thumbnail_url": SVAR[url.rsplit("/", 1)[1]]}


B.hamta_json = json_svar
B.spotapi_band = lambda sid: None
B.deezer_fans = lambda db, b: 0
kolla(B.spotify_miniatyr("stor") == "https://i.scdn.co/image/ab67616d0000b273" + "a" * 24, "omslag i 640 px")
kolla(B.spotify_miniatyr("foto") == "https://i.scdn.co/image/ab6761610000e5eb" + "b" * 24, "artistbild i 640 px")
kolla(B.spotify_miniatyr("konstig") is None, "okänd bildadress används inte")
kal = {"IB": {"Har": "https://x/y"}, "SID": {"Liten": "foto", "Stor": "stor"}, "LS": {"Stor": "cirka 2 000"},
       "F": [{"n": "A", "b": ["Liten", "Stor"]}, {"n": "B", "b": ["Har", "Liten2"]}, {"n": "C", "b": []}, {"n": "D", "b": ["Okänt"]}]}
kolla(B.festivalbilder(kal, {"Liten": {"lyssnare": 10}}) == 1, "bara festivalen utan bild fylls på")
kal["LS"]["Nytt stort"], kal["SID"]["Nytt stort"] = "cirka 5 miljoner", "foto"
kal["F"][0]["b"].append("Nytt stort")
kolla(B.festivalbilder(kal, {}) == 1 and "Nytt stort" in kal["IB"], "ett större band i line-upen tar över bilden")
kolla(B.festivalbilder(kal, {}) == 0, "inget hämtas igen när största bandet har bild")
kolla(B.huvudband("Queen(ares)") == "Queen(ares)" and B.huvudband("Ghost (Tribute)") != "Ghost"
      and B.huvudband("Judas Priest (Göteborg)") == "Judas Priest", "parentes utan mellanslag hör till namnet")
kolla("Stor" in kal["IB"] and "Liten" not in kal["IB"], "bilden kommer från bandet med flest lyssnare")
print("FEL" if fel else "OK: festivalbilder")
sys.exit(bool(fel))
