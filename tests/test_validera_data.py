"""Regressionstester för skyddet av kalenderdata."""
import copy
import datetime as dt
import sys
import tempfile
from unittest.mock import patch
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "verktyg"))
import validera_data
from validera_data import validera


class Validering(unittest.TestCase):
    def setUp(self):
        dag = (dt.date.today() + dt.timedelta(days=30)).isoformat()
        self.kal = {"C": [{"a": f"Band {n}", "i": dag, "co": "Sverige",
                           "c": "Malmö", "v": "Scen", "u": "https://example.org"}
                          for n in range(12)], "F": []}

    def test_giltigt(self):
        self.assertEqual(validera(self.kal, copy.deepcopy(self.kal)), [])

    def test_felaktiga_data(self):
        self.kal["C"][0]["i"] = "2027-02-31"
        self.kal["C"][1]["u"] = "javascript:alert(1)"
        self.kal["C"][2]["a"] = ""
        fel = " ".join(validera(self.kal))
        self.assertIn("datum", fel)
        self.assertIn("länk", fel)
        self.assertIn("a saknas", fel)

    def test_stort_bortfall_och_dubblett(self):
        bas = copy.deepcopy(self.kal)
        self.kal["C"] = self.kal["C"][:3]
        self.kal["C"].append(copy.deepcopy(self.kal["C"][0]))
        fel = " ".join(validera(self.kal, bas))
        self.assertIn("25 procent", fel)
        self.assertIn("identisk post", fel)

    def test_uppehall_och_flytt(self):
        bas = copy.deepcopy(self.kal)
        self.kal["C"][0]["c"] = "Lund"
        self.assertEqual(validera(self.kal, bas), [])
        bas["C"][1]["i"] = "2001-01-01"
        self.kal["C"].pop(1)
        self.assertEqual(validera(self.kal, bas), [])

    def test_saknad_framtida_konsert(self):
        bas = copy.deepcopy(self.kal)
        self.kal["C"].pop()
        self.assertIn("framtida konserter", " ".join(validera(self.kal, bas)))

    def test_saknad_framtida_festival(self):
        bas = copy.deepcopy(self.kal)
        bas["F"] = [{"n": "Metal", "i": self.kal["C"][0]["i"], "co": "Sverige", "u": "https://example.org"}]
        self.assertIn("framtida festivaler", " ".join(validera(self.kal, bas)))

    def test_felaktig_datajs_stoppar(self):
        with tempfile.TemporaryDirectory() as mapp, patch.object(validera_data, "ROT", Path(mapp)):
            (Path(mapp) / "data.js").write_text("var C = []; var F = [];", encoding="utf-8")
            self.assertFalse(validera_data.kontrollera_sajt(self.kal))
            (Path(mapp) / "data.js").write_text("var C = [", encoding="utf-8")
            with self.assertRaises(validera_data.subprocess.CalledProcessError):
                validera_data.kontrollera_sajt(self.kal)

    def test_tva_arenor_ar_olika_spelningar(self):
        self.kal["C"][1] = dict(self.kal["C"][0], v="Annan scen")
        self.assertEqual(validera(self.kal), [])

    def test_sakra_dubbletter_tillats(self):
        bas = copy.deepcopy(self.kal)
        bas["C"][0]["u"] = "https://secure.tickster.com/abcdef123456"
        bas["C"].append(dict(bas["C"][0], v="Annan benämning"))
        from kvalitet import rensa_kalender
        ny = copy.deepcopy(bas)
        self.assertEqual(rensa_kalender(ny), 1)
        self.assertEqual(validera(ny, bas), [])
        ny["C"].pop()
        self.assertIn("framtida konserter", " ".join(validera(ny, bas)))

    def test_separata_biljettid_samma_arena(self):
        bas = copy.deepcopy(self.kal)
        bas["C"][0]["u"] = "https://secure.tickster.com/abcdef123456"
        bas["C"].append(dict(bas["C"][0], u="https://secure.tickster.com/abcdef123457"))
        self.assertEqual(validera(bas, copy.deepcopy(bas)), [])
        ny = copy.deepcopy(bas)
        ny["C"].pop()
        self.assertIn("framtida konserter", " ".join(validera(ny, bas)))

    def test_separata_datum_samma_arena(self):
        bas = copy.deepcopy(self.kal)
        datum = (dt.date.fromisoformat(bas["C"][0]["i"]) + dt.timedelta(days=1)).isoformat()
        bas["C"].append(dict(bas["C"][0], i=datum))
        ny = copy.deepcopy(bas)
        ny["C"].pop()
        self.assertIn("framtida konserter", " ".join(validera(ny, bas)))


if __name__ == "__main__":
    unittest.main()
