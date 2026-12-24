"""Kontrollerar att delningen av SpotAPI-hämtningen täcker allt utan överlapp och att ihopslagningen ger
samma resultat som en enda körning. Körs: python3 tests/test_spotapi_delning.py (inga nätanrop)."""
import asyncio, importlib, json, os, subprocess, sys, tempfile

HAR = os.path.dirname(os.path.abspath(__file__))
VERKTYG = os.path.join(os.path.dirname(HAR), "verktyg")
sys.path.insert(0, VERKTYG)


def kor(del_):
    os.environ["SPOTAPI_DEL"] = del_
    sys.modules.pop("spotapi_hamta", None)
    sys.argv = ["x", "/dev/null"]
    S = importlib.import_module("spotapi_hamta")
    kal = {"C": [{"a": f"Band{i}", "i": "2999-01-01"} for i in range(23)],
           "SID": {f"Band{i}": f"id{i}" for i in range(23)}, "IB": {}, "IMG": {}, "F": []}
    kal["F"] = [{"n": f"Fest{i}", "i": "2999-01-01"} for i in range(7)]

    async def hamta(kl, sid):
        return {"namn": sid, "lyssnare": 1}
    S.band_data = hamta
    async def inget():
        return None
    S.asyncio.sleep = lambda *_: inget()
    ut = {}
    asyncio.run(S.hamta_band(object(), kal, {}, ut))
    ut["spellistor"] = {f["n"]: [] for f in S.min_del(kal["F"])}
    ut["datum"] = "2999-01-01"
    return ut


hel = kor("0/1")
delar = [kor(f"{i}/4") for i in range(4)]
ider = [set(d["band"]) for d in delar]
assert set().union(*ider) == set(hel["band"]) and sum(len(i) for i in ider) == len(hel["band"]), "täckning/överlapp"
assert sum(len(d["spellistor"]) for d in delar) == 7

import spotapi_ihop
ihop = spotapi_ihop.ihop(delar)
assert ihop["band"] == hel["band"]
assert ihop["statistik"]["band_efterfragade"] == 23 and ihop["statistik"]["nya"] == 23
# en del saknas: resten används, och utan några delar blir filen "tom" (reservkällor)
delvis = spotapi_ihop.ihop([delar[0], None, delar[2], {"fel": "x"}])
assert delvis["statistik"]["delar_giltiga"] == 2 and "band" in delvis
assert "band" not in spotapi_ihop.ihop([None, {"fel": "x"}])
print("OK")

# spellistor: bara festivaler vars lista är gammal (eller saknas) söks om, äldst först, högst MAX_SPELLISTOR
import datetime as _dt
sys.modules.pop("spotapi_hamta", None)
os.environ["SPOTAPI_DEL"] = "0/1"
S2 = importlib.import_module("spotapi_hamta")
_i = S2.K.IDAG
_d = lambda n: (_i - _dt.timedelta(days=n)).isoformat()
_kal = {"F": [{"n": "Ny"}, {"n": "Farsk"}, {"n": "Gammal"}, {"n": "Aldst"}],
        "SP": {"Farsk": {"kollad": _d(1)}, "Gammal": {"kollad": _d(10)}, "Aldst": {"kollad": _d(20)}}}
assert [f["n"] for f in S2.att_soka_spellistor(_kal)] == ["Ny", "Aldst", "Gammal"]
# Fler än som ryms: de turas om, så att festivaler utan träff inte tar platserna varje dag.
_kal = {"F": [{"n": f"F{i:02}"} for i in range(43)], "SP": {}}
_sokta = set()
for _n in range(3):
    S2.K.IDAG = _i + _dt.timedelta(days=_n)
    _dagens = S2.att_soka_spellistor(_kal)
    assert len(_dagens) == S2.MAX_SPELLISTOR and _dagens == S2.att_soka_spellistor(_kal)
    _sokta |= {f["n"] for f in _dagens}
S2.K.IDAG = _i
assert len(_sokta) == 43
print("OK spellistor")

# band som SpotAPI inte kan läsa ("invalid artist"): noteras, hoppas över i 60 dagar och sparas av konsert.py
import asyncio as _aio
_ig = _d(10)
S2.OGILTIGA = {S2.K.norm("Gammalt Fel")}
_kal2 = {"C": [{"a": a, "i": "2999-01-01"} for a in ("Bra", "Gammalt Fel", "Nytt Fel")],
         "SID": {"Bra": "i1", "Gammalt Fel": "i2", "Nytt Fel": "i3"}, "IB": {}, "IMG": {}, "F": []}
_anrop = []
async def _bd(kl, sid):
    _anrop.append(sid)
    if sid == "i3":
        raise ValueError("invalid artist")
    return {"namn": sid, "lyssnare": 1}
S2.band_data = _bd
_ut = {}
_aio.run(S2.hamta_band(object(), _kal2, {}, _ut))
assert sorted(_anrop) == ["i1", "i3"] and _ut["ogiltiga"] == ["Nytt Fel"], (_anrop, _ut.get("ogiltiga"))
assert spotapi_ihop.ihop([{"band": {}, "ogiltiga": ["A"]}, {"band": {}, "ogiltiga": ["B", "A"]}])["ogiltiga"] == ["A", "B"]
print("OK ogiltiga")

# Kandidatlistan tas fram en gång, för alla fyra delarna. Artefaktens underlag
# måste stämma; utebliven, skadad eller gammal artefakt får aldrig tappa band.
from unittest.mock import patch
from pathlib import Path

with tempfile.TemporaryDirectory() as tmp:
    rot = Path(tmp)
    namn = ("KAL", "BAND", "KALLOR", "REGLER", "HOPPADE", "FAVORITER")
    underlagsfiler = {}
    for k in namn:
        fil = rot / k
        fil.write_text(k, encoding="utf-8")
        underlagsfiler[k] = str(fil)
    kandidatfil = rot / "spotapi-kandidater.json"
    alla = {f"Kandidat{i:02}" for i in range(23)}
    with patch.multiple(S2.K, **underlagsfiler), patch.object(S2, "KANDIDATFIL", str(kandidatfil)), \
            patch.object(S2.K, "cmd_rapport", return_value=alla) as rapport:
        S2.forbered_kandidater()
        assert rapport.call_count == 1
        delband = []
        for delnr in range(4):
            with patch.object(S2, "DEL_NR", delnr), patch.object(S2, "DEL_ANTAL", 4):
                delband.append(set(S2.min_del(S2.kandidatlista())))
        assert set().union(*delband) == alla
        assert sum(len(del_) for del_ in delband) == len(alla)
        assert rapport.call_count == 1, "Ingen av delarna ska beräkna listan igen"
        sparad = json.loads(kandidatfil.read_text(encoding="utf-8"))
        # Rätt underlag, tom lista är också ett giltigt resultat.
        S2.K.skriv(str(kandidatfil), {**sparad, "band": []})
        assert S2.kandidatlista() == [] and rapport.call_count == 1
        # Bytt källfil, osorterade/dubbla namn, fel version, fel datum och trasig JSON.
        for fel in (
                {**sparad, "underlag": {**sparad["underlag"], "datum": "1900-01-01"}},
                {**sparad, "band": ["B", "A"]},
                {**sparad, "band": ["A", "A"]},
                {**sparad, "version": 2}):
            S2.K.skriv(str(kandidatfil), fel)
            assert S2.kandidatlista() == sorted(alla)
        kandidatfil.write_text("{", encoding="utf-8")
        assert S2.kandidatlista() == sorted(alla)
        S2.K.skriv(str(kandidatfil), sparad)
        Path(underlagsfiler["KALLOR"]).write_text("ändrat", encoding="utf-8")
        assert S2.kandidatlista() == sorted(alla)
        kandidatfil.unlink()
        assert S2.kandidatlista() == sorted(alla)
        assert rapport.call_count == 8
print("OK gemensam kandidatlista och säker reserv")
