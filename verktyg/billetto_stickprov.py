"""Läs ett litet stickprov med kalenderns Billetto-källa."""
import json
import os
from urllib.parse import urlsplit
from urllib.request import build_opener
from unittest.mock import patch

import kallor


def stickprov():
    opener = build_opener(kallor._IngenOmdirigering)
    oppna = opener.open
    antal = {}

    def begransad_oppning(req, timeout):
        url = urlsplit(req.full_url)
        if url.scheme != "https" or url.netloc not in {"billetto.se", "billetto.dk"}:
            raise ValueError("Oväntad Billetto-adress")
        antal[url.netloc] = antal.get(url.netloc, 0) + 1
        if antal[url.netloc] > 2:
            from io import BytesIO
            return BytesIO(b'{"data":[]}')
        return oppna(req, timeout=timeout)

    opener.open = begransad_oppning
    with patch("urllib.request.build_opener", return_value=opener):
        return kallor.hamta_billetto({})


def rapportera(poster):
    print(f"::notice::Spelningar efter källfilter {len(poster)}, med bandfält {sum(bool(p['band']) for p in poster)}")
    valda = []
    for post in sorted(poster, key=lambda p: not p["band"]):
        if any(p["namn"] == post["namn"] for p in valda):
            continue
        valda.append(post)
        rad = {k: post[k] for k in ("namn", "band", "datum", "arena", "stad", "land", "genrer")}
        text = json.dumps(rad, ensure_ascii=False)
        for namn in ("BILLETTO_API_KEY", "BILLETTO_API_SECRET"):
            if os.getenv(namn):
                text = text.replace(os.environ[namn], "***")
        print("::notice::" + text.replace("%", "%25").replace("\n", "%0A").replace("\r", "%0D"))
        if len(valda) == 3:
            break


if __name__ == "__main__":
    rapportera(stickprov())
