"""Tillfälligt test på riktig data (körs från en gren, tas bort efter test)."""
import sys, json, os, collections
sys.path.insert(0, "verktyg")
import kallor
from grund import las, KAL
kal = las(KAL)
ut = kallor.hamta_tickster_api({}, kal=kal)
print("träffar totalt", len(ut))
befintliga = {(c["a"], c["i"]) for c in kal["C"] if c.get("a") and c.get("i")}
redan = [u for u in ut if any((b, u["datum"]) in befintliga for b in u["band"])]
print("redan i kalendern (band+datum)", len(redan), "nya", len(ut) - len(redan))
print("med pris", sum(1 for u in ut if u["pris"]), "med biljettlänk", sum(1 for u in ut if u["biljett"]))
print("länder", dict(collections.Counter(u["land"] for u in ut)))
print("band per post", collections.Counter(len(u["band"]) for u in ut).most_common(4))
for u in ut[:8]:
    print("exempel", u["datum"], u["stad"], "|", u["band"][:2], "|", u["namn"][:60], "|", u["pris"])
