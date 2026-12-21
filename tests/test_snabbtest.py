"""Testa urvalet av testkommandon, inte själva webbläsaren."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "verktyg"))
import snabbtest as S


class Testval(unittest.TestCase):
    def test_docs(self):
        self.assertEqual(S.valj(["CLAUDE.md", "AGENTS.md", "README.md"]), [])

    def test_css(self):
        self.assertEqual(S.valj(["sajt.css"]), ["roktest"])

    def test_frontend(self):
        self.assertTrue({"syntax-app", "syntax-logik", "genre-filter", "roktest"} <= set(S.valj(["sajt-logik.js"])))

    def test_kallor(self):
        self.assertEqual(S.valj(["verktyg/kallor.py"]), ["ruff", "kallsvar", "tickster", "urval"])

    def test_tickster(self):
        self.assertEqual(S.valj(["verktyg/tickster.py"]), ["ruff", "kallsvar", "tickster", "urval"])
        self.assertEqual(S.valj(["tests/test_tickster.py"]), ["ruff", "tickster"])

    def test_genre(self):
        self.assertTrue({"genre", "genretax", "genre-filter"} <= set(S.valj(["verktyg/genretax.py"])))
        self.assertNotIn("roktest", S.valj(["verktyg/genretax.py"]))

    def test_workflow(self):
        self.assertEqual(S.valj([".github/workflows/uppdatera.yml"]), ["actionlint"])

    def test_union(self):
        self.assertEqual(S.valj(["sajt.css", "verktyg/kallor.py", "index.html"]), ["ruff", "kallsvar", "tickster", "urval", "roktest"])

    def test_nya_och_borttagna_filer(self):
        with patch.object(S, "git", side_effect=[b"verktyg/grund.py\0sajt.css\0", b"tests/test_snabbtest.py\0"]):
            self.assertEqual(S.andrade(), ["sajt.css", "tests/test_snabbtest.py", "verktyg/grund.py"])

    def test_saknad_bin(self):
        with patch.object(S.shutil, "which", return_value=None):
            self.assertFalse(S.kor("actionlint"))


if __name__ == "__main__":
    unittest.main()
