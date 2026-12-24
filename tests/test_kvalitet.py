"""Offline-test av identitet, databevarande och verifierade rättningar."""
import copy
import os
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../verktyg"))
import kvalitet as K  # noqa: E402


def rad(artist="Band", datum="2027-01-01", ort="Malmö", arena="A", url="https://secure.tickster.com/abcdef123456", **extra):
    return {"a": artist, "i": datum, "c": ort, "v": arena, "u": url, "co": "Sverige", "ad": "2026-12-19", **extra}


class Kvalitet(unittest.TestCase):
    def setUp(self):
        p = patch.object(K, "fixregister", return_value=[])
        p.start()
        self.addCleanup(p.stop)

    def test_event_id(self):
        self.assertTrue(K.samma_event("https://secure.tickster.com/sv/abcdef123456/products",
                                     "https://www.tickster.com/se/sv/events/abcdef123456/2027-01-01/band"))
        self.assertTrue(K.samma_event("https://www.ticketmaster.dk/event/band/123?language=da",
                                     "https://www.ticketmaster.dk/event/123"))
        self.assertTrue(K.samma_event("https://tickets.nortic.se/ticket/event/123",
                                     "https://nortic.se/ticket/event/123"))
        self.assertFalse(K.samma_event("https://www.ticketmaster.dk/artist/123",
                                       "https://www.ticketmaster.dk/artist/123"))
        self.assertFalse(K.samma_event("https://tickets.nortic.se/ticket/show/123",
                                       "https://nortic.se/ticket/event/123"))
        self.assertFalse(K.samma_event("https://evil.invalid/event/123", "https://evil.invalid/event/123"))
        self.assertFalse(K.samma_event("https://www.ticketmaster.se/event/123", "https://www.ticketmaster.dk/event/123"))

    def test_bevara_separata(self):
        a = rad()
        rader = [a, rad(datum="2027-01-02"), rad(ort="Lund"), rad(co="Danmark"),
                 rad(artist="Annat band"), rad(url="https://secure.tickster.com/abcdef123457")]
        k = {"C": rader, "VP": {}, "CO": {}}
        self.assertEqual(K.rensa_kalender(k), 0)
        self.assertCountEqual([tuple(sorted(r.items())) for r in rader],
                              [tuple(sorted(r.items())) for r in k["C"]])

    def test_stadsalias(self):
        a = rad(ort="Göteborg", arena="Partille Arena")
        b = rad(ort="Partille", arena="Partille Arena", s="Support", ad="2026-12-16")
        k = {"C": [a, b], "VP": {}, "CO": {}}
        self.assertEqual(K.rensa_kalender(k), 1)
        self.assertEqual(k["C"][0]["s"], "Support")
        self.assertEqual(k["C"][0]["ad"], "2026-12-16")
        fore = copy.deepcopy(k)
        self.assertEqual(K.rensa_kalender(k), 0)
        self.assertEqual(k, fore)

    def test_verifierad_fix_och_ny_dubblett(self):
        a = rad(arena="A")
        b = rad(arena="B", url="https://www.ticketmaster.se/event/987")
        f = {"rader": [K._radnyckel(a), K._radnyckel(b)],
             "satt": {"v": "C", "u": b["u"]}}
        k = {"C": [a, b], "VP": {}, "CO": {}}
        with patch.object(K, "fixregister", return_value=[f]):
            self.assertEqual(K.rensa_kalender(k), 1)
            k["C"].append(rad(arena="D", url=b["u"], s="Ny Support"))
            self.assertEqual(K.rensa_kalender(k), 1)
            self.assertEqual(k["C"][0]["s"], "Ny Support")

    def test_support_med_egen_rad(self):
        huvud = rad(arena="Hamnplan", s="Support, Tredje")
        sup = {**rad(arena="Hamnplan"), "a": "Support"}
        k = {"C": [sup, huvud], "VP": {}, "CO": {}}
        self.assertEqual(K.rensa_kalender(k), 1)
        self.assertEqual(k["C"][0]["a"], huvud["a"])
        # Annan biljett, eller två huvudband som anger varandra: båda raderna finns kvar.
        annan = {**sup, "u": "https://www.ticketmaster.se/event/987"}
        k = {"C": [annan, huvud], "VP": {}, "CO": {}}
        self.assertEqual(K.rensa_kalender(k), 0)
        k = {"C": [{**sup, "s": huvud["a"]}, huvud], "VP": {}, "CO": {}}
        self.assertEqual(K.rensa_kalender(k), 0)

    def test_kartcache(self):
        k = {"C": [rad(arena="Saluhallen")], "CO": {},
             "VP": {"Saluhallen|Malmö": [55.7017, 13.1946], "Slagthuset|Malmö": [55.6112, 13.0019],
                    "Saluhallen|Lund": [55.7017, 13.1946]}}
        K.rensa_kalender(k)
        self.assertEqual(k["VP"][K.SALUHALLEN + "|Malmö"], [55.6112, 13.0019])
        self.assertEqual(k["VP"]["Saluhallen|Lund"], [55.7017, 13.1946])

    def test_salsuffix_slas_ihop(self):
        k = {"C": [rad(ort="Köpenhamn", arena="Pumpehuset", url="https://example.com/a"),
                   rad(ort="Köpenhamn", arena="Pumpehuset - Kransalen", url="https://example.com/b", s="Support")],
             "CO": {}, "VP": {}}
        self.assertEqual(K.rensa_kalender(k), 1)
        self.assertEqual(k["C"][0]["v"], "Pumpehuset - Kransalen")
        self.assertEqual(k["C"][0]["s"], "Support")

    def test_salsuffix_olika_event_eller_datum_slas_inte_ihop(self):
        a = rad(ort="Köpenhamn", arena="Pumpehuset", url="https://secure.tickster.com/abcdef123456")
        b = rad(ort="Köpenhamn", arena="Pumpehuset - Kransalen", url="https://secure.tickster.com/zzzzzz999999")
        k = {"C": [a, b], "CO": {}, "VP": {}}
        self.assertEqual(K.rensa_kalender(k), 0)  # två shows enligt källan
        k = {"C": [a, rad(ort="Köpenhamn", arena="Pumpehuset - Kransalen", datum="2027-01-02", url="https://example.com/c")],
             "CO": {}, "VP": {}}
        self.assertEqual(K.rensa_kalender(k), 0)
        k = {"C": [rad(arena="Stage - A", url="https://example.com/a"), rad(arena="Stage - B", url="https://example.com/b")],
             "CO": {}, "VP": {}}
        self.assertEqual(K.rensa_kalender(k), 0)  # två olika salar utan suffix på någon

    def test_fixalias_bara_for_rattade_konserter_i_kalendern(self):
        f = {"rader": [["Band", "2027-01-01", "Malmö", "Stora Scen", "https://example.com/a"]], "satt": {"v": "A"}}
        kalla = dict(zip(("a", "i", "c", "v", "u"), f["rader"][0]))
        with patch.object(K, "fixregister", return_value=[f]):
            self.assertEqual(K.fixalias([{**kalla, "v": "A", "co": "Sverige"}]), [{**kalla, "co": "Sverige"}])
            self.assertEqual(K.fixalias([{**kalla, "v": "B", "co": "Sverige"}]), [])


if __name__ == "__main__":
    unittest.main()
