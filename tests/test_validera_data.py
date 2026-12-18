"""Regressionstester för skyddet av kalenderdata."""
import copy
import datetime as dt
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "verktyg"))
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

    def test_tva_arenor_ar_olika_spelningar(self):
        self.kal["C"][1] = dict(self.kal["C"][0], v="Annan scen")
        self.assertEqual(validera(self.kal), [])


if __name__ == "__main__":
    unittest.main()
