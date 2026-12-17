# CLAUDE.md – konsertkalender (läs detta först, sedan bara det du behöver)

Sajt: https://mormis89.github.io/konsertkalender/ . Svenska i kod, kommentarer och svar.

## Spara tokens
- Läs ALDRIG hela stora filer. Använd `grep -n` och `sed -n 'A,Bp'` mot kartan nedan.
- Rör/läs inte `kalender.json` (360 kB), `data.js` (300 kB), `band.json`, `kallor.json` – de är genererade/data. Titta med `python3 -c` eller `jq` på en liten del.
- Testkommandon med kort utdata: `python3 -m pyflakes verktyg/*.py | grep -i undefined` och `python3 tests/test_spotapi_delning.py 2>&1 | tail -3`.
- Ingen liveversion (artifact) publiceras om om inte Tim ber om det: `python3 verktyg/bygg_artifact.py ut.html`.
- Samla Tims småändringar i en tråd. Starta aldrig en uppdatering mot main medan en annan körning pågår.

## Filkarta
Uppdateringen (`python3 verktyg/konsert.py <kommando>`, kommandon i `konsert.py`-docstringen) är delad i moduler. Beroenden går bara nedåt i listan:
- `verktyg/grund.py` – sökvägar (KAL, BAND…), `las/skriv`, `hamta_json`, `norm`, `huvudband`, `favoriter`, `ar_icke_rock`, ISOLAND
- `kallor.py` – hämtning: Live Nation, spelning.se, VEGA, Kafé de luxe, All Things Live, festivalsajter (`cmd_hamta`), `festival_match`
- `bandinfo.py` – `band_db`, SpotAPI-läsning, MusicBrainz/Wikidata-land, lyssnare, bilder, liknande artister
- `rapport.py` – `sla_ihop`, `cmd_rapport`, `cmd_lagg_till`, `cmd_hoppa`, `cmd_lyssnare`
- `genre.py` – Wikidata/Wikipedia-fakta, genre (`genre_och_reserv`, `forfina_genrer`)
- `berika.py` – `cmd_berika`, spellistor, `cmd_festivaler`, `cmd_status`, id-overrides
- `bygg.py` – `cmd_bygg` (skriver data.js), rensa passerade
- `auto.py` – avisering/mejl, `cmd_auto` (hela uppdateringen), `cmd_testmejl`
- `konsert.py` – bara kommandotabell + star-import (spotapi_hamta.py använder `konsert as K`)
- `spotapi_hamta.py` / `spotapi_ihop.py` – SpotAPI-hämtning (delas upp i delar av workflowen) och sammanslagning
- `delningssidor.js` – delningssidor `s/<slug>.html`; `lankkoll.py` – länkkoll; `bygg_artifact.py` – en-fils-version
- Data: `regler.json` (källregler), `id_overrides.json`, `biljettlankar.json`, i roten `kalender.json` (källa till data.js), `band.json`, `hoppade.json`, `kallhalsa.json`, `spotapi_ogiltiga.json`, `streamclout_anrop.json`, `favoriter.txt`
- Sajten: `index.html` (HTML), `sajt.css`, `sajt-logik.js` (K: gemensam logik), `sajt-app.js` (appen). `data.js` genereras – redigera aldrig för hand.
- `.github/workflows/`: `uppdatera.yml` (mån/ons/fre: hämta, SpotAPI, auto, bygg, Pages), `test.yml` (röktest, bara manuellt), `lankkoll`, `felvarning`, `stada`, `tagga`, `testmejl`, `sla-pa-igen`.

## Testa
- Statisk kontroll: `python3 -m pyflakes verktyg/*.py` (inga "undefined name").
- Bygg-regression: `python3 verktyg/konsert.py bygg` ska ge samma data.js (CO-raden kan ändras av geokodning). Återställ sedan: `git checkout data.js kalender.json`.
- Enhetstest: `python3 tests/test_spotapi_delning.py`.
- Röktest av sajten: `NODE_PATH=$(npm root -g) node tests/smoke.js` (Playwright finns förinstallerat).

## Regler
- Tim har gett stående tillåtelse att slå ihop testade, ofarliga ändringar själv. Stora/riskabla ändringar samlas i EN PR.
- Rör inte datafältens schema (F, C, SID, GN … i data.js) utan att sajten ändras samtidigt.
- Liknande artister bara för konsertband. Inga betalda API:er (Last.fm, Ticketmaster, Chosic).
- PR-text: börja med attributionsraderna som projektet kräver.
