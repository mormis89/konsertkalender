"""Exportera genretaxonomin till sajt-logik.js. Inga nätanrop.

Kör manuellt efter ändringar i genretax.py:
    python3 verktyg/genre_filter.py
Kontrollera utan att skriva: python3 verktyg/genre_filter.py --check
"""
import json
from pathlib import Path
import sys
from genretax import ALIAS, TAXONOMI, _SV_TILL_KANON, kanon

# Självständiga, etablerade genrer som inte ska fladdra när artister försvinner.
# Övriga genregrenar får egna filter automatiskt om de når popularitetsgränsen.
FAST = {"melodic death metal", "thrash metal", "groove metal", "power metal",
        "deathcore", "djent", "sludge metal", "stoner metal", "traditional heavy metal"}
MIN_ARTISTER = 3
MIN_STORA = 2
MIN_POANG = 0.12
START = "  /* GENRETAXONOMI START (genererad av verktyg/genre_filter.py) */"
SLUT = "  /* GENRETAXONOMI SLUT */"
FIL = Path(__file__).resolve().parents[1] / "sajt-logik.js"


def data():
    namn = set(TAXONOMI) | set(ALIAS) | set(_SV_TILL_KANON)
    return {
        "genrer": {k: [v, sorted(f)] for k, (v, f) in sorted(TAXONOMI.items())},
        "alias": {n: kanon(n) for n in sorted(namn) if kanon(n)},
        "fast": sorted(FAST | {k for k, (_, f) in TAXONOMI.items() if not f}),
        "minArtister": MIN_ARTISTER, "minStora": MIN_STORA, "minPoang": MIN_POANG,
        "vikt": [0.40, 0.35, 0.25],
    }


def export(text):
    a = text.index(START) + len(START)
    b = text.index(SLUT, a)
    return text[:a] + "\n  var GT = " + json.dumps(data(), ensure_ascii=False, separators=(",", ":")) + ";\n" + text[b:]


if __name__ == "__main__":
    text = FIL.read_text(encoding="utf-8")
    nytt = export(text)
    if "--check" in sys.argv:
        sys.exit(0 if text == nytt else "Genretaxonomin avviker: kör genre_filter.py")
    FIL.write_text(nytt, encoding="utf-8")
