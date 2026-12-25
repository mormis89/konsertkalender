"""Välj relevanta, lokala tester för ändrade filer. Kör aldrig datainsamlingen.

  python3 verktyg/snabbtest.py --base main
  python3 verktyg/snabbtest.py --files sajt.css verktyg/kallor.py
  python3 verktyg/snabbtest.py --all --plan
Utan argument väljs ändringar mot HEAD, även otrackade filer.
"""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys
import time

ROT = Path(__file__).resolve().parents[1]
PYTHON = sys.executable
TESTER = {
    "ruff": ("ruff", "check", "--select", "F821,F822,F823", "--no-cache", "verktyg", "tests"),
    "kallsvar": (PYTHON, "tests/test_kallsvar.py"),
    "nat": (PYTHON, "tests/test_nat.py"),
    "urval": (PYTHON, "tests/test_urval.py"),
    "kvalitet": (PYTHON, "tests/test_kvalitet.py"),
    "lankkoll": (PYTHON, "tests/test_lankkoll.py"),
    "datavalidering": (PYTHON, "tests/test_validera_data.py"),
    "spotapi": (PYTHON, "tests/test_spotapi_delning.py"),
    "genre": (PYTHON, "tests/test_genre.py"),
    "fokusbild": (PYTHON, "tests/test_fokusbild.py"),
    "festivalband": (PYTHON, "tests/test_festivalband.py"),
    "festivalbilder": (PYTHON, "tests/test_festivalbilder.py"),
    "genretax": (PYTHON, "verktyg/genre_filter.py", "--check"),
    "genre-filter": ("node", "tests/test_genre_filter.js"),
    "biljettext": ("node", "tests/test_biljettext.js"),
    "syntax-app": ("node", "--check", "sajt-app.js"),
    "syntax-logik": ("node", "--check", "sajt-logik.js"),
    "snabbtest": (PYTHON, "tests/test_snabbtest.py"),
    "actionlint": ("actionlint",),
    "sidor": ("node", "tests/test_sidor.js"),
    "roktest": ("node", "tests/smoke.js"),
    "bakat": ("node", "tests/bakat.js"),
}
PYTESTER = {"kallsvar", "nat", "urval", "kvalitet", "datavalidering", "spotapi", "genre", "fokusbild", "festivalband", "festivalbilder"}


def valj(filer):
    """Union av berörda test, i stabil ordning. Okänd kod går inte obemärkt förbi."""
    valda = set()
    for fil in filer:
        fil = fil.replace("\\", "/").removeprefix("./")
        if fil.endswith(".py"):
            valda.add("ruff")
        if fil.startswith(".github/workflows/"):
            valda.add("actionlint")
        elif fil in {"verktyg/sidor.js", "sidor.css"}:
            valda.update({"sidor", "bakat"})
        elif fil in {"index.html", "sajt.css", "data.js", "delningssidor.js"} or fil.startswith("bilder/"):
            valda.add("roktest")
        elif fil in {"sajt-app.js", "sajt-logik.js"}:
            valda.update({"syntax-app", "syntax-logik", "genre-filter", "genretax", "biljettext", "sidor", "roktest", "bakat"})
        elif fil in {"verktyg/genre.py", "verktyg/genretax.py", "verktyg/genre_filter.py"}:
            valda.update({"genre", "genretax", "genre-filter", "urval", "festivalband"})
        elif fil in {"verktyg/kallor.py", "verktyg/regler.json"}:
            valda.update({"kallsvar", "urval"})
        elif fil == "verktyg/lankkoll.py":
            valda.add("lankkoll")
        elif fil == "verktyg/grund.py":
            valda.update(PYTESTER | {"genretax", "genre-filter"})
        elif fil == "verktyg/bandinfo.py":
            valda.update({"genre", "urval", "spotapi", "festivalband"})
        elif fil == "verktyg/festivalband.py":
            valda.update({"festivalband", "genre"})
        elif fil == "verktyg/fokusbild.py":
            valda.update({"fokusbild", "urval"})
        elif fil in {"verktyg/spotapi_hamta.py", "verktyg/spotapi_ihop.py"}:
            valda.update({"spotapi", "urval"})
        elif fil in {"verktyg/kvalitet.py", "verktyg/kvalitetsfixar.json", "verktyg/validera_data.py"}:
            valda.update({"kvalitet", "urval", "datavalidering"})
        elif fil in {"verktyg/rapport.py", "verktyg/auto.py", "verktyg/berika.py"}:
            valda.update({"urval", "genre", "spotapi", "festivalbilder"})
        elif fil in {"verktyg/bygg.py", "verktyg/bygg_artifact.py", "verktyg/konsert.py"}:
            valda.update(PYTESTER | {"genretax", "genre-filter", "roktest"})
        elif fil.startswith("tests/fixtures/"):
            valda.add("kallsvar")
        elif fil in {"verktyg/snabbtest.py", "tests/test_snabbtest.py"}:
            valda.add("snabbtest")
        elif fil.startswith("tests/"):
            match = {namn for namn, cmd in TESTER.items() if fil in cmd}
            valda.update(match or (PYTESTER | {"roktest"}))
        elif fil.endswith(".py"):
            valda.update(PYTESTER)
        elif fil.endswith((".js", ".css", ".html")):
            valda.update({"syntax-app", "syntax-logik", "roktest"})
        elif fil in {"kalender.json", "band.json", "verktyg/id_overrides.json", "verktyg/biljettlankar.json"}:
            valda.update({"urval", "genre-filter", "roktest"})
    return [namn for namn in TESTER if namn in valda]


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROT)


def andrade(base=None):
    ref = git("merge-base", "HEAD", base).decode().strip() if base else "HEAD"
    # Ta med både commitade ändringar mot basen och ändringar i arbetsmappen.
    # --no-renames gör att även borttagna/källfiler vid namnbyte väljer tester.
    diff = git("diff", "--no-renames", "--name-only", "-z", ref, "--")
    nya = git("ls-files", "--others", "--exclude-standard", "-z")
    return sorted(set((diff + nya).decode().split("\0")) - {""})


def kor(namn):
    kommando = TESTER[namn]
    if not shutil.which(kommando[0]):
        print(f"EJ KÖRT {namn}: {kommando[0]} saknas.", flush=True)
        return False
    start = time.monotonic()
    try:
        res = subprocess.run(kommando, cwd=ROT, capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.TimeoutExpired) as e:
        print(f"FEL {namn}: {e}", flush=True)
        return False
    tid = time.monotonic() - start
    if res.returncode:
        # Kort utdata när det går bra, men felutdata behövs för felsökning.
        print(f"FEL {namn} ({tid:.1f} s, kod {res.returncode})")
        for rad in (res.stdout + "\n" + res.stderr).splitlines()[-40:]:
            print(rad)
        return False
    print(f"OK {namn} ({tid:.1f} s)", flush=True)
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    val = parser.add_mutually_exclusive_group()
    val.add_argument("--base", help="Jämför med gemensam förfader till denna git-ref, t.ex. main")
    val.add_argument("--files", nargs="+", help="Ange ändrade repo-sökvägar explicit")
    val.add_argument("--all", action="store_true", help="Kör samtliga tester, även röktest och Actionlint")
    parser.add_argument("--plan", action="store_true", help="Visa vilka tester som skulle köras")
    args = parser.parse_args()
    try:
        tester = list(TESTER) if args.all else valj(args.files if args.files else andrade(args.base))
    except (subprocess.CalledProcessError, OSError) as e:
        parser.exit(2, f"Kunde inte läsa git-ändringar: {e}. Använd --files.\n")
    print("Valda tester:", ", ".join(tester) or "inga", flush=True)
    if args.plan:
        return 0
    resultat = [kor(namn) for namn in tester]
    print(f"{sum(resultat)}/{len(resultat)} valda tester godkända", flush=True)
    return 0 if all(resultat) else 1


if __name__ == "__main__":
    sys.exit(main())
