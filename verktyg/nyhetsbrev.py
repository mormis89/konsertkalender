"""Nyhetsbrevets utseende: ljus lista med tabeller och inline-stil, så att det går att läsa i Gmail, Outlook och
på mobilen. Ren funktion av nyhetsdatan och kalendern, inga filer eller nätanrop."""
import datetime as dt
from grund import huvudband, norm
from rapport import kanon

SAJT = "https://mormis89.github.io/konsertkalender/"
F = "font-family:-apple-system,'Segoe UI',Roboto,Helvetica,Arial,sans-serif"
BG, KORT, INK, MU, AC, LINJE, GUL, BLA, PH = ("#f3f1ec", "#ffffff", "#1b1c1f", "#5d636b", "#b8440b", "#e6e3dc",
                                              "#f2b705", "#1d6fb8", "#e6e3dc")
MAN = "jan feb mar apr maj jun jul aug sep okt nov dec".split()
MANAD = "januari februari mars april maj juni juli augusti september oktober november december".split()
MAX_DATUM = 4      # fler datum för samma band: tre visas och resten sammanfattas
MAX_BYTE = 100_000  # Gmail klipper mejl över 102 kB
# (rader per favoritlista, band under Nya spelningar, festivaler per del, band per festival), från fylligt till kort
STORLEKAR = ((15, 45, 8, 30), (10, 25, 5, 20), (6, 12, 3, 10))


def h(t):
    return str(t or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def bandbild_url(kal, band):
    """Absolut bildadress: Spotify i första hand, annars bilden på sajten."""
    for namn in (band, huvudband(band)):
        if kal.get("IMG", {}).get(namn):
            return "https://i.scdn.co/image/" + kal["IMG"][namn].replace("ab6761610000f178", "ab6761610000e5eb")
    for namn in (band, huvudband(band)):
        ib = kal.get("IB", {}).get(namn)
        if ib:
            return ib if ib.startswith("http") else SAJT + ib
    return None


def _tabell(rader, stil=""):
    return f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="{stil}">{rader}</table>'


def _bild(kal, band, rund):
    url = bandbild_url(kal, band)
    form = f"width:48px;height:48px;border-radius:{rund}px"
    if url:
        return f'<img src="{h(url)}" width="48" height="48" alt="" style="display:block;{form};object-fit:cover">'
    return (f'<div style="{form};background:{PH};color:{MU};{F};font-size:22px;font-weight:800;line-height:48px;'
            f'text-align:center">{h(band[:1])}</div>')


def _datum(iso, ar):
    d = dt.date.fromisoformat(iso)
    # årtalet bara när det inte går att gissa (mer än ett år fram)
    return f"{d.day} {MAN[d.month - 1]}" + (f" {d.year}" if d.year > ar + 1 else "")


def _rubrik(text, antal, farg):
    return _tabell(f'<tr><td style="{F};font-size:19px;font-weight:800;color:{INK};padding:0 0 8px;'
                   f'border-bottom:3px solid {farg}">{text}<span style="color:{MU};font-size:15px"> &nbsp;{antal}</span>'
                   f'</td></tr>', "margin:34px 0 12px")


def _panel(rader, ram=None):
    kant = f"border:2px solid {ram};" if ram else ""
    return _tabell(f'<tr><td style="padding:0 14px">{_tabell(rader)}</td></tr>',
                   f"background:{KORT};border-radius:12px;border-collapse:separate;margin:0 0 10px;{kant}")


def _linje(forsta):
    return "" if forsta else f"border-top:1px solid {LINJE};"


def _grupper(kal, poster):
    """Spelningarna per band, i datumordning efter bandets första datum."""
    g = {}
    for c in sorted(poster, key=lambda c: c["datum"]):
        g.setdefault(kanon(kal, c["alla"][0]), []).append(c)
    return list(g.items())


def _band(kal, namn, lista, forsta, ar, favoriter):
    """Ett bandblock. favoriter är satt i favoritdelen: då står favoriten först bland förbanden och markeras."""
    visas = lista if len(lista) <= MAX_DATUM else lista[:MAX_DATUM - 1]
    rader = ""
    for c in visas:
        info = [h(c["arena"])]
        if c["land"] != "Sverige":
            info.append(h(c["land"]))
        if c.get("pris"):
            info.append(h(str(c["pris"]).replace("SEK", "kr")))
        if c.get("status") in ("Slutsålt", "Få biljetter kvar"):
            info.append(f'<b style="color:{AC}">{h(c["status"])}</b>')
        rader += (f'<tr><td width="56" valign="top" style="{F};font-size:14px;font-weight:800;color:{AC};padding:4px 8px 4px 0;'
                  f'line-height:20px;white-space:nowrap">{_datum(c["datum"], ar)}</td>'
                  f'<td valign="top" style="{F};padding:4px 0;line-height:20px"><a href="{h(c["lank"])}" style="text-decoration:none">'
                  f'<b style="font-size:15px;color:{INK}">{h(c["stad"])} &rsaquo;</b><br>'
                  f'<span style="font-size:13px;color:{MU}">{" · ".join(info)}</span></a></td></tr>')
    text = _tabell(rader, "margin-top:4px")
    if len(lista) > len(visas):
        rest = lista[len(visas):]
        stader = list(dict.fromkeys(c["stad"] for c in rest))
        text += (f'<div style="margin-top:4px;font-size:13px;line-height:1.45;color:{MU}"><a href="{SAJT}" style="color:{MU};'
                 f'text-decoration:none"><b style="color:{AC}">+ {len(rest)} datum till</b> t.o.m. '
                 f'{_datum(rest[-1]["datum"], ar)}: {h(", ".join(stader[:6]))}{" med flera" if len(stader) > 6 else ""}</a></div>')
    med = list(dict.fromkeys(b for c in lista for b in c["alla"][1:]))
    med.sort(key=lambda b: norm(b) not in favoriter)  # stabil: favoriter först, annars orörd ordning
    under = [h(kal.get("GN", {}).get(namn))]
    if med:
        namnen = [f'<b style="background:#ffe9a3;color:{INK}">&#9733; {h(b)}</b>' if norm(b) in favoriter else h(b) for b in med[:3]]
        under.append("Med " + ", ".join(namnen) + (f" och {len(med) - 3} till" if len(med) > 3 else ""))
    under = " · ".join(x for x in under if x)
    stjarna = '<span style="color:#b98a00">&#9733;</span> ' if norm(namn) in favoriter else ""
    return (f'<tr><td width="60" valign="top" style="{_linje(forsta)}padding:14px 0">{_bild(kal, namn, 24)}</td>'
            f'<td valign="top" style="{_linje(forsta)}padding:13px 0;{F}"><div style="font-size:17px;font-weight:800;color:{INK};'
            f'line-height:1.25">{stjarna}{h(namn)}</div>'
            + (f'<div style="font-size:12px;color:{MU};line-height:1.4">{under}</div>' if under else "")
            + f"{text}</td></tr>")


def _festival(f, favoriter, forsta, lista_rubrik, max_lineup):
    namn = f["band"]
    if len(namn) > max_lineup:
        fav = [b for b in namn if norm(b) in favoriter]
        ovriga = [b for b in namn if norm(b) not in favoriter]
        namn = fav + ovriga[:max(0, max_lineup - len(fav))]

    def spalt(lista):
        return "".join(f'<div style="{F};font-size:14px;line-height:1.7;color:{INK}">'
                       + (f'<b style="background:#ffe9a3">&#9733; {h(b)}</b>' if norm(b) in favoriter else h(b)) + "</div>"
                       for b in lista)
    halva = (len(namn) + 1) // 2
    band = _tabell(f'<tr><td width="50%" valign="top" style="padding-right:8px">{spalt(namn[:halva])}</td>'
                   f'<td valign="top">{spalt(namn[halva:])}</td></tr>') if namn else ""
    if len(f["band"]) > len(namn):
        band += f'<div style="font-size:13px;color:{MU};margin-top:4px">och {len(f["band"]) - len(namn)} till</div>'
    plats = " · ".join(x for x in (f["datum"], f["plats"], "" if f["land"] == "Sverige" else f["land"]) if x)
    return (f'<tr><td style="{_linje(forsta)}padding:14px 0;{F}"><div style="font-size:17px;font-weight:800">'
            f'<a href="{h(f["lank"])}" style="color:{INK};text-decoration:none">{h(f["namn"])} &rsaquo;</a></div>'
            f'<div style="font-size:13px;color:{MU};margin:1px 0 8px">{h(plats)}</div>'
            + (f'<div style="font-size:12px;font-weight:800;color:{BLA};margin-bottom:3px">{lista_rubrik}</div>' if namn else "")
            + f"{band}</td></tr>")


def _antal(n, en, flera):
    return f"{n} {en if n == 1 else flera}"


def bygg_html(d, kal, favoriter, idag, halsa=()):
    """Nyhetsbrevet, kortat så mycket som behövs för att rymmas under Gmails gräns (stora importdagar)."""
    for storlek in STORLEKAR:
        html = _bygg(d, kal, favoriter, idag, halsa, *storlek)
        if len(html.encode()) <= MAX_BYTE:
            break
    return html


def _bygg(d, kal, favoriter, idag, halsa, max_fav, max_band, max_fest, max_lineup):
    """d = {"fav": [spelning], "sv": [spelning], "fest": [festival], "uppd": [festival med bara de nya banden]}.
    halsa = källornas (namn, antal, varning)."""
    ar = idag.year
    nyckel = lambda c: (c["datum"], c["arena"], tuple(c["alla"]))
    favnycklar = {nyckel(c) for c in d["fav"]}
    ovriga = [c for c in d["sv"] if nyckel(c) not in favnycklar]
    nya_fest, uppd = d.get("fest", []), d.get("uppd", [])
    pa_festival = [(b, f) for f in nya_fest + uppd for b in f["band"] if norm(b) in favoriter]
    delar = []
    favgrupper = _grupper(kal, d["fav"])
    if favgrupper or pa_festival:
        delar.append(_rubrik("&#9733; Dina favoriter", len(d["fav"]) + len(pa_festival), GUL))
        if favgrupper:
            delar.append(_panel("".join(_band(kal, b, l, i == 0, ar, favoriter)
                                        for i, (b, l) in enumerate(favgrupper[:max_fav])), GUL))
        if pa_festival:
            delar.append(_panel("".join(
                f'<tr><td width="60" style="{_linje(i == 0)}padding:11px 0">{_bild(kal, kanon(kal, b), 8)}</td>'
                f'<td style="{_linje(i == 0)}padding:11px 0;{F}"><div style="font-size:16px;font-weight:800;color:{INK}">{h(b)}</div>'
                f'<div style="font-size:13px;color:{MU}">Spelar på {h(f["namn"])}, {h(f["datum"])}</div></td></tr>'
                for i, (b, f) in enumerate(pa_festival[:max_fav])), GUL))
    grupper = _grupper(kal, ovriga)
    if grupper:
        visas = grupper[:max_band]
        delar.append(_rubrik("Nya spelningar", len(ovriga), AC))
        delar.append(_panel("".join(_band(kal, b, l, i == 0, ar, frozenset()) for i, (b, l) in enumerate(visas))))
        if len(grupper) > len(visas):
            delar.append(f'<div style="{F};font-size:14px;text-align:center"><a href="{SAJT}" style="color:{AC}">'
                         f'+ {len(grupper) - len(visas)} band till på sajten</a></div>')
    for titel, lista, text in (("Nya festivaler", nya_fest, lambda f: f"Lineup, {len(f['band'])} band"),
                               ("Uppdaterade lineups", uppd, lambda f: _antal(len(f["band"]), "nytt band", "nya band")
                                + f", nu {f['totalt']} totalt")):
        if lista:
            visas = sorted(lista, key=lambda f: not any(norm(b) in favoriter for b in f["band"]))[:max_fest]
            delar.append(_rubrik(titel, len(lista), BLA))
            delar.append(_panel("".join(_festival(f, favoriter, i == 0, text(f), max_lineup) for i, f in enumerate(visas))))
            if len(lista) > len(visas):
                delar.append(f'<div style="{F};font-size:14px;text-align:center"><a href="{SAJT}" style="color:{AC}">'
                             f'+ {len(lista) - len(visas)} festivaler till på sajten</a></div>')

    spelningar = len(favnycklar | {nyckel(c) for c in d["sv"]})
    ingress = [_antal(spelningar, "ny spelning", "nya spelningar")] if spelningar else []
    if nya_fest:
        ingress.append(_antal(len(nya_fest), "ny festival", "nya festivaler"))
    if uppd:
        ingress.append(_antal(len(uppd), "uppdaterad lineup", "uppdaterade lineups"))
    varningar = [f"{n}: {v}" for n, _, v in halsa if v]
    fot = ""
    if halsa:
        fot = (f'<b style="color:{AC}">Kolla källorna:</b> {h(" · ".join(varningar))}' if varningar
               else "Alla källor svarade.")
    datum = f"{idag.day} {MANAD[idag.month - 1]}"
    inre = (f'<div style="{F};font-size:24px;font-weight:900;color:{INK}">RIFF<span style="color:{AC}">KALENDERN</span></div>'
            f'<div style="{F};font-size:14px;color:{MU};margin-top:2px">{datum} · {h(", ".join(ingress))}</div>'
            + "".join(delar)
            + f'<div style="{F};font-size:15px;text-align:center;padding:24px 0 4px"><a href="{SAJT}" style="color:{AC};'
              f'font-weight:700">Hela kalendern</a></div>'
              f'<div style="{F};font-size:12px;text-align:center;color:{MU}">{fot}</div>')
    ram = _tabell(f'<tr><td align="left">{inre}</td></tr>', "max-width:600px")
    return (f'<!doctype html><html lang="sv"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="light">'
            f'<title>Riffkalendern – Nyhetsbrev</title></head>'
            f'<body bgcolor="{BG}" style="margin:0;padding:0;background:{BG}">'
            f'<div style="display:none;max-height:0;overflow:hidden">{h(", ".join(ingress))}</div>'
            + _tabell(f'<tr><td align="center" style="padding:20px 12px">{ram}</td></tr>', f"background:{BG}")
            + "</body></html>")
