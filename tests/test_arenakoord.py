"""Offline-test av arenakoordinater: omprövning av null, Photon-reserv och handrättade platser."""
import datetime as dt, json, os, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "verktyg"))
import kallor as K

tmp = tempfile.mkdtemp()
K.KAL = os.path.join(tmp, "kalender.json")
K.ARENAKOORD = os.path.join(tmp, "ak.json")
K.ARENAFORSOK = os.path.join(tmp, "fk.json")
K.time.sleep = lambda s: None
idag = K.IDAG
cal = {"C": [{"v": "Ny", "c": "Stockholm", "co": "Sverige"}, {"v": "Gammal", "c": "Stockholm", "co": "Sverige"},
             {"v": "Ratt", "c": "Stockholm", "co": "Sverige"}, {"v": "Nyligen", "c": "Stockholm", "co": "Sverige"}],
       "CO": {"Stockholm": [59.33, 18.07]}, "F": [{"n": "Fest"}], "FC": {},
       "VP": {"Gammal|Stockholm": None, "Ratt|Stockholm": None, "Nyligen|Stockholm": None}}
json.dump(cal, open(K.KAL, "w"))
json.dump({"arenor": {"Ratt|Stockholm": [59.3, 18.1]}, "festivaler": {"Fest": [60, 15]}}, open(K.ARENAKOORD, "w"))
json.dump({"Nyligen|Stockholm": idag.isoformat()}, open(K.ARENAFORSOK, "w"))
anrop = []
def pos(arena, stad, kod, mitt):
    anrop.append(arena)
    return [59.34, 18.06] if arena == "Gammal" else None
K._arena_pos = pos
k = K.las(K.KAL)
K.geokoda_arenor(k)
assert sorted(anrop) == ["Gammal", "Ny"], anrop  # Ratt är handrättad, Nyligen prövades nyss
vp = K.las(K.KAL)["VP"]
assert vp["Gammal|Stockholm"] == [59.34, 18.06] and vp["Ny|Stockholm"] is None
fk = json.load(open(K.ARENAFORSOK))
assert "Gammal|Stockholm" not in fk and fk["Ny|Stockholm"] == idag.isoformat()
K.tillampa_rattningar(k)
assert k["VP"]["Ratt|Stockholm"] == [59.3, 18.1] and k["FC"]["Fest"] == [[60, 15]]
# Photon-reserv: 40 km-kontrollen
K.hamta_json = lambda u, forsok=1: {"features": [{"geometry": {"coordinates": [18.1, 59.4]}}, {"geometry": {"coordinates": [10, 50]}}]}
assert K._photon("X", "Stockholm", [59.33, 18.07]) == [59.4, 18.1]
K.hamta_json = lambda u, forsok=1: {"features": [{"geometry": {"coordinates": [10, 50]}}]}
assert K._photon("X", "Stockholm", [59.33, 18.07]) is None
print("OK")
