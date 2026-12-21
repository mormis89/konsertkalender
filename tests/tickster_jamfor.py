"""Skrivskyddad jämförelse mot kalendern. Osäkra träffar förblir kandidater."""

import collections
import itertools
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

ROT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROT / "verktyg"))
from grund import TRIBUTE_ORD, norm
from kvalitet import event_id


def ordlista(namn):
    return tuple(norm(t) for t in re.findall(r"[^\W_]+", namn) if norm(t))


def innehaller(titel, artist):
    namn = ordlista(artist)
    ord_ = ordlista(titel)
    return bool(
        namn
        and len("".join(namn)) >= 4
        and any(
            ord_[i : i + len(namn)] == namn for i in range(len(ord_) - len(namn) + 1)
        )
    )


def klassificera(kod, lank, post, kalender):
    datum = urlsplit(lank).path.split("/")[5]
    titel = " ".join(post.get("titel", "").split())
    plats = " ".join(post.get("plats", "").split())
    biljett = post.get("biljett", "")
    if not titel or not plats:
        return "saknad metadata"
    ort = plats.rsplit(",", 1)[-1].strip()
    mojlig = []
    for e in kalender:
        u = e.get("u", "")
        if event_id(u) == ("tickster", kod) or (u and u in (biljett, lank)):
            return "samma biljett"
        if e.get("i") != datum:
            continue
        namn = e.get("a") or e.get("n") or ""
        stad = e.get("c") or e.get("pl", "").rsplit(",", 1)[-1].strip()
        if norm(stad) != norm(ort):
            continue
        if norm(titel) == norm(namn):
            mojlig.append("samma namn/dag/ort")
        elif innehaller(titel, namn) and bool(TRIBUTE_ORD.search(titel)) == bool(
            TRIBUTE_ORD.search(namn)
        ):
            mojlig.append("möjlig namnträff")
    for klass in ("samma namn/dag/ort", "möjlig namnträff"):
        if klass in mojlig:
            return klass
    return "ej matchad"


def minsta_taggurval(resultat, sidantal, mal):
    """Minimera antalet listanrop för att behålla all observerad täckning."""
    if not mal:
        return (), 0
    taggar = [t for t, ids in resultat.items() if ids & mal]
    bast = (sum(sidantal[t] for t in taggar), tuple(taggar))
    for n in range(1, len(taggar) + 1):
        for val in itertools.combinations(taggar, n):
            kostnad = sum(sidantal[t] for t in val)
            if (kostnad, len(val)) >= (bast[0], len(bast[1])):
                continue
            if mal <= set().union(*(resultat[t] for t in val)):
                bast = (kostnad, val)
    return bast[1], bast[0]


def rapport(resultat, sidantal, lankar, poster):
    kal = json.loads((ROT / "kalender.json").read_text())
    kalender = kal["C"] + kal["F"]
    klasser = {
        k: klassificera(k, lank, poster.get(k, {}), kalender)
        for k, lank in lankar.items()
    }
    print("KALENDER", len(kal["C"]), "konserter", len(kal["F"]), "festivaler")
    print("MATCHNING", dict(collections.Counter(klasser.values())))
    for tagg, ids in resultat.items():
        andra = set().union(*(v for t, v in resultat.items() if t != tagg))
        print(
            "UTDELNING",
            tagg,
            "sidor",
            sidantal[tagg],
            "ensamma",
            len(ids - andra),
            "ej matchade",
            sum(klasser[k] == "ej matchad" for k in ids),
        )
    alla = set(klasser)
    omatchade = {k for k in alla if klasser[k] == "ej matchad"}
    for etikett, mal in (("alla", alla), ("ej-matchade", omatchade)):
        print("MINSTA", etikett, minsta_taggurval(resultat, sidantal, mal))
    for kod in sorted(omatchade):
        p = poster[kod]
        print(
            "KANDIDAT",
            json.dumps(
                {
                    "kod": kod,
                    "titel": " ".join(p["titel"].split()),
                    "plats": " ".join(p["plats"].split()),
                    "datum": urlsplit(lankar[kod]).path.split("/")[5],
                    "taggar": [t for t, ids in resultat.items() if kod in ids],
                    "url": lankar[kod],
                },
                ensure_ascii=False,
            ),
        )
