"""Kontrollera kalenderdata och sajtens genererade data före publicering."""
import datetime as dt
from collections import Counter
import json
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlsplit
from kvalitet import event_id, rensa_kalender

ROT = Path(__file__).resolve().parents[1]


def validera(kalender, tidigare=None):
    fel = []
    idag = dt.date.today()
    for typ, namn in (("C", "a"), ("F", "n")):
        poster = kalender.get(typ)
        if not isinstance(poster, list):
            fel.append(f"{typ} saknas eller är inte en lista")
            continue
        sedda = {}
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
            eid = event_id(post.get("u")) if typ == "C" else None
            tidigare_id = sedda.setdefault(identitet, [])
            if tidigare_id and (not eid or any(not x or x[0] != eid[0] or x == eid for x in tidigare_id)):
                fel.append(f"{typ} {nr}: identisk post")
            tidigare_id.append(eid)

        if tidigare and isinstance(tidigare.get(typ), list):
            # Kraftiga bortfall upptäcks utan att hindra normal utgång av gamla event.
            gamla = [p for p in tidigare[typ] if isinstance(p, dict) and isinstance(p.get("i"), str)
                     and p["i"] >= idag.isoformat()]
            if len(gamla) >= 10 and len(poster) < len(gamla) * 0.75:
                fel.append(f"{typ}: antalet har minskat med över 25 procent från föregående version")
            if typ == "C":
                def normaliserade(kal, rader):
                    # Använd exakt samma säkra rättningar i båda versionerna.
                    # Kopior: valideringen får aldrig skriva eller ändra indata.
                    kopia = {"C": [p for p in rader if isinstance(p, dict) and
                                   all(isinstance(p.get(f), str) for f in ("a", "i", "c", "v", "co", "u"))],
                             "CO": dict(kal.get("CO", {})), "VP": dict(kal.get("VP", {}))}
                    rensa_kalender(kopia)
                    return kopia["C"]

                gamla = normaliserade(tidigare, gamla)
                nya_poster = normaliserade(kalender, poster)
                def identitet(p):
                    return tuple(str(p.get(k, "")).casefold() for k in ("a", "i", "c", "v"))
                nya = {identitet(p) for p in nya_poster}
                gamla_dag = Counter(identitet(p)[:2] for p in gamla)
                nya_dag = Counter(identitet(p)[:2] for p in nya_poster)
                gamla_lokal = Counter((a, c, v) for a, _, c, v in map(identitet, gamla))
                nya_lokal = Counter((a, c, v) for a, _, c, v in map(identitet, nya_poster))
                # Två event-ID:n på exakt samma arena/datum måste båda överleva.
                gamla_per_id = Counter(identitet(p) for p in gamla)
                nya_id = {(identitet(p), event_id(p.get("u"))) for p in nya_poster}
                saknade = []
                for post in gamla:
                    a, d, c, v = identitet(post)
                    ident = (a, d, c, v)
                    if gamla_per_id[ident] > 1:
                        if (ident, event_id(post.get("u"))) not in nya_id:
                            saknade.append(post)
                        continue
                    exakt = ident in nya
                    flyttad_ort = gamla_dag[(a, d)] == nya_dag[(a, d)] == 1
                    flyttat_datum = gamla_lokal[(a, c, v)] == nya_lokal[(a, c, v)] == 1
                    if not (exakt or flyttad_ort or flyttat_datum):
                        saknade.append(post)
                if saknade:
                    fel.append(f"C: {len(saknade)} framtida konserter från föregående version saknas")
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
