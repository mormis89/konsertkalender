"""Isolerat lästest av Billettos publika eventlistor."""
import json
import os
import re
import time
from collections import Counter
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener


class IngenOmdirigering(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # Skicka aldrig nyckelparet vidare till en annan URL.
        return None


def evenemangsposter(svar):
    poster = svar
    if isinstance(svar, dict):
        poster = svar.get("events", svar.get("data"))
        if isinstance(poster, dict):
            poster = poster.get("events")
    if not isinstance(poster, list) or not all(isinstance(p, dict) for p in poster):
        raise ValueError("Okänt svarsformat")

    return poster


def sammanfatta(poster):
    falt = {namn for p in poster for namn in p if re.fullmatch(r"[a-zA-Z_][a-zA-Z0-9_]{0,63}", namn)}
    arrangorer = set()
    land = Counter()
    for post in poster:
        arrangor = post.get("organizer") or post.get("organiser")
        identitet = post.get("organizer_id") or post.get("organiser_id")
        if isinstance(arrangor, dict):
            identitet = identitet or arrangor.get("id")
        if isinstance(identitet, (int, str)) and identitet:
            arrangorer.add(str(identitet))

        plats = post.get("venue")
        adress = plats.get("address") if isinstance(plats, dict) else None
        kallor = (post, plats, adress, post.get("address"))
        kod = next(
            (k.get("country_code") or k.get("country") for k in kallor
             if isinstance(k, dict) and (k.get("country_code") or k.get("country"))),
            None,
        )
        if isinstance(kod, dict):
            kod = kod.get("code")
        land[kod.upper() if isinstance(kod, str) and kod.upper() in {"SE", "DK"} else "övrigt/okänt"] += 1

    return {
        "evenemang": len(poster),
        "fält": sorted(falt),
        "unika_arrangörs_id": len(arrangorer),
        "flera_arrangörer": True if len(arrangorer) > 1 else None,
        "land_enligt_svar": {kod: land[kod] for kod in ("SE", "DK", "övrigt/okänt")},
    }


def spelningsexempel(poster):
    """Välj en möjlig rock- eller metalspelning ur de publika posterna."""
    for post in poster:
        titel = post.get("title") or post.get("name")
        if not isinstance(titel, str) or not titel.strip():
            continue
        kategorier = [post.get(namn) for namn in ("category", "categories", "tags")]
        soktext = " ".join((titel, json.dumps(kategorier, ensure_ascii=False)))
        if not re.search(r"\b(rock|metal|hardrock|hårdrock|heavy metal|punk)\b", soktext, re.I):
            continue
        datumfalt = (
            "startdate", "start_date", "start_time", "starts_at", "start_at",
            "start_datetime", "start_date_time", "startDate", "startDateTime",
            "startTime", "startsAt", "start", "date",
        )
        datum = next(
            (f"{post[namn][:10]} via {namn}" for namn in datumfalt
             if isinstance(post.get(namn), str) and re.match(r"^\d{4}-\d{2}-\d{2}", post[namn])),
            None,
        )
        if datum is None:
            falt = sorted(namn for namn in post if re.fullmatch(r"[a-zA-Z_][a-zA-Z0-9_]{0,40}", namn))
            datum = "datum saknas, fält " + ", ".join(falt)[:110]
        return f"{' '.join(titel.split())[:100]} ({datum})"
    return "Ingen möjlig rock- eller metalspelning bland de returnerade posterna"


def testa(doman, nyckelpar):
    exempel = "Inget exempel vid API-fel"
    start = time.monotonic()
    resultat = {"domän": doman, "http_status": None}
    try:
        begaran = Request(
            f"https://{doman}/api/v3/public/events?limit=100",
            headers={"Api-Keypair": nyckelpar, "Accept": "application/json"},
        )
        with build_opener(IngenOmdirigering()).open(begaran, timeout=30) as svar:
            resultat["http_status"] = svar.status
            innehall = svar.read(5_000_001)
        resultat["svarstid_ms"] = round((time.monotonic() - start) * 1000)
        if len(innehall) > 5_000_000:
            raise ValueError("För stort svar")
        poster = evenemangsposter(json.loads(innehall))
        resultat.update(sammanfatta(poster))
        exempel = spelningsexempel(poster)
    except HTTPError as fel:
        resultat["http_status"] = fel.code
        resultat["fel"] = "HTTP-fel"
        fel.close()
    except (URLError, OSError):
        resultat["fel"] = "Nätverksfel eller timeout"
    except ValueError:
        resultat["fel"] = "Kunde inte tolka svaret"

    resultat.setdefault("svarstid_ms", round((time.monotonic() - start) * 1000))
    # Filtrera även fältnamn eftersom de kommer från ett externt svar.
    utskrift = json.dumps(resultat, ensure_ascii=False)
    for hemlighet in nyckelpar.split(":", 1):
        exempel = exempel.replace(hemlighet, "[maskerat]")
        utskrift = utskrift.replace(hemlighet, "[maskerat]")
    print(utskrift)
    sammanstallning = (
        f"HTTP {resultat['http_status']}, {resultat['svarstid_ms']} ms, "
        f"{resultat.get('evenemang', '?')} event, "
        f"{resultat.get('unika_arrangörs_id', '?')} arrangörs-ID"
    )
    if utdata := os.getenv("GITHUB_OUTPUT"):
        with open(utdata, "a", encoding="utf-8") as fil:
            print(f"{doman[-2:]}={sammanstallning} · {exempel}", file=fil)
    return "fel" not in resultat


def main():
    nyckel = os.getenv("BILLETTO_API_KEY")
    hemlighet = os.getenv("BILLETTO_API_SECRET")
    if not nyckel or not hemlighet:
        print("Billetto-nyckelparet saknas i körmiljön.")
        return 1
    resultat = [testa(doman, f"{nyckel}:{hemlighet}") for doman in ("billetto.dk", "billetto.se")]
    return 0 if all(resultat) else 1


if __name__ == "__main__":
    raise SystemExit(main())
