"""Test för verktyg/festivalband.py: rätt artist bland namnar, hellre okänt än fel. Inga nätanrop.
Körs: python3 tests/test_festivalband.py"""
import os
import sys

ROT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROT, "verktyg"))
import festivalband as F  # noqa: E402

fel = []


def kolla(villkor, text):
    if not villkor:
        fel.append(text)
        print("FEL:", text)


def art(i, taggar=(), land=None, namn="Dare", **k):
    return dict({"id": i, "name": namn, "country": land, "tags": [{"name": n, "count": c} for n, c in taggar]}, **k)


def ej():
    raise AssertionError("Metal Archives ska inte behövas")


def valj(artister, ma=ej, lander=("SE",), namn="Dare"):
    a, status = F.valj_artist(namn, artister, set(lander), ma)
    return a and a["id"], status


METAL, POP = [("death metal", 6)], [("pop", 6)]
kolla(valj([art("a", METAL)]) == ("a", "ok"), "ensam med tydliga rocktaggar")
kolla(valj([art("a", METAL, namn="Dare Devil")]) == (None, "ingen"), "delvis namnlikhet räcker inte")
kolla(valj([art("a", METAL), art("b", [("rock", 5)])]) == (None, "tvetydig"), "två jämnstora rockband")
kolla(valj([art("b", [("rock", 1)]), art("a", METAL, "DE")], lambda: [("Dare", "Death", "Germany")]) == ("a", "ok"), "klart mest känd av två rockband")
kolla(valj([art("a", METAL), art("b", POP)]) == ("a", "ok"), "rockbandet före popartisten")
kolla(valj([art("a", [("metal", 4)]), art("b", [("pop", 40)])]) == (None, "tvetydig"), "mycket mer känd popartist")
kolla(valj([art("a", land="SE")], lambda: []) == ("a", "ok"), "otaggat band från festivalens land")
kolla(valj([art("a", land="US")], lambda: []) == (None, "tvetydig"), "otaggat band från annat land")
kolla(valj([art("a", land="US")], lambda: [("Dare", "Metal", "United States")]) == ("a", "ok"), "Metal Archives bekräftar")
kolla(valj([art("a", land="SE")], lambda: [("Dare", "Metal", "Poland")]) == (None, "tvetydig"), "Metal Archives säger annat land")
kolla(valj([art("a", land="SE"), art("b", land="SE")]) == (None, "tvetydig"), "två otaggade")
kolla(valj([art("a", land="SE")], lambda: None) == (None, "natfel"), "nätfel sparas inte som okänt")
kolla(valj([art("a", METAL, namn="Dare UK", aliases=[{"name": "Dare"}])]) == ("a", "ok"), "entydigt alias")

kolla(valj([art("b", [("emo", 35)], namn="Bones"), art("a", [("punk", 3)], namn="The Bones")], namn="The Bones") == ("a", "ok"),
      '"The" skiljer när båda finns')
kolla(valj([art("a", METAL, namn="Trojan")], namn="Tröjan")[0] is None, "accenten i line-upen måste finnas")
kolla(valj([art("a", METAL, namn="Bæst")], namn="Baest") == ("a", "ok"), "line-upen får sakna accent")
kolla(valj([art("b", land="DK", namn="Bæst"), art("a", METAL, namn="Baest")], namn="Bæst")[0] is None, "mer känt band med nästan samma namn")
kolla(valj([art("b", [("rock", 9)], namn="The Heat"), art("a", [("hard rock", 2)], "SE", namn="H.E.A.T")], namn="H.E.A.T") == ("a", "ok"),
      "punkter skiljer när båda finns")
kolla(valj([art("a", [("post-metal", 10)], "US"), art("b", [("heavy metal", 2)], "US")],
           lambda: [("Dare", "Heavy", "United States"), ("Dare", "Post", "United States")]) == (None, "tvetydig"),
      "två metalband från samma land")
kolla(valj([art("a", [("punk", 3)], "SE"), art("b", [("gothic metal", 2)], "FI")]) == ("a", "ok"), "enda från festivalens land")

kolla(valj([art("a", namn="Gonadectomy")], lambda: [], namn="Gonadectomy") == ("a", "ok"), "särpräglat namn som bara en artist har")
kolla(valj([art("a", namn="Vypera")], lambda: [], namn="Vypera") == (None, "tvetydig"), "kort namn utan uppgifter")
kolla(F.behover_identitet({"mbid": "x", "fest": {"ts": "2999-01-01", "status": "tvetydig"}}), "handrättat band prövas direkt")

kolla(F.soknamn("John Garcia (Kyuss, Unida)") == "John Garcia", "parentes")
kolla(F.soknamn("Slash ft. Myles Kennedy & The Conspirators") == "Slash", "gäst")
kolla(F.soknamn("Leftöver Crack") == "Leftöver Crack", "vanligt namn orört")

sidor = {"1" * 22: ("Annan", 900000), "2" * 22: ("Dare", 1000), "3" * 22: ("DARE", 5000), "4" * 22: None}
F.spotify_sida = sidor.get
kolla(F.valj_spotify(list(sidor), "Dare", art("a")) == ("3" * 22, 5000), "sidans namn måste stämma, störst siffra")
kolla(F.valj_spotify(["1" * 22], "Dare", art("a")) == (None, None), "fel namn på Spotify ger inget")

# Hela omgången: säkert band får allt, tvetydigt band får inget, konsertband rörs inte, inga nya fält i kalendern
SVAR = {"Dare": [art("m1", METAL, "SE")], "Demon": [art("m2", METAL, namn="Demon"), art("m3", METAL, namn="Demon")]}


def mb(url):
    if "query=" in url:
        return {"artists": next((v for n, v in SVAR.items() if n in url), [])}
    return dict(SVAR["Dare"][0], genres=[], relations=[
        {"url": {"resource": "https://open.spotify.com/artist/" + "2" * 22}}])


F.musicbrainz = mb
F.ma_rader = lambda n: []
F.genre_och_reserv = lambda kal, db, band: kal["GN"].update({b: "Death metal" for b in band})
kal = {"C": [{"a": "Ghost", "i": "2099-01-01"}], "F": [{"n": "X", "co": "Sverige", "b": ["Ghost", "Dare", "Demon"]}],
       "SID": {}, "GN": {}, "LS": {}, "RA": {}}
db, st = {}, F.ny_statistik()
lander = F.festivalband(kal)
kolla(lander == {"Dare": {"SE"}, "Demon": {"SE"}}, "bara rena festivalband")
F.omgang(kal, db, list(lander), lander, st)
kolla(kal["SID"] == {"Dare": "2" * 22} and kal["LS"] == {"Dare": "cirka 1 000"}, "ID och lyssnare")
kolla(kal["GN"] == {"Dare": "Death metal"}, "genre bara för säkert band")
kolla(kal["RA"] == {}, "inga liknande artister för festivalband")
kolla(db["Demon"]["fest"]["status"] == "tvetydig" and "mbid" not in db["Demon"], "tvetydigt sparas som okänt")
kolla([b for b in lander if F.behover_identitet(db[b])] == [], "återupptagning: inget hämtas två gånger")


db3 = {}
F.omgang(kal, db3, ["Demon"], lander, F.ny_statistik(), klart_till=0)
kolla(db3 == {}, "tidsgränsen stoppar nya uppslag")


def nere(*_):
    raise OSError("nere")


F.musicbrainz = nere
db2 = {}
F.omgang(kal, db2, ["Demon"], lander, F.ny_statistik())
kolla("fest" not in db2["Demon"], "nätfel lämnar bandet i kön")
db["Dare"].update(hamtad="2020-01-01")
F.spotify_sida = nere
F.fornya_lyssnare(kal, db, lander, 10, float("inf"))
kolla(kal["LS"]["Dare"] == "cirka 1 000", "gammal siffra behålls vid nätfel")


# Löpande förnyelse: SpotAPI-jobben får de äldsta, deras svar används utan egna anrop
kolla(F.spotapi_ko(kal, db) == {"Dare": "2" * 22}, "gammal siffra köas till SpotAPI-jobben, okänt band gör det inte")
F.spotapi_band = lambda sid: {"lyssnare": 7000} if sid == "2" * 22 else None
F.fornya_lyssnare(kal, db, lander, 10, float("inf"))
kolla(kal["LS"]["Dare"] == "cirka 7 000" and db["Dare"]["kalla"] == "spotapi", "siffran från SpotAPI används")
kolla(F.spotapi_ko(kal, db) == {}, "färsk siffra köas inte")

print("FEL" if fel else "OK: festivalband")
sys.exit(bool(fel))
