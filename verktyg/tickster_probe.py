import json, os, urllib.request, urllib.error
k = os.environ["TICKSTER_API_KEY"]
def get(url):
    r = urllib.request.Request(url, headers={"x-api-key": k, "Accept": "application/json"})
    with urllib.request.urlopen(r, timeout=30) as s:
        return s.status, json.loads(s.read())
try:
    st, d = get("https://event.api.tickster.com/api/v1.0/sv/events?query=rock&take=100&skip=0")
    items = d.get("items") or []
    print("sök HTTP", st, "totalItems", d.get("totalItems"), "items", len(items))
    print("fält i träff", sorted(items[0].keys()) if items else None)
    for it in items[:1]:
        st2, e = get(f"https://event.api.tickster.com/api/v1.0/sv/events/{it['id']}")
        prods = e.get("products") or []
        print("detalj HTTP", st2, "fält", sorted(e.keys()))
        print("produkter", len(prods), "pris finns", any((p.get("price") or {}).get("amount") is not None for p in prods))
        print("land", (e.get("venue") or {}).get("country"), "artister", len(e.get("performers") or []))
except urllib.error.HTTPError as f:
    print("HTTP-fel", f.code, f.read()[:200])
