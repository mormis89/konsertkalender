"""Sidotest: SpotAPI (anonym webbspelartoken) mot nuvarande källor. Rör inte sajten."""
import asyncio, json, sys, time, urllib.request, platform
from spotapi import Public

ANTAL = int(sys.argv[1]) if len(sys.argv) > 1 else 20
band = json.load(open("band.json", encoding="utf-8"))
urval = [(n, p) for n, p in band.items() if p.get("spotify") and p.get("mb_deezer")]
urval.sort(key=lambda x: -(x[1].get("lyssnare") or 0))
step = max(1, len(urval) // ANTAL)
urval = urval[::step][:ANTAL]  # spridning från stora till små band

def deezer(path):
    t = time.time()
    try:
        with urllib.request.urlopen(f"https://api.deezer.com/{path}", timeout=20) as r:
            return json.load(r), time.time() - t
    except Exception as e:
        return {"fel": repr(e)}, time.time() - t

async def ett(namn, p):
    sid = p["spotify"]; ut = {"band": namn, "streamclout_lyssnare": p.get("lyssnare"), "kalla": p.get("kalla")}
    t = time.time()
    try:
        a = await Public.get_artist(sid)
        ut["sp_tid"] = round(time.time() - t, 2)
        ut["sp_namn"] = a.profile.name
        ut["sp_lyssnare"] = a.stats.monthly_listeners if a.stats else None
        ut["sp_foljare"] = a.stats.followers if a.stats else None
        tt = a.discography.top_tracks.items if a.discography and a.discography.top_tracks else []
        ut["sp_top_i_artist"] = [(i.track.name, i.track.playcount) for i in tt][:5]
        rel = a.related_content.related_artists.items if a.related_content and a.related_content.related_artists else []
        ut["sp_lika_i_artist"] = [r.name for r in rel][:6]
    except Exception as e:
        ut["sp_fel"] = f"{type(e).__name__}: {str(e)[:200]}"; ut["sp_tid"] = round(time.time() - t, 2)
    t = time.time()
    try:
        tops = await Public.get_artist_top_tracks(sid)
        ut["sp_top"] = [(x.name, x.playcount) for x in tops][:5]; ut["sp_top_tid"] = round(time.time() - t, 2)
    except Exception as e:
        ut["sp_top_fel"] = f"{type(e).__name__}: {str(e)[:200]}"
    t = time.time()
    try:
        rel = await Public.get_related_artists(sid)
        ut["sp_lika"] = [r.name for r in rel][:6]; ut["sp_lika_tid"] = round(time.time() - t, 2)
    except Exception as e:
        ut["sp_lika_fel"] = f"{type(e).__name__}: {str(e)[:200]}"
    did = p["mb_deezer"]
    d, dt = deezer(f"artist/{did}/top?limit=5"); ut["dz_top"] = [x["title"] for x in d.get("data", [])]; ut["dz_tid"] = round(dt, 2)
    d, dt = deezer(f"artist/{did}/related?limit=6"); ut["dz_lika"] = [x["name"] for x in d.get("data", [])]
    return ut

async def main():
    res = []
    for n, p in urval:
        r = await ett(n, p); res.append(r)
        print(json.dumps(r, ensure_ascii=False), flush=True)
        await asyncio.sleep(1)
    ok = lambda k: sum(1 for r in res if r.get(k))
    sam = {"miljo": platform.platform(), "antal": len(res), "sp_lyssnare_ok": ok("sp_lyssnare"),
           "sp_top_ok": ok("sp_top"), "sp_lika_ok": ok("sp_lika"), "dz_top_ok": ok("dz_top"), "dz_lika_ok": ok("dz_lika"),
           "sp_fel": sum(1 for r in res if r.get("sp_fel") or r.get("sp_top_fel") or r.get("sp_lika_fel")),
           "sp_snitt_tid": round(sum(r.get("sp_tid", 0) for r in res) / max(1, len(res)), 2),
           "dz_snitt_tid": round(sum(r.get("dz_tid", 0) for r in res) / max(1, len(res)), 2)}
    print("SAMMANFATTNING", json.dumps(sam, ensure_ascii=False))
    json.dump({"sammanfattning": sam, "band": res}, open("sidotest/resultat.json", "w"), ensure_ascii=False, indent=1)
asyncio.run(main())
