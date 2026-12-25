"""Bygg data.js och rensa passerade evenemang."""
import datetime as dt
import json
import os
import re
import subprocess
import sys
from grund import DATA, DATAJS, IDAG, KAL, MAN, REGLER, akt, las, norm, skriv
from kallor import cmd_hamta, geokoda_arenor, geokoda_stader, tillampa_rattningar
from rapport import cmd_rapport
from kvalitet import rensa_kalender
from bandinfo import band_db, rensa_bildfiler
from berika import BILJETTLANKAR, cmd_status


def festival_slut(f):
    """Sista dagen för en festival, ur texten i 'd' ("4–6 juni 2027" -> 2027-06-06). Annars start + 7 dagar."""
    m = re.findall(r"(\d{1,2})\s*(jan|feb|mars|apr|maj|juni|juli|aug|sep|okt|nov|dec)\w*\.?\s+(\d{4})", str(f.get("d", "")))
    if m:
        dag, man, ar = m[-1]
        try:
            return dt.date(int(ar), MAN.index(man) + 1, int(dag)).isoformat()
        except ValueError:
            pass
    return (dt.date.fromisoformat(f["i"]) + dt.timedelta(days=7)).isoformat()


def rensa_passerade(kal):
    """Flyttar konserter som har varit, och festivaler som slutat, till arkiv.json."""
    idag = IDAG.isoformat()
    arkiv = las(os.path.join(DATA, "arkiv.json"), {"C": [], "F": []})
    gamla_c = [c for c in kal["C"] if c["i"] < idag]
    gamla_f = [f for f in kal["F"] if festival_slut(f) < idag]
    if gamla_c or gamla_f:
        kal["C"] = [c for c in kal["C"] if c["i"] >= idag]
        kal["F"] = [f for f in kal["F"] if festival_slut(f) >= idag]
        arkiv["C"] += gamla_c
        arkiv["F"] += gamla_f
        skriv(os.path.join(DATA, "arkiv.json"), arkiv)
        skriv(KAL, kal)
        print(f"Arkiverade {len(gamla_c)} konserter och {len(gamla_f)} festivaler som redan varit.")


def rensa_festivalnamn(kal):
    """Källorna listar ibland festivalens eget namn som ett band i line-upen ("Download Festival" på Download).
    Bara exakt samma namn tas bort, så att band som bara liknar festivalen står kvar."""
    bort = 0
    uteslutna = {norm(b) for b in las(REGLER).get("uteslut_band", [])}  # band som spärrats i filtret
    for f in kal["F"]:
        eget = norm(f["n"])
        kvar = [b for b in f.get("b") or [] if norm(b) != eget and norm(b) not in uteslutna]
        bort += len(f.get("b") or []) - len(kvar)
        if "b" in f:
            f["b"] = kvar
        for b in [b for b in f.get("bad") or {} if norm(b) == eget]:
            del f["bad"][b]
    return bort


def cmd_bygg(_args):
    kal = las(KAL)
    kal.setdefault("LB", {})
    rensa_passerade(kal)
    tidigare = (kal["C"][:], dict(kal.get("VP", {})), dict(kal["CO"]))
    bort = rensa_kalender(kal)
    if bort:
        print(f"Kvalitet: {bort} bekräftade dubbletter sammanslagna")
    egna = rensa_festivalnamn(kal)
    if egna:
        print(f"Kvalitet: {egna} festivalnamn borttagna ur line-uperna")
    if egna or tidigare != (kal["C"], kal.get("VP", {}), kal["CO"]):
        skriv(KAL, kal)
    rensa_bildfiler(kal)
    geokoda_stader(kal)
    geokoda_arenor(kal)
    tillampa_rattningar(kal)
    db = band_db()
    kal["DF"] = {b: db[b]["deezer_fans"] for b in sorted({akt(c["a"], kal["SID"]) for c in kal["C"]})
                 if db.get(b, {}).get("deezer_fans")}  # reserv när lyssnare/mån saknas
    try:
        with open(BILJETTLANKAR, encoding="utf-8") as f:
            tk = json.load(f)
    except (OSError, ValueError):
        tk = {}
    kal["TK"] = {n: u for n, u in tk.items() if isinstance(u, str) and u.startswith("https://")}
    kal.setdefault("RA", {})
    kal.setdefault("SP", {})
    kal["WP"] = {n: {k: v for k, v in p.items() if k in ("d", "y", "o", "w")}  # bara det sidan visar
                 for n, p in kal.get("WP", {}).items() if p.get("d") or p.get("w")}
    try:
        from fokusbild import hi_karta
        kal["HI"] = hi_karta(kal)  # högupplösta fokusbilder (bara läsning av cachen)
    except Exception as e:  # noqa: BLE001  saknas cachen används Spotify-bilderna som förut
        print(f"HI hoppades över: {e}", file=sys.stderr)
        kal["HI"] = {}
    ordning = ["F", "C", "SID", "GN", "TT", "CO", "FC", "LS", "LB", "DF", "IMG", "IB", "W", "TK", "TS", "CP", "RA", "SP", "WP", "VP", "HI"]
    rader = ["// Genereras av konsert.py bygg från kalender.json. Redigera inte för hand."]
    for n in ordning:
        if n in ("F", "C"):
            rader.append(f"var {n}=[\n" + ",\n".join(json.dumps(x, ensure_ascii=False) for x in kal[n]) + "\n];")
        else:
            rader.append(f"var {n}=" + json.dumps(kal[n], ensure_ascii=False) + ";")
    js = "\n".join(rader) + "\n"
    with open(DATAJS, "w", encoding="utf-8") as f:
        f.write(js)
    # kontroll: giltig JavaScript och samma antal poster
    import tempfile
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as t:
        t.write(js + "\nconsole.log(F.length+' '+C.length)")
    r = subprocess.run(["node", t.name], capture_output=True, text=True)
    os.unlink(t.name)
    if r.returncode != 0:
        sys.exit("data.js är inte giltig: " + r.stderr[:500])
    print(f"data.js skriven ({len(js) // 1024} kB): {r.stdout.strip().split()[0]} festivaler, "
          f"{r.stdout.strip().split()[1]} konserter")


def cmd_allt(args):
    cmd_hamta(args)
    cmd_status(args)
    cmd_rapport(args)
