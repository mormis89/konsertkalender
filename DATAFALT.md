# Datafält

`kalender.json` är källan. `verktyg/bygg.py` skriver `data.js`, där varje fält blir en global variabel med samma namn. Ändra aldrig `data.js` för hand, och ändra inte ett fält utan att ändra sajten samtidigt.

"Band" som nyckel är artistnamnet så som det står i spelningen, eller huvudbandet.

## Poster

| Fält | C (konsert) | F (festival) |
|---|---|---|
| `a` / `n` | `a`: artist | `n`: festivalens namn |
| `i` | datum, ÅÅÅÅ-MM-DD | startdatum, ÅÅÅÅ-MM-DD |
| `d` | datum som text | datum eller datumspann som text |
| `co` | land på svenska | land på svenska |
| `c`, `v` | stad, arena | – |
| `pl` | – | plats som text |
| `u` | länk till biljett eller evenemang | länk |
| `s` | supportband | – |
| `l` | text om turnén | – |
| `p` | (se `CP`) | pris som text |
| `b` | – | lista med band |
| `bad` | – | band → datum då det lades till |
| `ds`, `nt` | – | beskrivning, notering |
| `img` | – | bildadress |
| `ad` | datum då posten lades till | samma |

## Uppslag

| Fält | Nyckel → värde |
|---|---|
| `SID` | band → Spotify-ID |
| `GN` | band → genre |
| `TT` | band → topplåtar |
| `LS` | band → månadslyssnare på Spotify, som text |
| `DF` | band → antal fans på Deezer (skapas vid bygget) |
| `LB` | band → land |
| `IB` | band → bildadress |
| `IMG` | band → Spotifys bild-ID (äldre form, reserv för `IB`) |
| `HI` | band → högupplöst bild till fokusbilden (skapas vid bygget ur `fokusbild_cache.json`) |
| `RA` | band → liknande artister |
| `WP` | band eller festival → fakta från Wikidata/Wikipedia: `d` beskrivning, `y` år, `o` ort, `w` Wikipedia-länk |
| `TS` | `artist\|datum` → biljettstatus |
| `CP` | `artist\|datum` → pris |
| `CO` | stad → [lat, lon] |
| `VP` | `arena\|stad` → [lat, lon], eller `null` när arenan inte hittats |
| `FC` | festival → lista med [lat, lon, ev. platsnamn] |
| `W` | festival → webbplats |
| `TK` | festival → direktlänk till biljetter (från `verktyg/biljettlankar.json`, läggs till vid bygget) |
| `SP` | festival → Spotify-spellista |

`RA_datum` (när `RA` hämtades) finns bara i `kalender.json`.
