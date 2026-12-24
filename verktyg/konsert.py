#!/usr/bin/env python3
"""Konsertkalenderns verktyg.

Kalenderns data ligger i kalender.json (samma fält som sidan använder) och
publiceras som data.js i artefakten. Sidan (index.html) rörs inte vid en
vanlig uppdatering.

Kommandon (kör från valfri mapp):
  python3 konsert.py hamta            Hämtar Live Nation SE/DK, spelning.se, VEGA, Kafé de luxe, All Things Live och festivalernas egna line-up-sidor
  python3 konsert.py rapport          Jämför med kalendern, gallrar och skriver rapport.md + kandidater.json
  python3 konsert.py lyssnare "Band=123000" ...   Sparar lyssnarsiffror i band.json
  python3 konsert.py lagg-till K1 K5 ...          Lägger in kandidater (id ur rapporten) i kalender.json
  python3 konsert.py hoppa K2 K3 ...              Kandidater som inte ska med (visas inte igen)
  python3 konsert.py status           Uppdaterar biljettstatus (TS) för konserter som redan finns
  python3 konsert.py festivaler      Line-up och nya rock-/metalfestivaler från spelning.se
  python3 konsert.py spellistor      Färdiga Spotify-spellistor för festivalerna (via SpotAPI-data)
  python3 konsert.py berika          Topplåtar, bild och Spotify-ID för nya band (SpotAPI-data, Deezer som reserv)
  python3 konsert.py festivalbilder  Bild till festivaler där inget band har någon (Spotify, annars Deezer)
  python3 konsert.py arenor          Koordinater per arena (OpenStreetMap) så att kartan visar rätt plats
  python3 konsert.py land-lyssnare   Land (Wikidata/MusicBrainz) och månadslyssnare (Music Metrics Vault)
  python3 konsert.py festivalband [N]  Genre och Spotify-lyssnare för festivalbanden, i omgångar (kan återupptas)
  python3 konsert.py fokusbild       Högupplösta Deezer-bilder (1000 px) för toppbanden i fokusbilden
  python3 konsert.py bygg             Skriver data.js från kalender.json och kontrollerar den
  python3 konsert.py allt             hamta + status + rapport
  python3 konsert.py auto             Allt i ett utan frågor (används av GitHub Actions)
"""

import sys
from kallor import cmd_arenor, cmd_hamta
from rapport import cmd_hoppa, cmd_lagg_till, cmd_lyssnare, cmd_rapport
from bandinfo import cmd_land_lyssnare
from berika import cmd_berika, cmd_festivalbilder, cmd_festivaler, cmd_spellistor, cmd_status
from bygg import cmd_allt, cmd_bygg
from auto import cmd_auto, cmd_testmejl
from fokusbild import cmd_fokusbild
from festivalband import cmd_festivalband
# Bakåtkompatibilitet: spotapi_hamta.py använder konsert som K.<namn>
from grund import *  # noqa: F401,F403
from kallor import *  # noqa: F401,F403
from rapport import *  # noqa: F401,F403
from bandinfo import *  # noqa: F401,F403
from genre import *  # noqa: F401,F403
from berika import *  # noqa: F401,F403
from bygg import *  # noqa: F401,F403
from auto import *  # noqa: F401,F403

KOMMANDON = {"auto": cmd_auto, "hamta": cmd_hamta, "rapport": cmd_rapport, "lyssnare": cmd_lyssnare,
             "lagg-till": cmd_lagg_till, "hoppa": cmd_hoppa, "berika": cmd_berika, "arenor": cmd_arenor, "festivalbilder": cmd_festivalbilder, "land-lyssnare": cmd_land_lyssnare, "festivaler": cmd_festivaler, "spellistor": cmd_spellistor, "status": cmd_status, "fokusbild": cmd_fokusbild, "festivalband": cmd_festivalband, "bygg": cmd_bygg, "allt": cmd_allt,
             "testmejl": cmd_testmejl}

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in KOMMANDON:
        sys.exit(__doc__)
    KOMMANDON[sys.argv[1]](sys.argv[2:])
