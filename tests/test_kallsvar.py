"""Offline-test av riktiga källparsrar med små syntetiska, sparade svar.

Inga liveanrop, API-nycklar eller ändringar av kalenderdata. Testa också
HTTP-lagret så att en källändring inte kan dölja ett fel med ett riktigt anrop.
"""
import io
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlsplit

ROT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROT / "verktyg"))
import grund
import kallor

SVAR = json.loads((Path(__file__).parent / "fixtures/kallsvar.json").read_text(encoding="utf-8"))


def jsonsvar(data):
    return io.BytesIO(json.dumps(data).encode())


class Kallsvar(unittest.TestCase):
    def setUp(self):
        grund._NAT_VARDAR.clear()
        self.addCleanup(grund._NAT_VARDAR.clear)
        for lista in (kallor.FESTIVALER_FRAN_SPELNING, kallor.FESTIVALER_FRAN_LIVENATION):
            lista.clear()
        kallor.LN_SETT.clear()
        self.addCleanup(kallor.FESTIVALER_FRAN_SPELNING.clear)
        self.addCleanup(kallor.FESTIVALER_FRAN_LIVENATION.clear)
        self.addCleanup(kallor.LN_SETT.clear)
        # Ingen väntan i test, inga okända anrop får nå nätet.
        sov = patch.object(grund.time, "sleep")
        sov.start()
        self.addCleanup(sov.stop)
        nat = patch("urllib.request.urlopen", side_effect=AssertionError("Oväntat nätanrop"))
        self.nat = nat.start()
        self.addCleanup(nat.stop)

    @patch.dict("os.environ", BILLETTO_API_KEY="test", BILLETTO_API_SECRET="test")
    @patch("urllib.request.build_opener")
    def test_billetto_paginering(self, bygg):
        oppna = bygg.return_value.open
        for adress in ("https://annan.example/", "//annan.example/", "http://billetto.se/",
                       "https://billetto.se@annan.example/", "https://billetto.se:8443/"):
            with self.subTest(adress=adress):
                oppna.reset_mock()
                oppna.return_value = jsonsvar({"has_more": True, "next_url": adress})
                with self.assertRaises(ValueError):
                    kallor.hamta_billetto({})
                oppna.assert_called_once()

        oppna.reset_mock()
        oppna.side_effect = [
            jsonsvar({"has_more": True, "next_url": "?page=2"}), jsonsvar({}),
            jsonsvar({"has_more": True, "next_url": "https://billetto.dk/api/v3/public/events?page=2"}),
            jsonsvar({}),
        ]
        kallor.hamta_billetto({})
        self.assertEqual([anrop.args[0].full_url for anrop in oppna.call_args_list], [
            f"https://billetto.{land}/api/v3/public/events?{sida}"
            for land in ("se", "dk") for sida in ("limit=100", "page=2")
        ])

    def test_parallella_kallors_festivaler_isoleras_vid_fel(self):
        import threading
        barriar = threading.Barrier(2)
        forsok = []

        def misslyckad(_):
            kallor._kallresultat.spelning.append({"kalla_id": "fel"})
            if not getattr(kallor._kallresultat, "testat", False):
                kallor._kallresultat.testat = True
                barriar.wait(timeout=3)
            raise ValueError("fel")

        def lyckad(_):
            kallor._kallresultat.livenation.append({"kalla": "test", "kalla_id": "ratt"})
            barriar.wait(timeout=3)
            return [{"kalla": "test"}]

        # Första försöket kör parallellt med den lyckade källan.
        def samla(_):
            with patch.object(kallor, "kallor_att_hamta", return_value=[
                ("fel", misslyckad), ("lyckad", lyckad)
            ]), patch.object(kallor, "hamta_festivalsajter", return_value=([], [])), \
                    patch.object(kallor, "las", return_value={}), \
                    patch.object(kallor, "skriv", side_effect=lambda _, data: forsok.append(data)), \
                    patch.object(kallor, "spara_halsa"):
                kallor.cmd_hamta([])

        samla(None)
        self.assertEqual(forsok[0]["festivaler"], [{"kalla": "test", "kalla_id": "ratt"}])
        self.assertEqual(len(forsok[0]["fel"]), 1)

    def test_billetto_kallista_anvander_endast_se(self):
        kallor_lista = kallor.kallor_att_hamta({"livenation": []})
        billetto = [(namn, f) for namn, f in kallor_lista if namn.startswith("Billetto")]
        self.assertEqual([namn for namn, _ in billetto], ["Billetto SE"])
        with patch.object(kallor, "hamta_billetto", return_value=[]) as hamta:
            billetto[0][1]({})
            hamta.assert_called_once_with({}, ("billetto.se",))

    @patch.dict("os.environ", BILLETTO_API_KEY="test", BILLETTO_API_SECRET="test")
    @patch("urllib.request.build_opener")
    def test_billetto_se_bevarar_danska_evenemang(self, bygg):
        bygg.return_value.open.return_value = jsonsvar({"data": [{
            "id": 20, "title": "Danskt band", "startdate": "2099-01-01T20:00:00Z",
            "categorization": {"category": "music", "subcategory": "rock"},
            "location": {"country_code": "DK"},
        }]})
        evenemang = kallor.hamta_billetto({}, ("billetto.se",))
        self.assertEqual(evenemang[0]["land"], "Danmark")

    @patch.dict("os.environ", BILLETTO_API_KEY="test", BILLETTO_API_SECRET="test")
    @patch("urllib.request.build_opener")
    def test_billetto_sidgrans_ger_fel(self, bygg):
        bygg.return_value.open.side_effect = [
            jsonsvar({"data": [], "has_more": True, "next_url": "?page=2"})
            for _ in range(10)
        ]
        with self.assertRaisesRegex(RuntimeError, "sidgränsen"):
            kallor.hamta_billetto({}, ("billetto.se",))

    def test_sidgrans_for_ovriga_kallor(self):
        with patch.object(kallor, "hamta_json", return_value={
            "upcoming": [{"id": "1", "title": "Band", "startDate": 4070908800000}],
            "pagination": {"nextPageUrl": "/next?offset=10"},
        }) as hamta:
            with self.assertRaisesRegex(RuntimeError, "sidgränsen"):
                kallor.hamta_kafedeluxe({})
            self.assertEqual(hamta.call_count, 10)
        with patch.object(kallor, "hamta_json", return_value=[{}] * 100) as hamta:
            with self.assertRaisesRegex(RuntimeError, "sidgränsen"):
                kallor.hamta_allthingslive({})
            self.assertEqual(hamta.call_count, 20)

    def test_metalgigs_delfel_ger_varning(self):
        html = '<a href="/gig/a">a</a><a href="/gig/b">b</a>' + \
               '<a href="/gig/c">c</a><a href="/gig/d">d</a>'
        def gig(slug):
            if slug == "a":
                raise TimeoutError()
            return {"kalla_id": slug}
        with patch.object(kallor, "festival_hamta_text", return_value=html), \
                patch.object(kallor, "metalgigs_gig", side_effect=gig):
            kallor._kallresultat.varningar = []
            try:
                self.assertEqual(len(kallor.hamta_metalgigs({})), 3)
                self.assertIn("1 av 4", kallor._kallresultat.varningar[0])
            finally:
                del kallor._kallresultat.varningar

    def test_metalgigs_cache_omlasning_och_fallback(self):
        def startsida(titel="Band", slug="a"):
            rad = {"slug": slug, "title": titel, "startsAt": "2027-01-01",
                   "status": "scheduled", "ticketUrl": "https://example.invalid",
                   "priceMinOre": 10000, "headliners": ["Band"], "support": [],
                   "venueName": "Arena", "city": "Göteborg"}
            data = [1, "3:" + json.dumps({"gigs": [rad]})]
            return '<a href="/gig/a">gig</a><script>self.__next_f.push(' + json.dumps(data) + ')</script>'

        cache = {}
        with patch.object(kallor, "festival_hamta_text", return_value=startsida()) as start, \
                patch.object(kallor, "metalgigs_gig", return_value={"kalla_id": "a"}) as gig:
            self.assertEqual(len(kallor.hamta_metalgigs({}, cache)), 1)
            self.assertEqual(gig.call_count, 1)
            self.assertEqual(len(kallor.hamta_metalgigs({}, cache)), 1)
            self.assertEqual(gig.call_count, 1)
            start.return_value = startsida("Nytt namn")
            kallor.hamta_metalgigs({}, cache)
            self.assertEqual(gig.call_count, 2)
            cache["poster"]["a"]["datum"] = "2000-01-01"
            kallor.hamta_metalgigs({}, cache)
            self.assertEqual(gig.call_count, 3)
            start.return_value = startsida(slug="annan")
            kallor.hamta_metalgigs({}, cache)
            self.assertEqual(gig.call_count, 4)
            start.return_value = '<a href="/gig/b">gig</a>'
            kallor.hamta_metalgigs({}, cache)
            self.assertEqual(set(cache["poster"]), {"b"})

    def test_kallblockering_startar_inte_om_kallan(self):
        fel = HTTPError("https://example.test", 403, "nej", {}, None)
        with patch.object(kallor, "kallor_att_hamta", return_value=[("test", lambda r: (_ for _ in ()).throw(fel))]), \
                patch.object(kallor, "hamta_festivalsajter", return_value=([], [])), \
                patch.object(kallor, "las", return_value={}), patch.object(kallor, "skriv"), \
                patch.object(kallor, "spara_halsa"):
            kallor.cmd_hamta([])
            self.assertEqual(kallor.spara_halsa.call_args.args[2], {"test": 1})

    def test_summer_breeze_ny_och_gammal_tag(self):
        regler = grund.las(grund.REGLER)
        k = next(x for x in regler["festivalsajter"] if x["festival"] == "Summer Breeze")
        html = ('<span class="teaser__title">Band A</span>'
                '<h3 class="teaser__title">Band B</h3>'
                '<span class="annan">Inte ett band</span>')
        with patch.object(kallor, "festival_hamta_text", return_value=html) as hamta:
            self.assertEqual(kallor.festival_namn_fran_sajt(k), ["Band A", "Band B"])
            hamta.assert_called_once_with(k["url"], forsok=2, timeout=15)

    def test_festival_retry_after(self):
        error = HTTPError("https://example.test", 429, "rate", {"Retry-After": "42"}, None)
        with patch("urllib.request.urlopen", side_effect=[error, io.BytesIO(b"ok")]), \
                patch.object(kallor.time, "sleep") as paus:
            self.assertEqual(kallor.festival_hamta_text("https://example.test"), "ok")
        paus.assert_called_once_with(42)

    def test_billetto_band_och_originaltitel(self):
        post = {
            "id": 1, "title": "Horndal | Slaktkyrkan", "startdate": "2099-01-01T20:00:00Z",
            "categorization": {"category": "music", "subcategory": "rock"},
            "location": {"country_code": "SE", "location_name": "Slaktkyrkan"},
        }
        with patch.dict("os.environ", BILLETTO_API_KEY="test", BILLETTO_API_SECRET="test"), \
                patch("urllib.request.build_opener") as oppnare:
            oppnare.return_value.open.side_effect = [jsonsvar({"data": [post]}), jsonsvar({"data": []})]
            spelning, = kallor.hamta_billetto({})
        self.assertEqual(spelning["band"], ["Horndal"])
        self.assertEqual(spelning["namn"], post["title"])
        self.assertEqual(spelning["arena"], "Slaktkyrkan")

    def test_billetto_prioriterar_artister_och_bevarar_osakra_namn(self):
        artister = [{"name": " Band "}, {"name": "Support"}, {"name": "Band"}]
        self.assertEqual(kallor.billetto_band("Kväll | Scen", "Scen", artister), ["Band", "Support"])
        self.assertEqual(kallor.billetto_band("A + support: B – SCEN", "Scen", []), ["A", "B"])
        for titel in ("A & B", "A | B", "A - Tribute", "A+B", "A | Scenen", "Scen"):
            with self.subTest(titel=titel):
                self.assertEqual(kallor.billetto_band(titel, "Scen", [{"name": " "}]), [titel])

    def test_spelning_paginering_dubblett_festival(self):
        def svar(req, **_):
            url = urlsplit(req.full_url)
            self.assertEqual((url.netloc, url.path), ("www.spelning.se", "/api/events"))
            q = parse_qs(url.query)
            self.assertIn(q["genre"][0], ("rock", "metal"))
            if q["offset"] == ["0"]:
                return jsonsvar(SVAR["spelning"])
            self.assertEqual(q["offset"], ["100"])
            # Samma konsert från nästa sida och från ännu en genre.
            return jsonsvar({"events": SVAR["spelning"]["events"][:1], "hasMore": False})
        self.nat.side_effect = svar
        ut = kallor.hamta_spelning({"spelning_genrer": ["rock", "metal"]})
        self.assertEqual(self.nat.call_count, 4)
        self.assertEqual(len(ut), 1)
        self.assertEqual(ut[0]["band"], ["Exempelband", "Support"])
        self.assertEqual(ut[0]["stad"], "Göteborg")
        self.assertEqual(ut[0]["pris"], "300 SEK")
        self.assertEqual(ut[0]["spotify"], {"Exempelband": "test-id"})
        self.assertEqual(len(kallor.FESTIVALER_FRAN_SPELNING), 1)
        fest = kallor.FESTIVALER_FRAN_SPELNING[0]
        self.assertEqual(fest["slut"], "2099-07-03")
        self.assertEqual(fest["band"], ["Exempelband", "Support"])

    def test_livenation_bara_festivaler(self):
        def svar(req, **_):
            url = urlsplit(req.full_url)
            self.assertEqual((url.netloc, url.path), ("www.livenation.nl", "/__api/search/events"))
            sida = parse_qs(url.query)["page"]
            if sida == ["1"]:
                return jsonsvar(SVAR["livenation"])
            self.assertEqual(sida, ["2"])
            return jsonsvar({"documents": [], "total": 21})
        self.nat.side_effect = svar
        sajt = {"domän": "livenation.nl", "culture": "nl-nl", "genre": "rock", "bara_festivaler": True}
        self.assertEqual(kallor.hamta_livenation_sajt(sajt), [])
        self.assertEqual(self.nat.call_count, 2)
        self.assertEqual(kallor.LN_SETT["livenation.nl"], 2)
        self.assertEqual(len(kallor.FESTIVALER_FRAN_LIVENATION), 1)
        fest = kallor.FESTIVALER_FRAN_LIVENATION[0]
        self.assertEqual(fest["land"], "Nederländerna")
        self.assertEqual(len(fest["band"]), 5)

    def test_metalgigs_jsonld_och_installd(self):
        j = dict(SVAR["metalgigs"])
        for installd in (False, True):
            with self.subTest(installd=installd):
                j["eventStatus"] = "https://schema.org/EventCancelled" if installd else "https://schema.org/EventScheduled"
                html = '<script type="application/ld+json">' + json.dumps(j) + "</script>"
                with patch.object(kallor, "festival_hamta_text", return_value=html) as hamta:
                    ev = kallor.metalgigs_gig("testspelning")
                hamta.assert_called_once_with("https://metalgigs.se/gig/testspelning")
                if installd:
                    self.assertIsNone(ev)
                else:
                    self.assertEqual(ev["band"], ["Testband", "Support"])
                    self.assertEqual(ev["stad"], "Göteborg")
                    self.assertEqual(ev["biljett"], "https://example.invalid/biljetter")
                    self.assertEqual(ev["status"], "Till salu")

    def test_429_omforsok(self):
        url = "https://example.invalid/test"
        self.nat.side_effect = [HTTPError(url, 429, "Too Many Requests", {"Retry-After": "35"}, None), jsonsvar({"ok": True})]
        with patch.object(grund.time, "sleep") as sov:
            self.assertEqual(grund.hamta_json(url), {"ok": True})
        sov.assert_called_once_with(35)
        self.assertEqual(self.nat.call_count, 2)

    def test_spelning_sidfel_far_inte_ge_delresultat(self):
        url = "https://www.spelning.se/api/events"
        self.nat.side_effect = [jsonsvar(SVAR["spelning"])] + [
            HTTPError(url, 503, "Service Unavailable", {}, None) for _ in range(4)
        ]
        with patch.object(grund.time, "sleep"):
            with self.assertRaises(RuntimeError):
                kallor.hamta_spelning({"spelning_genrer": ["metal"]})
        self.assertEqual(self.nat.call_count, 5)


class TicksterDump(unittest.TestCase):
    """Lagerstatus, okända band via taggar och status i båda riktningarna."""
    REGLER = {"mjuka_genre_ord": ["folk"]}

    def hamta(self, events):
        dump = {"events": events, "venues": [{"id": 1, "country": "SE", "city": "Lund", "name": "Mejeriet"}]}
        with patch.dict("os.environ", {"TICKSTER_API_KEY": "x"}), \
                patch.object(kallor, "_hamta_tickster", side_effect=[{"uri": "https://dump"}, dump]):
            return kallor.hamta_tickster_api(self.REGLER, {"C": [{"a": "Saga"}]})

    @staticmethod
    def ev(kod, lager=("InStock",), **extra):
        return {"id": kod, "name": "Kväll", "start": "2099-01-01T19:00:00Z", "venueId": 1,
                "shopUri": f"https://secure.tickster.com/{kod}",
                "goods": [{"type": "ticket", "stockStatus": x, "price": {"includingVat": "200", "currency": "SEK"}} for x in lager], **extra}

    def test_lagerstatus(self):
        for lager, svar in ((("SoldOut", "InStock"), "Till salu"), (("SoldOut", "FewLeft"), "Få biljetter kvar"),
                            (("SoldOut", "Undefined"), "Slutsålt"), (("Undefined",), "Okänd"), ((), "Okänd")):
            self.assertEqual(kallor.tickster_lagerstatus(self.ev("a", lager)), svar)

    def test_taggar(self):
        g = kallor.tickster_genrer
        self.assertEqual(g(["#Heavymetal", "Pop"], self.REGLER), ["heavymetal", "pop"])
        self.assertEqual(g(["Hårdrock"], self.REGLER), ["hard rock"])
        self.assertEqual(g(["rockfickan", "encore", "pop"], self.REGLER), [])

    def test_okanda_och_kanda(self):
        ut = self.hamta([
            self.ev("aaaaaaaaaa1", name="Nytt Band live", spotifyArtists=[{"name": "Nytt Band", "id": "sid"}], performers=["Saga"], tags=["Metal"]),
            self.ev("aaaaaaaaaa2", ("SoldOut",), performers=["SAGA"]),
            self.ev("aaaaaaaaaa3", performers=["Popband"], tags=["pop"]),
            self.ev("aaaaaaaaaa4", performers=["Fritext"], tags=["rock"]),
            self.ev("aaaaaaaaaa6", name="Sommarfestivalen", spotifyArtists=[{"name": "Elektronisk", "id": "e"}], tags=["rock"]),
            self.ev("aaaaaaaaaa5", name="Del", spotifyArtists=[{"name": "Del", "id": "d"}], tags=["rock"], childEvents=[{"id": "x"}])])
        self.assertEqual([(e["band"], e["status"]) for e in ut], [(["Nytt Band"], "Till salu"), (["Saga"], "Slutsålt")])
        self.assertEqual(ut[0]["spotify"], {"Nytt Band": "sid"})
        self.assertEqual(kallor.TICKSTER_STATUS["aaaaaaaaaa2"], "Slutsålt")

    def test_status_galler_bada_riktningar_utan_webbanrop(self):
        import berika
        lank = "https://secure.tickster.com/aaaaaaaaaa"
        kal = {"C": [{"a": "A", "i": "2099-01-01", "u": lank + "1"}, {"a": "B", "i": "2099-01-01", "u": lank + "2"}],
               "TS": {"A|2099-01-01": "Slutsålt"}, "CP": {}}
        k = {"evenemang": [], "tickster_status": {"aaaaaaaaaa1": "Till salu", "aaaaaaaaaa2": "Slutsålt"}}
        with patch.object(berika, "las", side_effect=[kal, k, {}]), patch.object(berika, "skriv"), \
                patch.object(berika, "tickster_status") as webb:
            berika.cmd_status([])
        webb.assert_not_called()
        self.assertEqual(kal["TS"], {"B|2099-01-01": "Slutsålt"})


class GlesHamtning(unittest.TestCase):
    def test_var_dag(self):
        import datetime as dt
        r = {"livenation": [{"domän": "livenation.co.uk", "var_dag": 7}, {"domän": "livenation.se"}]}
        for dagar, med in ((1, False), (6, False), (7, True), (30, True)):
            ok = (dt.datetime.now() - dt.timedelta(days=dagar)).isoformat(timespec="minutes")
            with patch.object(kallor, "las", return_value=[{"senast_ok": {"Live Nation UK": ok}}]):
                namn = [n for n, _ in kallor.kallor_att_hamta(r)]
            self.assertEqual("Live Nation UK" in namn, med)
            self.assertIn("Live Nation SE", namn)
        with patch.object(kallor, "las", return_value=[]):
            self.assertIn("Live Nation UK", [n for n, _ in kallor.kallor_att_hamta(r)])

    def test_stor_lineup_ar_festival(self):
        band = [f"Band {i}" for i in range(12)]
        self.assertTrue(kallor.ar_livenation_festival("Tons of Rock 2027", band))
        self.assertFalse(kallor.ar_livenation_festival("Turné", band[:4]))


class Biljettlank(unittest.TestCase):
    """spelning.se: länken ska vara sidans egen, aldrig den från tipsen om andra konserter."""
    TIPS = '{ticketUrl:"https://www.ticketmaster.se/event/annat-band/222"}'

    def test_egen_lank(self):
        html = '{ticketUrl:"https://secure.tickster.com/abc?utm_source=x&lang=sv"},' + self.TIPS
        self.assertEqual(kallor._huvudbiljett(html), "https://secure.tickster.com/abc?lang=sv")

    def test_lank_som_variabel(self):
        html = '(function(a,b,c){return {x:b,ticketUrl:c,y:[' + self.TIPS + ']}}("Ett, \\"två\\" (tre)",null,"https://billetto.se/e/bandet-1?utm_source=x"))'
        self.assertEqual(kallor._huvudbiljett(html), "https://billetto.se/e/bandet-1")

    def test_saknad_lank_ger_inte_tipsets(self):
        self.assertIsNone(kallor._huvudbiljett("(function(a){return {ticketUrl:a,y:[" + self.TIPS + "]}}(null))"))
        self.assertIsNone(kallor._huvudbiljett("{ticketUrl:null}," + self.TIPS))


if __name__ == "__main__":
    unittest.main()
