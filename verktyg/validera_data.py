"""Kontrollera kalenderdata och sajtens genererade data före publicering."""
import datetime as dt
import json
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlsplit

ROT = Path(__file__).resolve().parents[1]


def validera(kalender, tidigare=None):
    fel = []
    idag = dt.date.today()
    for typ, namn in (("C", "a"), ("F", "n")):
        poster = kalender.get(typ)
        if not isinstance(poster, list):
            fel.append(f"{typ} saknas eller är inte en lista")
            continue
        sedda = set()
        for nr, post in enumerate(poster, 1):
            if not isinstance(post, dict):
                fel.append(f"{typ} {nr}: ogiltig post")
                continue
            for falt in (namn, "i", "co", "u"):
                if not isinstance(post.get(falt), str) or not post[falt].strip():
                    fel.append(f"{typ} {nr}: {falt} saknas")
            if typ == "C":
                for falt in ("c", "v"):
                    if not isinstance(post.get(falt), str) or not post[falt].strip():
                        fel.append(f"{typ} {nr}: {falt} saknas")
            try:
                dt.date.fromisoformat(post.get("i", ""))
            except (TypeError, ValueError):
                fel.append(f"{typ} {nr}: ogiltigt datum")
            try:
                url = urlsplit(post.get("u", ""))
                if url.scheme not in ("http", "https") or not url.hostname:
                    fel.append(f"{typ} {nr}: ogiltig länk")
            except (TypeError, ValueError):
                fel.append(f"{typ} {nr}: ogiltig länk")
            identitet = tuple(str(post.get(k, "")).casefold().strip() for k in (namn, "i", "c", "v"))
            if identitet in sedda:
                fel.append(f"{typ} {nr}: identisk post")
            sedda.add(identitet)

        if tidigare and isinstance(tidigare.get(typ), list):
            # Kraftiga bortfall upptäcks utan att hindra normal utgång av gamla event.
            gamla = [p for p in tidigare[typ] if isinstance(p, dict) and isinstance(p.get("i"), str)
                     and p["i"] >= idag.isoformat()]
            if len(gamla) >= 10 and len(poster) < len(gamla) * 0.75:
                fel.append(f"{typ}: antalet har minskat med över 25 procent från föregående version")
            if typ == "C":
                nya = [(str(p.get("a", "")).casefold(), str(p.get("i", "")),
                        str(p.get("c", "")).casefold(), str(p.get("v", "")).casefold())
                       for p in poster if isinstance(p, dict)]
                saknade = []
                for post in gamla:
                    artist = str(post.get("a", "")).casefold()
                    dag = str(post.get("i", ""))
                    stad = str(post.get("c", "")).casefold()
                    arena = str(post.get("v", "")).casefold()
                    exakt = any(a == artist and d == dag and c == stad and v == arena
                                for a, d, c, v in nya)
                    # En unik flytt av ort eller datum får ersätta den gamla posten.
                    samma_dag_gamla = sum(str(p.get("a", "")).casefold() == artist and p.get("i") == dag
                                           for p in gamla)
                    samma_dag_nya = [p for p in nya if p[0] == artist and p[1] == dag]
                    flyttad_ort = samma_dag_gamla == len(samma_dag_nya) == 1
                    flyttat_datum = any(a == artist and c == stad and v == arena for a, _, c, v in nya)
                    if not (exakt or flyttad_ort or flyttat_datum):
                        saknade.append(post)
                if saknade:
                    fel.append(f"{typ}: {len(saknade)} framtida konserter från föregående version saknas")
            else:
                nya_namn = {str(p.get("n", "")).casefold() for p in poster if isinstance(p, dict)}
                saknade = [p for p in gamla if str(p.get("n", "")).casefold() not in nya_namn]
                if saknade:
                    fel.append(f"{typ}: {len(saknade)} framtida festivaler från föregående version saknas")

    return fel


def kontrollera_sajt(kalender):
    kod = """
const fs = require('fs');
const vm = require('vm');
const context = {};
vm.runInNewContext(fs.readFileSync(process.argv[1], 'utf8'), context, {timeout: 5000});
process.stdout.write(JSON.stringify({C: context.C, F: context.F}));
"""
    data = subprocess.run(["node", "-e", kod, str(ROT / "data.js")], capture_output=True, text=True, check=True, timeout=10)
    publicerad = json.loads(data.stdout)
    return all(publicerad.get(k) == kalender.get(k) for k in ("C", "F"))


def main():
    try:
        kalender = json.loads((ROT / "kalender.json").read_text(encoding="utf-8"))
        bas = subprocess.run(["git", "show", "HEAD:kalender.json"], cwd=ROT, capture_output=True, text=True, check=True)
        tidigare = json.loads(bas.stdout)
        fel = validera(kalender, tidigare)
        if not kontrollera_sajt(kalender):
            fel.append("data.js motsvarar inte kalender.json")
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        print(f"Validering misslyckades: {type(exc).__name__}", file=sys.stderr)
        return 1
    if fel:
        for meddelande in fel[:30]:
            print(meddelande, file=sys.stderr)
        print(f"Validering misslyckades med {len(fel)} fel.", file=sys.stderr)
        return 1
    print("Kalenderdata och data.js passerade validering.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
