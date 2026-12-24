"""Mejl/avisering och hela uppdateringen (cmd_auto)."""
import datetime as dt
import json
import os
import re
import sys
import urllib.error, urllib.parse, urllib.request
from grund import mat_steg, DATA, IDAG, KAL, KALLOR, KAND, RAPPORT, REGLER, ar_icke_rock, favoriter, huvudband, las, norm, skriv, svdatum
from kallor import cmd_hamta, halsorad
from rapport import cmd_hoppa, cmd_lagg_till, cmd_rapport, kanon
from bandinfo import spara_ogiltiga
from berika import cmd_berika, cmd_festivaler, cmd_status
from bygg import cmd_bygg
from fokusbild import cmd_fokusbild


FESTIVALORD = re.compile(r"festival|\bfest\b|open air|openair|fest$", re.I)


AVISERING = os.path.join(DATA, "nya-i-sverige.md")
AVISERING_JSON = os.path.join(DATA, "nya-i-sverige.json")
AVISERING_HTML = os.path.join(DATA, "nya-i-sverige.html")
SAJT = "https://mormis89.github.io/konsertkalender/"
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






def skriv_avisering(kand, med, nya_f):
    """Text till mejlet om nya konserter och festivaler i Sverige. Ingen fil om inget är nytt."""
    for fil in (AVISERING, AVISERING_JSON, AVISERING_HTML):
        if os.path.exists(fil):
            os.remove(fil)
    sv = [c for c in kand if c["id"] in med and c["land"] == "Sverige"]
    fav = favoriter()
    favnya = [c for c in kand if c["id"] in med and any(norm(b) in fav for b in c["band"])]
    if not sv and not nya_f and not favnya:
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
    if nya_f:
        rader += ["**Nya festivaler**", ""] + [f"- {f}" for f in nya_f] + [""]
    rader.append("Hela kalendern: https://mormis89.github.io/konsertkalender/")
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
        "fest": list(nya_f)})


VECKODAG = ["MÅNDAG", "TISDAG", "ONSDAG", "TORSDAG", "FREDAG", "LÖRDAG", "SÖNDAG"]
MANAD_LANG = ["JANUARI", "FEBRUARI", "MARS", "APRIL", "MAJ", "JUNI", "JULI", "AUGUSTI", "SEPTEMBER",
              "OKTOBER", "NOVEMBER", "DECEMBER"]


def _h(t):
    return (str(t or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;"))


def bandbild_url(kal, band):
    """Absolut bildadress till mejlet: Spotify 640 px i första hand, annars bilden på sajten."""
    hb = huvudband(band)
    for namn in (band, hb):
        if kal["IMG"].get(namn):
            return "https://i.scdn.co/image/" + kal["IMG"][namn].replace("ab6761610000f178", "ab6761610000e5eb")
    for namn in (band, hb):
        ib = kal["IB"].get(namn)
        if ib:
            return ib if ib.startswith("http") else SAJT + ib
    return None


def biljettkort(kal, c, favorit=False):
    d = dt.date.fromisoformat(c["datum"])
    namn = ", ".join(c["band"])
    bild = bandbild_url(kal, c["band"][0])
    support = [b for b in c["alla"] if b not in c["band"]]
    rad2 = _h(f"{c['arena']}, {c['stad']}") + ("" if c["land"] == "Sverige" else _h(f", {c['land']}"))
    status = c["status"]
    bricka = ""
    if status == "Slutsålt":
        bricka = '<span style="background:#3a424b;color:#f2f2f2;font-size:11px;font-weight:700;padding:2px 7px;border-radius:6px">SLUTSÅLT</span> '
    elif favorit:
        bricka = '<span style="background:#ffe9a8;color:#111111;font-size:11px;font-weight:700;padding:2px 7px;border-radius:6px">&#9733; FAVORIT</span> '
    bildcell = (f'<td width="88" valign="middle" style="padding:12px 0 12px 14px"><img src="{_h(bild)}" width="76" height="76" alt="" '
                f'style="display:block;width:76px;height:76px;border-radius:10px;object-fit:cover;background:#2c323a"></td>') if bild else ""
    return f"""
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#252a31;border:1px solid #3a424b;border-radius:14px;border-collapse:separate;margin:0 0 12px">
<tr>
<td width="86" valign="middle" align="center" style="background:#e0652f;color:#ffffff;border-radius:13px 0 0 13px;border-right:2px dashed #252a31;padding:12px 6px;font-family:'Bricolage Grotesque',system-ui,-apple-system,'Segoe UI',Arial,sans-serif">
<div style="font-size:10px;font-weight:700;letter-spacing:.06em">{VECKODAG[d.weekday()]}</div>
<div style="font-size:30px;font-weight:800;line-height:1.1">{d.day}</div>
<div style="font-size:10px;font-weight:700;letter-spacing:.04em">{MANAD_LANG[d.month - 1]} {d.year}</div>
</td>
{bildcell}
<td valign="middle" style="padding:12px 14px;font-family:'Bricolage Grotesque',system-ui,-apple-system,'Segoe UI',Arial,sans-serif;color:#f2f2f2">
<div style="margin:0 0 3px">{bricka}</div>
<div style="font-size:18px;font-weight:800;line-height:1.25">{_h(namn)}</div>
<div style="font-size:13px;color:#b4bcc6;margin-top:2px">{rad2}</div>
{f'<div style="font-size:12px;color:#b4bcc6;margin-top:2px">Support: {_h(", ".join(support))}</div>' if support else ""}
{f'<div style="font-size:12px;color:#b4bcc6;margin-top:2px">Från {_h(c["pris"])}</div>' if c.get("pris") else ""}
<div style="margin-top:10px"><a href="{_h(c['lank'])}" style="display:inline-block;background:#e0652f;color:#ffffff;text-decoration:none;font-weight:700;font-size:13px;padding:8px 14px;border-radius:9px">Till biljetter &rsaquo;</a></div>
</td>
</tr>
</table>"""


def herokort(kal, c, favorit=False):
    """Stort bildkort överst i nyhetsbrevet: bred bild (beskuren med overflow, funkar även i Gmail), datumbricka, namn och knapp."""
    d = dt.date.fromisoformat(c["datum"])
    namn = ", ".join(c["band"])
    bild = bandbild_url(kal, c["band"][0])
    rad2 = _h(f"{c['arena']}, {c['stad']}") + ("" if c["land"] == "Sverige" else _h(f", {c['land']}"))
    ff = "font-family:'Bricolage Grotesque',system-ui,-apple-system,'Segoe UI',Arial,sans-serif"
    ff_teko = "font-family:Teko,'Arial Narrow',Impact,Arial,sans-serif"
    bricka = "&#9733; FAVORIT" if favorit else "NY KONSERT"
    bildrad = (f'<tr><td style="background:#2c323a;border-radius:15px 15px 0 0;font-size:0;line-height:0"><div style="height:250px;overflow:hidden;border-radius:15px 15px 0 0">'
               f'<img src="{_h(bild)}" width="580" alt="" style="display:block;width:100%;height:auto;margin-top:-60px"></div></td></tr>') if bild else ""
    return f"""
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#252a31;border:1px solid #3a424b;border-top:3px solid #e0652f;border-radius:16px;border-collapse:separate;margin:0 0 16px">
{bildrad}
<tr><td style="padding:18px 20px 20px;{ff};color:#f2f2f2">
<div style="margin:0 0 8px"><span style="background:#e0652f;color:#ffffff;font-size:11px;font-weight:800;letter-spacing:.06em;padding:3px 9px;border-radius:6px">{bricka}</span>
<span style="font-size:13px;font-weight:700;color:#f0a07c;margin-left:8px">{VECKODAG[d.weekday()]} {d.day} {MANAD_LANG[d.month - 1]} {d.year}</span></div>
<div style="{ff_teko};font-size:42px;font-weight:600;line-height:1;text-transform:uppercase;color:#f2f2f2">{_h(namn)}</div>
<div style="font-size:14px;color:#b4bcc6;margin-top:6px">{rad2}</div>
{f'<div style="font-size:13px;color:#b4bcc6;margin-top:2px">Från {_h(c["pris"])}</div>' if c.get("pris") else ""}
<div style="margin-top:16px"><a href="{_h(c['lank'])}" style="display:inline-block;background:#e0652f;color:#ffffff;text-decoration:none;font-weight:800;font-size:15px;padding:12px 24px;border-radius:10px">Till biljetter &rsaquo;</a></div>
</td></tr>
</table>"""


def halsotext(html=False):
    """'Live Nation SE 121 · spelning.se 1 455 · VEGA ⚠ gick inte att läsa ...'"""
    delar = []
    for namn, n, varning in halsorad():
        tal = f"{n:,}".replace(",", " ") if n is not None else ""
        if varning:
            t = f"{namn} {tal} ⚠ {varning}".replace("  ", " ")
            delar.append(f'<b style="color:#f0a07c">{_h(t)}</b>' if html else t)
        else:
            delar.append(_h(f"{namn} {tal}") if html else f"{namn} {tal}")
    return " &middot; ".join(delar) if html else " · ".join(delar)


def halsoruta():
    """Liten ruta längst ner i nyhetsbrevet: hur många evenemang varje källa gav."""
    if not halsorad():
        return ""
    varnar = any(v for _, _, v in halsorad())
    return (f'<tr><td style="padding:14px 4px 0;font-family:system-ui,-apple-system,\'Segoe UI\',Arial,sans-serif;'
            f'font-size:12px;color:#b4bcc6;line-height:1.6;text-align:center">'
            f'<b>{"Kolla källorna" if varnar else "Alla källor svarade"}:</b> {halsotext(True)}</td></tr>')


def rubrik(text, under=""):
    return (f'<h2 style="font-family:system-ui,-apple-system,\'Segoe UI\',Arial,sans-serif;font-size:22px;color:#f2f2f2;margin:26px 0 4px">{text}</h2>'
            + (f'<p style="font-family:system-ui,-apple-system,\'Segoe UI\',Arial,sans-serif;font-size:13px;color:#b4bcc6;margin:0 0 12px">{under}</p>' if under else ""))


def skriv_mejl_html():
    """Nyhetsbrevet som HTML (tabeller och inline-stil, så att det ser likadant ut i Gmail, Outlook och mobilen)."""
    if not os.path.exists(AVISERING_JSON):
        return None
    d = las(AVISERING_JSON)
    kal = las(KAL)
    antal = len(d["sv"]) + len(d["fav"])
    delar = []
    # Stort bildkort överst: första favoriten, annars första nya konserten (helst en som har bild)
    kandidater = [(c, True) for c in d["fav"]] + [(c, False) for c in d["sv"]]
    hjalte = next((k for k in kandidater if bandbild_url(kal, k[0]["band"][0])), kandidater[0] if kandidater else None)
    if hjalte:
        delar.append(herokort(kal, hjalte[0], hjalte[1]))
    favrest = [c for c in d["fav"] if not (hjalte and c is hjalte[0])]
    svrest = [c for c in d["sv"] if not (hjalte and c is hjalte[0])]
    if favrest:
        delar.append(rubrik("&#9733; Fler med dina favoritband", "Nya spelningar med band du lyssnar mest på."))
        delar += [biljettkort(kal, c, True) for c in favrest]
    if svrest:
        n = len(d["sv"])
        delar.append(rubrik(f"{n} {'ny konsert' if n == 1 else 'nya konserter'} i Sverige", "Sorterat på datum."))
        delar += [biljettkort(kal, c) for c in svrest]
    if d["fest"]:
        delar.append(rubrik("Nya festivaler"))
        delar.append('<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#252a31;border:1px dashed #e0652f;border-radius:12px"><tr><td style="padding:12px 16px;font-family:system-ui,-apple-system,\'Segoe UI\',Arial,sans-serif;font-size:15px;color:#f2f2f2;line-height:1.7">'
                     + "<br>".join(f"&#127914; {_h(f)}" for f in d["fest"]) + "</td></tr></table>")
    datum = svdatum(IDAG.isoformat())
    ingress = []
    if d["fav"]:
        ingress.append(f"{len(d['fav'])} med dina favoritband")
    if d["sv"]:
        ingress.append(f"{len(d['sv'])} nya i Sverige")
    if d["fest"]:
        ingress.append(f"{len(d['fest'])} nya festivaler")
    html = f"""<!doctype html><html lang="sv"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="dark"><meta name="supported-color-schemes" content="dark"><link href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:wght@400;700;800&amp;family=Teko:wght@500;600&amp;display=swap" rel="stylesheet"><title>Riffkalendern – Nyhetsbrev</title></head>
<body bgcolor="#1a1d22" style="margin:0;padding:0;background:#1a1d22">
<div style="display:none;max-height:0;overflow:hidden">{_h(", ".join(ingress))}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#1a1d22"><tr><td align="center" style="padding:20px 10px">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:620px">
<tr><td style="background:#12141a;border:1px solid #3a424b;border-bottom:3px solid #e0652f;border-radius:16px;padding:22px 24px;font-family:'Bricolage Grotesque',system-ui,-apple-system,'Segoe UI',Arial,sans-serif;color:#f2f2f2">
<div style="font-family:Teko,'Arial Narrow',Impact,Arial,sans-serif;font-size:44px;font-weight:600;line-height:.95;letter-spacing:.02em;text-transform:uppercase;color:#f2f2f2">RIFF<span style="color:#e0652f">KALENDERN</span></div>
<div style="font-size:12px;font-weight:800;letter-spacing:.12em;color:#e0652f;margin-top:12px">NYHETSBREV</div>
<div style="font-size:18px;font-weight:800;margin-top:4px">Nytt i kalendern</div>
<div style="font-size:14px;margin-top:4px;color:#b4bcc6">{_h(datum)} &middot; {_h(", ".join(ingress))}</div>
</td></tr>
<tr><td style="padding:16px 2px 0">{"".join(delar)}</td></tr>
<tr><td align="center" style="padding:22px 0 8px"><a href="{SAJT}" style="display:inline-block;background:#e0652f;color:#ffffff;text-decoration:none;font-family:'Bricolage Grotesque',system-ui,-apple-system,'Segoe UI',Arial,sans-serif;font-weight:700;font-size:15px;padding:12px 22px;border-radius:11px">Öppna hela kalendern &rsaquo;</a></td></tr>
{halsoruta()}
<tr><td align="center" style="padding:8px 0 0;font-family:'Bricolage Grotesque',system-ui,-apple-system,'Segoe UI',Arial,sans-serif;font-size:11px;color:#b4bcc6">Skickas automatiskt när något nytt har lagts till.</td></tr>
</table></td></tr></table></body></html>"""
    with open(AVISERING_HTML, "w", encoding="utf-8") as f:
        f.write(html)
    return antal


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
        nya_f, uppd_f = mat_steg("Festivaler", cmd_festivaler, args)
        with open(RAPPORT, "a", encoding="utf-8") as f:
            f.write(f"Nya festivaler: {', '.join(nya_f) or 'inga'}. Utökad line-up: {', '.join(uppd_f) or 'ingen'}.\n")
        skriv_avisering(kand, med, nya_f)
    mat_steg("Berikning totalt", cmd_berika, args)
    if k.get("evenemang"):
        for b in ta_bort_icke_rock([kanon(las(KAL), x) for x in nya_band]):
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
    skriv(AVISERING_JSON, {"fav": favposter, "sv": ovriga, "fest": ["Exempelfestivalen"]})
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
