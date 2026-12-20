"""Offlinekontroller för deduplicerad Tickster-status."""
import copy
import os
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "verktyg"))
import berika
from kallor import tickster_kod


class BiljettstatusTest(unittest.TestCase):
    def test_samma_evenemang_olika_lankar(self):
        code = "abcdefghij12"
        andra = "zyxwvutsrq12"
        c = [
            {"a": "A", "i": "2027-01-01", "u": f"https://secure.tickster.com/{code}"},
            {"a": "B", "i": "2027-01-02", "u": f"https://www.tickster.com/sv/{code}/products?x=1"},
            {"a": "C", "i": "2027-01-03", "u": f"https://secure.tickster.com/{andra}"},
            {"a": "D", "i": "2027-01-04", "u": f"https://secure.tickster.com/{code}"},
            {"a": "E", "i": "2027-01-05", "u": "https://tickster.com/kort"},
        ]
        kal = {"C": c, "TS": {"D|2027-01-04": "Slutsålt"}, "CP": {}}
        saved = []

        def fake_status(url):
            return {code: "Få biljetter kvar", andra: None}.get(tickster_kod(url))

        with patch.object(berika, "las", side_effect=[kal, {"evenemang": []}]), \
             patch.object(berika, "skriv", side_effect=lambda _, x: saved.append(copy.deepcopy(x))), \
             patch.object(berika, "tickster_status", side_effect=fake_status) as status:
            berika.cmd_status(None)
        self.assertEqual(status.call_count, 3)  # två koder och en ogiltig länk
        self.assertEqual(saved[0]["TS"], {
            "A|2027-01-01": "Få biljetter kvar", "B|2027-01-02": "Få biljetter kvar",
            "D|2027-01-04": "Slutsålt"})

    def test_kod_och_ogiltiga_lankar(self):
        self.assertEqual(tickster_kod("https://secure.tickster.com/sv/abcdefghij12/products"), "abcdefghij12")
        self.assertIsNone(tickster_kod("https://tickster.com/kort"))
        self.assertIsNone(tickster_kod(None))

    def test_variant_forsoks_efter_fel(self):
        code = "abcdefghij12"
        urls = [f"https://secure.tickster.com/{code}",
                f"https://tickster.com/sv/{code}",
                f"https://tickster.com/{code}/products"]
        kal = {"C": [{"a": str(i), "i": "2027-01-01", "u": u} for i, u in enumerate(urls)],
               "TS": {}, "CP": {}}
        with patch.object(berika, "las", side_effect=[kal, {"evenemang": []}]), \
             patch.object(berika, "skriv"), \
             patch.object(berika, "tickster_status", side_effect=[None, "Slutsålt"]) as status:
            berika.cmd_status(None)
        self.assertEqual(status.call_count, 2)
        self.assertEqual(kal["TS"], {"1|2027-01-01": "Slutsålt", "2|2027-01-01": "Slutsålt"})


if __name__ == "__main__":
    unittest.main()
