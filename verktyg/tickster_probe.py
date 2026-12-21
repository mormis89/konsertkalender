"""Tillfälligt test av Tickster med nyckel (tas bort efter test). Skriver aldrig ut nyckeln."""
import gzip, json, os, urllib.error, urllib.parse, urllib.request
k = os.environ["TICKSTER_API_KEY"]
def get(url, headers=None):
    r = urllib.request.Request(url, headers={"Accept": "application/json", **(headers or {})})
    with urllib.request.urlopen(r, timeout=30) as s:
        return s.status, s.read()
for namn, bas in [("v1.0", "https://api.tickster.com/sv/api/v1.0/events/dump/upcoming"),
                  ("1.0", "https://api.tickster.com/sv/api/1.0/events/dump/upcoming")]:
    for sätt, url, h in [("header", bas, {"x-api-key": k}), ("param", bas + "?" + urllib.parse.urlencode({"key": k}), None)]:
        try:
            st, body = get(url, h)
            print(f"dump {namn} {sätt}: HTTP {st}, {len(body)} byte")
            idx = json.loads(body)
            print("  index-fält", sorted(idx.keys()) if isinstance(idx, dict) else type(idx).__name__)
            uri = idx.get("uri") if isinstance(idx, dict) else None
            if uri:
                st2, raw = get(uri)
                data = json.loads(gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw)
                ev = data.get("events") or []
                print("  dump HTTP", st2, "events", len(ev), "venues", len(data.get("venues") or []), "organizers", len(data.get("organizers") or []))
                if ev:
                    print("  event-fält", sorted(ev[0].keys()))
                    pris = sum(1 for e in ev for g in (e.get("goods") or []) if (g.get("price") or {}).get("includingVat") is not None)
                    print("  varor med pris", pris, "event med performers", sum(1 for e in ev if e.get("performers")), "med tags", sum(1 for e in ev if e.get("tags")))
                    print("  exempel tags", [t for e in ev[:300] for t in (e.get("tags") or [])][:15])
                    print("  länder", sorted({(v.get("country") or "") for v in data.get("venues") or []})[:12])
            break
        except urllib.error.HTTPError as f:
            print(f"dump {namn} {sätt}: HTTP-fel {f.code}")
        except Exception as f:
            print(f"dump {namn} {sätt}: {type(f).__name__}")
