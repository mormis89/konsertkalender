"""Mejl/avisering och hela uppdateringen (cmd_auto)."""
import datetime as dt
import json
import os
import re
import sys
import urllib.error, urllib.parse, urllib.request
from grund import mat_steg, DATA, IDAG, KAL, KALLOR, KAND, RAPPORT, REGLER, ar_icke_rock, favoriter, las, norm, skriv, svdatum
from kallor import cmd_hamta, halsorad
from rapport import cmd_hoppa, cmd_lagg_till, cmd_rapport, kanon
from bandinfo import spara_ogiltiga
from berika import cmd_berika, cmd_festivaler, cmd_status
from bygg import cmd_bygg
from fokusbild import cmd_fokusbild
from nyhetsbrev import SAJT, bygg_html


FESTIVALORD = re.compile(r"festival|\bfest\b|open air|openair|fest$", re.I)


AVISERING = os.path.join(DATA, "nya-i-sverige.md")
AVISERING_JSON = os.path.join(DATA, "nya-i-sverige.json")
AVISERING_HTML = os.path.join(DATA, "nya-i-sverige.html")
LARM = os.path.join(DATA, "larm.md")


def skriv_larm(fel):
    """Text till ett larmmejl när en källa inte gick att läsa. Ingen fil när allt fungerade."""
    if os.path.exists(LARM):
        os.remove(LARM)
    if fel:
        with open(LARM, "w", encoding="utf-8") as f:
            f.write("En eller flera källor gick inte att läsa vid dagens körning:\n\n"
                    + "".join(f"- {x}\n" for x in fel)
                    + "\nKalendern är kvar som den var för de källorna. Be Claude titta på det om det"
                      " händer två körningar i rad.\n")






def festivalbild(kal):
    """Festivalerna och deras band just nu, för att se vad som är nytt efter uppdateringen."""
    return {f["n"]: list(f.get("b", [])) for f in kal.get("F", [])}


def festivalnytt(fore, kal):
    """Nya festivaler och utökade line-uper sedan `fore` (från festivalbild). En festival i taget, med bandnamnen."""
    nya, uppd = [], []
    for f in kal.get("F", []):
        band = f.get("b", [])
        if f["n"] in fore:
            har = {norm(x) for x in fore[f["n"]]}
            band = [x for x in band if norm(x) not in har]
            if not band:
                continue
        post = {"namn": f["n"], "datum": f.get("d", ""), "plats": f.get("pl", ""), "land": f.get("co", ""),
                "lank": f.get("u") or SAJT, "band": band, "totalt": len(f.get("b", []))}
        (uppd if f["n"] in fore else nya).append(post)
    return {"nya": nya, "uppd": uppd}


def skriv_avisering(kand, med, fest):
    """Text till mejlet om nya konserter i Sverige, favoritbandens spelningar, nya festivaler och utökade
    line-uper (fest från festivalnytt). Ingen fil om inget är nytt."""
    for fil in (AVISERING, AVISERING_JSON, AVISERING_HTML):
        if os.path.exists(fil):
            os.remove(fil)
    sv = [c for c in kand if c["id"] in med and c["land"] == "Sverige"]
    fav = favoriter()
    favnya = [c for c in kand if c["id"] in med and any(norm(b) in fav for b in c["band"])]
    if not sv and not favnya and not fest["nya"] and not fest["uppd"]:
        return
    rader = []
    if favnya:
        rader += ["**Dina favoritband har nya spelningar**", ""]
        for c in sorted(favnya, key=lambda c: c["datum"]):
            rader.append(f"- {svdatum(c['datum'])}: [{', '.join(b for b in c['band'] if norm(b) in fav)}]"
                         f"({c.get('biljett') or c['lank']}), {c['stad']} ({c['arena']})")
        rader.append("")
    if sv:
        rader += [f"**{len(sv)} {'ny konsert' if len(sv) == 1 else 'nya konserter'} i Sverige**", ""]
        for c in sorted(sv, key=lambda c: c["datum"]):
            lank = c.get("biljett") or c["lank"]
            rader.append(f"- {svdatum(c['datum'])}: [{c['band'][0]}]({lank}), {c['stad']} ({c['arena']})"
                         + (f", {c['status'].lower()}" if c["status"] == "Slutsålt" else ""))
        rader.append("")
    for rubrik, lista in (("Nya festivaler", fest["nya"]), ("Uppdaterade lineups", fest["uppd"])):
        if lista:
            rader += [f"**{rubrik}**", ""]
            rader += [f"- [{f['namn']}]({f['lank']}), {f['datum']}: {', '.join(f['band'])}" for f in lista] + [""]
    rader.append(f"Hela kalendern: {SAJT}")
    if halsorad():
        rader += ["", "Källor den här gången: " + halsotext()]
    with open(AVISERING, "w", encoding="utf-8") as f:
        f.write("\n".join(rader) + "\n")

    def post(c, band=None):
        return {"datum": c["datum"], "band": band or c["band"][:1], "alla": c["band"], "stad": c["stad"],
                "arena": c["arena"], "land": c["land"], "status": c["status"], "pris": c.get("pris"),
                "lank": c.get("biljett") or c["lank"]}
    skriv(AVISERING_JSON, {
        "fav": [post(c, [b for b in c["band"] if norm(b) in fav]) for c in sorted(favnya, key=lambda c: c["datum"])],
        "sv": [post(c) for c in sorted(sv, key=lambda c: c["datum"])],
        "fest": fest["nya"], "uppd": fest["uppd"]})


def ta_bort_ur_aviseringen(borttagna):
    """Band som visade sig inte vara rock/metal ska inte heller stå i mejlet."""
    if not borttagna or not os.path.exists(AVISERING_JSON):
        return
    d, kal = las(AVISERING_JSON), las(KAL)
    for del_ in ("sv", "fav"):
        d[del_] = [c for c in d[del_] if kanon(kal, c["alla"][0]) not in borttagna]
    if any(d.values()):
        skriv(AVISERING_JSON, d)
    else:
        for fil in (AVISERING, AVISERING_JSON):
            if os.path.exists(fil):
                os.remove(fil)


def halsotext():
    """'Live Nation SE 121 · spelning.se 1 455 · VEGA ⚠ gick inte att läsa ...'"""
    delar = []
    for namn, n, varning in halsorad():
        tal = f"{n:,}".replace(",", " ") if n is not None else ""
        delar.append(f"{namn} {tal} ⚠ {varning}".replace("  ", " ") if varning else f"{namn} {tal}")
    return " · ".join(delar)


def skriv_mejl_html():
    """Nyhetsbrevet som HTML (utseendet i nyhetsbrev.py). Går det inte att bygga skickas textlistan som ärende
    i stället (uppdatera.yml); uppdateringen ska inte stanna för ett mejls skull."""
    if not os.path.exists(AVISERING_JSON):
        return None
    try:
        d = las(AVISERING_JSON)
        html = bygg_html(d, las(KAL), favoriter(), IDAG, halsorad())
    except Exception as e:
        print(f"Kunde inte bygga nyhetsbrevet: {e!r}", file=sys.stderr)
        return None
    with open(AVISERING_HTML, "w", encoding="utf-8") as f:
        f.write(html)
    return len(d["sv"]) + len(d["fav"])


def kallor_farska(max_timmar=3):
    """True om kallor.json hämtades nyligen, t.ex. av spotapi-jobbet i samma körning (då görs inte
    de fem minuternas hämtning om). Annars False och allt hämtas som förut."""
    k = las(KALLOR)
    try:
        ålder = dt.datetime.now() - dt.datetime.fromisoformat(k["hamtad"])
    except (KeyError, TypeError, ValueError):
        return False
    return bool(k.get("evenemang")) and dt.timedelta(0) <= ålder < dt.timedelta(hours=max_timmar)




def ta_bort_icke_rock(nya_band):
    """Tar bort band som lades in i den här körningen men vars genre (efter berikningen) tydligt inte är
    rock/metal. Favoriter rörs aldrig. Banden läggs i uteslut_band så de inte kommer tillbaka."""
    kal, regler, fav = las(KAL), las(REGLER), favoriter()
    bort = [b for b in sorted(set(nya_band))
            if norm(b) not in fav and ar_icke_rock(kal["GN"].get(b), regler)]
    if not bort:
        return []
    for b in bort:
        kal["C"] = [c for c in kal["C"] if c["a"] != b]
        for m in kal.values():
            if isinstance(m, dict):
                m.pop(b, None)
        regler.setdefault("uteslut_band", []).append(b)
        print(f"Borttagen (genre ej rock/metal): {b}")
    skriv(KAL, kal)
    skriv(REGLER, regler)
    return bort


def cmd_auto(args):
    """Hela uppdateringen utan att fråga: hämta, status, rapport, lägg in alla kandidater
    (gränsfall också), hoppa över festivalspelningar, berika och bygg. Körs av GitHub Actions."""
    for fil in (AVISERING, AVISERING_JSON, AVISERING_HTML):
        if os.path.exists(fil):
            os.remove(fil)
    spara_ogiltiga()
    if not kallor_farska():
        mat_steg("Källhämtning", cmd_hamta, args)
    k = las(KALLOR)
    nya_band = []
    ovanligt = [f"{n}: {v}" for n, _, v in halsorad() if v and v.startswith("ovanligt få")]  # ger få träffar utan att kasta fel
    skriv_larm(k["fel"] + k.get("fest_fel", []) + ovanligt)
    # Fungerande källor får bidra även när andra fallerar: tillägget bara lägger till, och inget i kalendern tas bort
    # för att en källa saknas. Bara när ingen källa gav något görs inget.
    if not k["evenemang"]:
        print("Ingen källa gick att hämta. Lägger inte till något den här gången.", file=sys.stderr)
    else:
        mat_steg("Biljettstatus", cmd_status, args)
        mat_steg("Urval och rapport", cmd_rapport, args)
        kand = las(KAND, [])
        fest = [c["id"] for c in kand if FESTIVALORD.search(f"{c['namn']} {c['arena']}")]
        med = [c["id"] for c in kand if c["id"] not in fest]
        if fest:
            cmd_hoppa(fest)
        if med:
            redan = mat_steg("Lägg till konserter", cmd_lagg_till, med)
            med = [i for i in med if i not in redan]  # räknas och mejlas inte som nya
        nya_band = [c["band"][0] for c in kand if c["id"] in med]
        with open(RAPPORT, "a", encoding="utf-8") as f:
            f.write(f"\n## Körning {dt.datetime.now().isoformat(timespec='minutes')}\n\n"
                    f"Inlagda automatiskt: {len(med)}. Festivalspelningar som hoppades över: {len(fest)}.\n")
            for c in kand:
                if c["id"] in med:
                    f.write(f"- {c['datum']} {c['band'][0]}, {c['stad']} ({c['arena']})\n")
        fore = festivalbild(las(KAL))
        nya_f, uppd_f = mat_steg("Festivaler", cmd_festivaler, args)
        fest_nytt = festivalnytt(fore, las(KAL))
        with open(RAPPORT, "a", encoding="utf-8") as f:
            f.write(f"Nya festivaler: {', '.join(nya_f) or 'inga'}. Utökad line-up: {', '.join(uppd_f) or 'ingen'}.\n")
        skriv_avisering(kand, med, fest_nytt)
    mat_steg("Berikning totalt", cmd_berika, args)
    if k.get("evenemang"):
        borttagna = ta_bort_icke_rock([kanon(las(KAL), x) for x in nya_band])
        ta_bort_ur_aviseringen(borttagna)
        for b in borttagna:
            with open(RAPPORT, "a", encoding="utf-8") as f:
                f.write(f"Genren visade att {b} inte är rock/metal, så bandet togs bort igen.\n")
    mat_steg("Fokusbilder", cmd_fokusbild, args)
    mat_steg("Bygg data.js", cmd_bygg, args)
    mat_steg("Nyhetsbrev", skriv_mejl_html)


def cmd_testmejl(_args):
    """Skickar ett testmejl med riktiga poster ur kalendern (för att prova Resend och mallen)."""
    nyckel_, till = os.environ.get("RESEND_API_KEY"), os.environ.get("MAIL_TILL")
    if not nyckel_ or not till:
        sys.exit("Saknar hemligheten RESEND_API_KEY eller MAIL_TILL i repots inställningar.")
    kal = las(KAL)
    fav = favoriter()
    sv = [c for c in kal["C"] if c["co"] == "Sverige"]

    def post(c, status="Till salu"):
        return {"datum": c["i"], "band": [c["a"]], "alla": [c["a"]], "stad": c["c"], "arena": c["v"],
                "land": "Sverige", "status": status, "pris": None, "lank": c["u"]}
    favposter = [post(c) for c in sv if norm(c["a"]) in fav][:3]
    ovriga = [post(c) for c in sv if norm(c["a"]) not in fav][:3]
    fest = festivalnytt({f["n"]: f["b"][:-3] for f in kal["F"][1:2]}, {"F": kal["F"][:2]})
    skriv(AVISERING_JSON, {"fav": favposter, "sv": ovriga, "fest": fest["nya"], "uppd": fest["uppd"]})
    skriv_mejl_html()
    body = {"from": "Riffkalendern – Nyhetsbrev <onboarding@resend.dev>", "to": [till],
            "subject": "TESTMEJL: Nytt i kalendern",
            "html": open(AVISERING_HTML, encoding="utf-8").read()}
    req = urllib.request.Request("https://api.resend.com/emails", data=json.dumps(body).encode(),
                                 headers={"Authorization": f"Bearer {nyckel_}", "Content-Type": "application/json",
                                          "User-Agent": "konsertkalender"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            print("Resend svarade", r.status, r.read().decode()[:200])
    except urllib.error.HTTPError as e:
        sys.exit(f"Resend svarade {e.code}: {e.read().decode()[:400]}")
    finally:
        for fil in (AVISERING_JSON, AVISERING_HTML):
            if os.path.exists(fil):
                os.remove(fil)
