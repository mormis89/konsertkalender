#!/usr/bin/env python3
"""Slår ihop index.html + sajt.css + sajt-logik.js + sajt-app.js + data.js till en enda HTML-fil
(för liveversionen/artifacten). Kör: python3 verktyg/bygg_artifact.py ut.html"""
import os
import sys

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def las(n):
    with open(os.path.join(R, n), encoding="utf-8") as f:
        return f.read()


h = las("index.html")
# De egna sidorna följer inte med i en-fils-versionen: länka till den riktiga sajten
for typ in ("band", "stad", "festival"):
    h = h.replace(f'href="{typ}/"', f'href="https://mormis89.github.io/konsertkalender/{typ}/"')
h = h.replace('<link rel="stylesheet" href="sajt.css">', "<style>\n" + las("sajt.css") + "</style>")
for n in ("data.js", "sajt-logik.js", "sajt-app.js"):
    tag = f'<script src="{n}"></script>'
    assert tag in h, n
    h = h.replace(tag, "<script>\n" + las(n) + "</script>")
with open(sys.argv[1] if len(sys.argv) > 1 else "index_artifact.html", "w", encoding="utf-8") as f:
    f.write(h)
print("klar:", len(h) // 1024, "kB")
