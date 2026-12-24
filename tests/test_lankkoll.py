"""Offline-test av veckokollen: inställt och fel datum upptäcks, köpvillkor och oläsbara sidor gör det inte."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "verktyg"))
import lankkoll as L

K = {"a": "Bandet", "i": "2027-03-26", "d": "26 mars 2027"}


def ld(start, status="EventScheduled", slut=""):
    return ('<script type="application/ld+json">{"@type":"Event","startDate":"%s","endDate":"%s",'
            '"eventStatus":"https://schema.org/%s"}</script>' % (start, slut, status))


class Lankkoll(unittest.TestCase):
    def test_installt(self):
        self.assertIn("inställt", L.granska("<p>Event inställt</p>", [K])[0])
        self.assertIn("inställt", L.granska(ld("2027-03-26T19:00", "EventCancelled"), [K])[0])

    def test_villkor_ar_inte_installt(self):
        self.assertEqual(L.granska("<p>Vi garanterar återbetalning vid inställda event.</p>", [K]), [])
        self.assertEqual(L.granska("<script>x='Event inställt'</script>", [K]), [])

    def test_datum(self):
        self.assertIn("2027-03-27", L.granska(ld("2027-03-27T19:00"), [K])[0])
        self.assertEqual(L.granska(ld("2027-03-26T19:00"), [K]), [])
        self.assertEqual(L.granska(ld("2027-03-25", slut="2027-03-27"), [K]), [])
        self.assertEqual(L.granska("<p>inga eventdata</p>", [K]), [])

    def test_annan_konsert_pa_sidan(self):
        self.assertEqual(L.granska(ld("2027-03-26") + ld("2027-05-01", "EventCancelled"), [K]), [])


if __name__ == "__main__":
    unittest.main()
