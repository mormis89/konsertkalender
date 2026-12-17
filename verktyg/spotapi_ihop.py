#!/usr/bin/env python3
"""Slår ihop delarna från de parallella SpotAPI-jobben (spotapi_hamta.py med SPOTAPI_DEL=i/N) till en
spotapi.json med samma form som när ett enda jobb körde allt.

Användning: python3 verktyg/spotapi_ihop.py utfil del1.json del2.json ...
Del som saknas eller är trasig hoppas över; banden i den delen får då reservkällorna (Deezer m.fl.) den
här gången, precis som när hela SpotAPI-jobbet föll förut. Finns ingen giltig del alls skrivs en fil utan
"band", och uppdateringen använder reservkällorna."""
import json, sys


def ihop(delar):
    ut = {"band": {}, "sok": {}, "spellistor": {}, "statistik": {}}
    giltiga = 0
    for d in delar:
        if not isinstance(d, dict) or d.get("band") is None:
            continue
        giltiga += 1
        ut["datum"] = max(ut.get("datum", ""), d.get("datum") or "")
        ut["kalla"] = d.get("kalla") or "spotapi"
        ut["band"].update(d["band"])
        ut["sok"].update(d.get("sok") or {})
        ut["spellistor"].update(d.get("spellistor") or {})
        ut["ogiltiga"] = sorted(set(ut.get("ogiltiga", [])) | set(d.get("ogiltiga") or []))
        st = d.get("statistik") or {}
        for k in ("band_efterfragade", "band_klara", "fel"):
            ut["statistik"][k] = ut["statistik"].get(k, 0) + (st.get(k) or 0)
        for k in ("nya", "uppdateringar", "hoppade_over"):  # lika i alla delar (gäller hela listan)
            ut["statistik"].setdefault(k, st.get(k, 0))
    ut["statistik"]["delar_giltiga"] = giltiga
    ut["statistik"]["delar_totalt"] = len(delar)
    return ut if giltiga else {"fel": "ingen giltig del från SpotAPI-jobben", "statistik": ut["statistik"]}


def main(argv):
    ut_fil, filer = argv[1], argv[2:]
    delar = []
    for f in filer:
        try:
            with open(f, encoding="utf-8") as fh:
                delar.append(json.load(fh))
        except Exception as e:  # noqa: BLE001
            print(f"  {f}: kunde inte läsas ({type(e).__name__}); hoppas över")
            delar.append(None)
    ut = ihop(delar)
    with open(ut_fil, "w", encoding="utf-8") as fh:
        json.dump(ut, fh, ensure_ascii=False)
    st = ut.get("statistik", {})
    print(f"Slog ihop {st.get('delar_giltiga', 0)} av {len(delar)} delar: {len(ut.get('band', {}))} band, "
          f"{len(ut.get('sok', {}))} sökträffar, {len(ut.get('spellistor', {}))} festivaler -> {ut_fil}")


if __name__ == "__main__":
    main(sys.argv)
