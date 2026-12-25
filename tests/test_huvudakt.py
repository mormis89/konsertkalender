"""Huvudakt och dubbletter i konsertrapporten (verktyg/rapport.py). Körs: python3 tests/test_huvudakt.py"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "verktyg"))
from rapport import huvud_forst, samma_akt_i_rad  # noqa: E402

LAG = 80000

# 1. Doomopolis: källans första akt (Kråkslott, 102 lyssnare) står före Dopelord (126 403)
band = ["Kråkslott", "I Am Low", "Dark Ocean Circle", "Dopelord"]
ny = huvud_forst(band, 102, 126403, "Dopelord", LAG)
assert ny[0] == "Dopelord", ny
assert sorted(ny) == sorted(band), "ingen akt får försvinna"
ny = huvud_forst(["Skraeckoedlan", "The Crypt", "Dopelord"], 18703, 126403, "Dopelord", LAG)
assert ny[0] == "Dopelord", ny

# Okänt huvudbandstal: ordningen står kvar (befintligt beslut, test_urval)
assert huvud_forst(["Okänd Head", "Stor Support"], None, 200000, "Stor Support", LAG)[0] == "Okänd Head"

# 2. Vanlig konsert: huvudbandet över 80 000 och kvalificerar själv -> oförändrad ordning
band = ["Cult Of Luna", "Barrens"]
assert huvud_forst(band, 131000, 131000, "Cult Of Luna", LAG) == band
# Huvudbandet över gränsen men ett större support: huvudbandet står kvar först
band = ["Sabaton", "Hulkoff"]
assert huvud_forst(band, 3100000, 3100000, "Sabaton", LAG) == band

# 3. Redan inlagd Doomopolis-rad med gamla ordningen: nya källan (Kråkslott först) ska matcha raden
inlagd = {"a": "Dopelord", "s": "Kråkslott, I Am Low, Dark Ocean Circle, Stoned Jesus"}
assert samma_akt_i_rad(inlagd, "Kråkslott"), "gammal källordning ska ge dubblett"
assert samma_akt_i_rad(inlagd, "Dopelord"), "ny ordning ska ge dubblett"
assert not samma_akt_i_rad(inlagd, "Valter Nilsson"), "annan akt får inte matcha"

print("OK huvudakt (5 kontroller)")
