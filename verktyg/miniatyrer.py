#!/usr/bin/env python3
"""Skapar små miniatyrer (128 px) i bilder/t/ av bilderna i bilder/.
Listan på sajten visar bilderna i ca 63 px, så miniatyrerna sparar mycket data.
Körs utan argument från repots rot. Ny miniatyr skapas bara om den saknas eller är äldre än originalet."""
import sys
from pathlib import Path
from PIL import Image

src = Path(sys.argv[1] if len(sys.argv) > 1 else "bilder")
dst = src / "t"
dst.mkdir(exist_ok=True)
n = 0
for f in sorted(src.glob("*.webp")):
    t = dst / f.name
    if t.exists() and t.stat().st_mtime + 120 >= f.stat().st_mtime:  # marginal: git-utcheckning ger alla filer ungefär samma tid
        continue
    im = Image.open(f).convert("RGB")
    im.thumbnail((128, 128), Image.LANCZOS)
    im.save(t, "WEBP", quality=72, method=6)
    n += 1
print(f"{n} miniatyrer skapade")
