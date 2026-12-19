"""Offlineprov för takthållning, gemensam paus och åtkomstnekad."""
import io
import sys
import threading
import unittest
import urllib.error
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "verktyg"))
import grund


class NatTest(unittest.TestCase):
    def setUp(self):
        self.addCleanup(patch.stopall)
        patch.object(grund, "_NAT_VARDAR", {}).start()
        self.ur = 100.0
        patch.object(grund.time, "monotonic", side_effect=lambda: self.ur).start()
        self.sov = patch.object(grund.time, "sleep", side_effect=self.vanta).start()
        self.nat = patch("urllib.request.urlopen", side_effect=AssertionError("Oväntat nätanrop")).start()

    def vanta(self, sek):
        self.ur += sek

    def test_delad_paus_for_subdomaner(self):
        url = ["https://spelning.se/a", "https://www.spelning.se/b",
               "https://spelning.se/c", "https://www.spelning.se/d"]
        with ThreadPoolExecutor(max_workers=4) as ex:
            list(ex.map(grund.nat_vanta, url))
        self.assertEqual(self.ur, 100 + 3 * grund.SPELNING_PAUS)
        self.assertEqual(self.sov.call_count, 3)
        grund.nat_vanta("https://secure.tickster.com/a")
        self.assertEqual(self.sov.call_count, 3)
        grund.nat_vanta("https://www.tickster.com/b")
        self.assertEqual(self.ur, 100 + 3 * grund.SPELNING_PAUS + grund.TICKSTER_PAUS)

    def test_olika_vardar_vantar_inte_pa_varandra(self):
        grund.nat_vanta("https://spelning.se/")
        borjat, slapp = threading.Event(), threading.Event()

        def sov(_):
            borjat.set()
            if not slapp.wait(2):
                raise TimeoutError("väntar på annan värd")

        with patch.object(grund.time, "sleep", side_effect=sov), ThreadPoolExecutor(max_workers=2) as ex:
            a = ex.submit(grund.nat_vanta, "https://www.spelning.se/")
            try:
                self.assertTrue(borjat.wait(1))
                ex.submit(grund.nat_vanta, "https://tickster.com/").result(timeout=1)
            finally:
                slapp.set()
            a.result(timeout=2)

    def test_pagaende_fel_stoppar_koade_anrop(self):
        grund.nat_vanta("https://spelning.se/")
        borjat, slapp = threading.Event(), threading.Event()

        def sov(_):
            borjat.set()
            if not slapp.wait(2):
                raise TimeoutError("väntar på felsignal")

        with patch.object(grund.time, "sleep", side_effect=sov), ThreadPoolExecutor(max_workers=1) as ex:
            a = ex.submit(grund.nat_vanta, "https://www.spelning.se/")
            try:
                self.assertTrue(borjat.wait(1))
                fel = urllib.error.HTTPError("https://spelning.se/", 403, "nej", {}, None)
                with self.assertRaises(grund.NatBlockerat):
                    grund._nat_fel(fel.url, fel)
            finally:
                slapp.set()
            with self.assertRaises(grund.NatBlockerat):
                a.result(timeout=2)

    def test_403_avbryter_vard_och_yttre_omforsok(self):
        url = "https://spelning.se/test"
        self.nat.side_effect = urllib.error.HTTPError(url, 403, "nej", {}, None)
        with self.assertRaises(RuntimeError) as cm:
            grund.hamta_json(url)
        self.assertTrue(grund.nat_blockerat(cm.exception))
        with self.assertRaises(grund.NatBlockerat):
            grund.hamta_url("https://www.spelning.se/test2")
        self.assertEqual(self.nat.call_count, 1)

    def test_429_delad_paus_och_bara_ett_omforsok(self):
        url = "https://www.spelning.se/test"
        fel = urllib.error.HTTPError(url, 429, "rate", {"Retry-After": "42"}, None)
        self.nat.side_effect = [fel, fel]
        with self.assertRaises(RuntimeError) as cm:
            grund.hamta_json(url)
        self.assertTrue(grund.nat_blockerat(cm.exception))
        self.assertEqual(self.nat.call_count, 2)
        self.sov.assert_called_once_with(42)
        with self.assertRaises(grund.NatBlockerat):
            grund.nat_vanta("https://spelning.se/")

    def test_429_kort_paus_utan_dubbel_vantan(self):
        url = "https://example.test/x"
        self.nat.side_effect = [urllib.error.HTTPError(url, 429, "rate", {"Retry-After": "35"}, None),
                                io.BytesIO(b'{"ok": true}')]
        self.assertEqual(grund.hamta_json(url), {"ok": True})
        self.sov.assert_called_once_with(35)

    def test_lang_retry_after_forkortas_inte(self):
        url = "https://example.test/x"
        fel = urllib.error.HTTPError(url, 429, "rate", {"Retry-After": "3600"}, None)
        self.assertEqual(grund.retry_after(fel), 3600)
        self.nat.side_effect = fel
        with self.assertRaises(RuntimeError) as cm:
            grund.hamta_json(url)
        self.assertTrue(grund.nat_blockerat(cm.exception))
        self.assertEqual(self.nat.call_count, 1)
        self.sov.assert_not_called()

    def test_503_retry_after_ingen_dubbel_vantan(self):
        url = "https://example.test/x"
        self.nat.side_effect = [urllib.error.HTTPError(url, 503, "busy", {"Retry-After": "42"}, None),
                                io.BytesIO(b'{"ok": true}')]
        self.assertEqual(grund.hamta_json(url), {"ok": True})
        self.sov.assert_called_once_with(42)

    def test_http_datum_retry_after(self):
        url = "https://example.test/x"
        fel = urllib.error.HTTPError(url, 503, "busy", {"Retry-After": "Thu, 01 Jan 1970 00:01:00 GMT"}, None)
        with patch.object(grund.time, "time", return_value=20.0):
            self.assertEqual(grund.retry_after(fel), 40)


    def test_slutprovat_inte_omstart(self):
        url = "https://example.test/x"
        self.nat.side_effect = urllib.error.HTTPError(url, 503, "busy", {}, None)
        with self.assertRaises(RuntimeError) as cm:
            grund.hamta_json(url, forsok=2)
        self.assertTrue(grund.nat_slutprovat(cm.exception))
        self.assertEqual(self.nat.call_count, 2)


if __name__ == "__main__":
    unittest.main()
