import json, os, urllib.request
k = os.environ["BILLETTO_API_KEY"] + ":" + os.environ["BILLETTO_API_SECRET"]
for dom in ("billetto.se", "billetto.dk"):
    r = urllib.request.Request(f"https://{dom}/api/v3/public/events?limit=100", headers={"Api-Keypair": k, "Accept": "application/json"})
    d = json.load(urllib.request.urlopen(r, timeout=30))
    ev = d.get("events", d.get("data")) if isinstance(d, dict) else d
    print(dom, "toppnycklar:", list(d.keys()) if isinstance(d, dict) else "lista", "antal", len(ev))
    for e in ev[:2]:
        print("--", dom)
        for key, v in e.items():
            if isinstance(v, dict):
                print(f"  {key}: dict {sorted(v.keys())}")
            elif isinstance(v, list):
                inner = type(v[0]).__name__ if v else "tom"
                ex = sorted(v[0].keys()) if v and isinstance(v[0], dict) else ""
                print(f"  {key}: list[{inner}] {ex}")
            else:
                s = str(v)[:40] if key not in ("title", "description", "url", "branded_url", "image_link") else type(v).__name__
                print(f"  {key}: {type(v).__name__} {s}")
    cats = {}
    for e in ev:
        for c in (e.get("categorization") or []):
            n = c.get("name") if isinstance(c, dict) else c
            cats[str(n)] = cats.get(str(n), 0) + 1
    print("kategorier:", sorted(cats.items(), key=lambda x: -x[1])[:25])
    print("land:", {str((e.get("location") or {}).get("country_code") if isinstance(e.get("location"), dict) else None): 0 for e in ev[:0]})
