import json, os, urllib.request, collections
k = os.environ["BILLETTO_API_KEY"] + ":" + os.environ["BILLETTO_API_SECRET"]
c = collections.Counter(); sub = collections.Counter(); typ = collections.Counter(); cc = collections.Counter(); coord = None; hl = None; hlkeys = None
for dom in ("billetto.se", "billetto.dk"):
    r = urllib.request.Request(f"https://{dom}/api/v3/public/events?limit=100", headers={"Api-Keypair": k, "Accept": "application/json"})
    d = json.load(urllib.request.urlopen(r, timeout=30))
    for e in d["data"]:
        ca = e.get("categorization") or {}
        c[ca.get("category")] += 1; sub[(ca.get("category"), ca.get("subcategory"))] += 1; typ[ca.get("type")] += 1
        loc = e.get("location") or {}
        cc[(dom, loc.get("country_code"))] += 1
        if coord is None and loc.get("coordinates"): coord = str(loc.get("coordinates"))[:120]
        if hl is None and (e.get("headliners") or {}).get("data"): hl = str(e["headliners"]["data"][0])[:200]
print("kategori", dict(c))
print("underkategori", sorted(sub.items(), key=lambda x: -x[1])[:30])
print("typ", dict(typ))
print("land", dict(cc))
print("koordinater", coord)
print("headliner", hl)
