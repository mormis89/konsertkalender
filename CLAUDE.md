# CLAUDE.md – konsertkalender (läs detta först, sedan bara det du behöver)

Sajt: https://mormis89.github.io/konsertkalender/ . Svenska i kod, kommentarer och svar.

## Projektstatus (kort)
GitHub är facit för aktivt arbete: [öppna PR:er](https://github.com/mormis89/konsertkalender/pulls), [Actions](https://github.com/mormis89/konsertkalender/actions), [main-historiken](https://github.com/mormis89/konsertkalender/commits/main/).
- Gällande beslut och hur varje del fungerar: [BESLUT.md](BESLUT.md). Sök där med `grep -n` på källan eller funktionen du ska ändra; läs inte allt.
- Uppdatera BESLUT.md kort i samma PR vid väsentliga beslut. Duplicera ingen historik som redan finns i GitHub, och gör inga separata statuscommits för ordinarie datakörningar. Ingen del av driften beror på denna fil eller på AI.

## Designstudio
- Gemensamt designminne: [design/DESIGN.md](design/DESIGN.md) och [design/FEEDBACK.md](design/FEEDBACK.md). Designvarianter i design/varianter.js. Designförslag visas som små bilder direkt i tråden; /design/ används när ägaren vill klicka och prova. Artifacts används inte för designförslag. Förhandsvisning via /design/ efter Pages-publicering; produktionen ändras först efter ägarens godkännande. Kör node tests/designstudio.js vid designändringar.

- Lärdomar från detaljpanelen (2026-12-24, gäller nya ytor i sajten):
  - Mobil: tryckytor minst 44 px höga, köpknappen 48 px.
  - Innehåll som hämtas i efterhand får sin plats från början, så att sidan inte hoppar.
  - Tona ned med en egen grå färg, inte med `opacity`. Text ska ha kontrast minst 4,5:1.
  - Skärmläsare: riktiga rubriker (`h3`), `aria-label` på likadana knappar ("Biljetter, Kiruna 29 jan"), `aria-pressed` på av/på-knappar, `translate="no"` på band- och arenanamn.

## Datakvalitet (PR #230)
- `verktyg/kvalitet.py`: nätverksfri identifiering av kända biljettleverantörers event-ID, ortsvarianter för samma fysiska arena och exakta källverifierade rättningar i `kvalitetsfixar.json`. Separata datum, orter, artister och olika ID:n slås inte ihop av byggkontrollen. Inga nya nätanrop eller ändrat körschema.
- Vid osäkra träffar, kör `python3 verktyg/kvalitet.py --prov` för en skrivskyddad kontroll av utfallet och kvarvarande namn/kartproblem. Utan `--prov` granskas data i befintligt skick. Utöka endast rättningsregistret med källbelägg. Tyngre nätverksvalidering hör hemma i separat körning; ingen destruktiv automatisk gissning.

## Spara tokens
- Aktuella beslut finns i BESLUT.md. Uppdatera den kort i samma PR vid väsentliga ändringar; GitHubs commit- och körhistorik är facit för version och tid.
- Läs ALDRIG hela stora filer. Använd `grep -n` och `sed -n 'A,Bp'` mot kartan nedan.
- Rör/läs inte `kalender.json` (360 kB), `data.js` (300 kB), `band.json`, `kallor.json` – de är genererade/data. Titta med `python3 -c` eller `jq` på en liten del.
- Testkommandon med kort utdata: `python3 -m pyflakes verktyg/*.py | grep -i undefined` och `python3 tests/test_spotapi_delning.py 2>&1 | tail -3`.
- Ingen liveversion (artifact) publiceras om om inte ägaren ber om det: `python3 verktyg/bygg_artifact.py ut.html`.
- Samla ägarens småändringar i en tråd. Starta aldrig en uppdatering mot main medan en annan körning pågår.

## Filkarta
Uppdateringen (`python3 verktyg/konsert.py <kommando>`, kommandon i `konsert.py`-docstringen) är delad i moduler. Beroenden går bara nedåt i listan:
- `verktyg/grund.py` – sökvägar (KAL, BAND…), `las/skriv`, `hamta_json`, `norm`, `huvudband`, `favoriter`, `ar_icke_rock`, ISOLAND
- `kallor.py` – hämtning: Live Nation, spelning.se, VEGA, Kafé de luxe, All Things Live, festivalsajter (`cmd_hamta`), `festival_match`
- `bandinfo.py` – `band_db`, SpotAPI-läsning, MusicBrainz/Wikidata-land, lyssnare, bilder, liknande artister
- `rapport.py` – `sla_ihop`, `cmd_rapport`, `cmd_lagg_till`, `cmd_hoppa`, `cmd_lyssnare`
- `genre.py` – Wikidata/Wikipedia-fakta, genre (`genre_och_reserv`, `synka_genre`), `genretax.py` (taxonomi, viktat genreval, ren logik); Metal Archives via curl (`ma_genre`)
- `berika.py` – `cmd_berika`, spellistor, `cmd_festivaler`, `cmd_status`, id-overrides
- `festivalband.py` – rätt artist, genre och lyssnare för festivalbanden (`valj_artist`, `daglig`, `cmd_festivalband`)
- `bygg.py` – `cmd_bygg` (skriver data.js), rensa passerade
- `auto.py` – avisering/mejl, `cmd_auto` (hela uppdateringen), `cmd_testmejl`
- `nyhetsbrev.py` – nyhetsbrevets utseende (`bygg_html`)
- `konsert.py` – bara kommandotabell + star-import (spotapi_hamta.py använder `konsert as K`)
- `spotapi_hamta.py` / `spotapi_ihop.py` – SpotAPI-hämtning (delas upp i delar av workflowen) och sammanslagning
- `sidor.js` – egna sidor `band/`, `stad/`, `festival/`, `sitemap.xml` och `404.html` (utseende i `sidor.css`, byggs vid publicering, ligger inte i repot)
- `delningssidor.js` – delningssidor `s/<slug>.html`; `lankkoll.py` – länkkoll; `bygg_artifact.py` – en-fils-version
- Datafälten i `kalender.json`/`data.js` (C, F, SID, GN …) förklaras i [DATAFALT.md](DATAFALT.md)
- Data: `regler.json` (källregler), `id_overrides.json`, `biljettlankar.json`, i roten `kalender.json` (källa till data.js), `band.json`, `hoppade.json`, `kallhalsa.json`, `spotapi_ogiltiga.json`, `streamclout_anrop.json`, `favoriter.txt`
- Sajten: `index.html` (HTML), `sajt.css`, `sajt-logik.js` (K: gemensam logik), `sajt-app.js` (appen). `data.js` genereras – redigera aldrig för hand.
- `.github/workflows/`: `uppdatera.yml` (dagligen ca kl. 13–14 svensk tid, slumpad start plus en reserv: hämta, SpotAPI, auto, bygg, spara, nyhetsbrev), `sajt-publicera.yml` (enda stället som publicerar; vid ändrade sajtfiler på main och från `uppdatera.yml`), `test.yml` (alla tester, på varje PR och före publicering av ändrade sajtfiler), `lankkoll`, `felvarning`, `stada`, `tagga`, `testmejl`.

## Var finns vad i sajten (sök med `grep -n`, radnummer är ungefärliga)
Både `sajt.css` och `sajt-app.js` är formaterade med en regel/sats per rad (CSS: en deklaration per rad i längre regler), så `grep -n` och `sed -n 'A,Bp'` ger precis rätt stycke. Färger är variabler överst i `sajt.css` (`--ac` accent, `--spotify`, `--stjarna`, `--mu2` m.fl.); byt färg där, inte i reglerna.

**sajt.css** (rubrikkommentarer `/* ... */` med `grep -n '^/\*' sajt.css`): grundstil och sökrad överst (rad 1–300), filterpanel ~313, Nära mig/karta ~452, delningsmeny ~687, "Design 10" (toppbalk, nav, kort) ~905, mobil `@media(max-width:699px)` ~1342, **startsidor (`.ld-*`, fokusbild)** ~1475, platt rad/Lista-Karta ~1694.
**sajt-app.js** (allt i ett block, funktioner nås med `grep -n "function NAMN"`): sök/filter `panel`, `openFilter`; Nära mig `locate`; delning `shareX`; **kortet för en spelning `row`** (~1343); listan `draw` (~1516); kartan `drawMap`/`loadLeaflet`; detaljpanel desktop `dhead`/`choose`; **startsidor `landC` (konserter), `landF` (festivaler), `landMob`**; öppna post `openItem`.
**sajt-logik.js**: gemensam logik `K` (filter, datum, städer). **index.html**: bara skelett och inforaden.

## Testa
- Gemensamt snabbtest: `python3 verktyg/snabbtest.py --base main` (ändringar på branch), eller `--files sajt.css verktyg/kallor.py` (angivna filer). Utan argument väljs ändringar mot HEAD, även otrackade filer. `--plan` visar urvalet, `--all` kör allt. Testfel och saknade verktyg ger felstatus; rapportera vad som inte kunde köras.
- Offline-källtest: `python3 tests/test_kallsvar.py` testar riktiga parsrar med syntetiska sparade svar (spelning.se, Live Nation, MetalGigs, sidindelning, 429/503). Inga externa anrop, nycklar eller riktiga kalenderdata. Nya fixtures ska vara små, anonymiserade och fria från hemligheter.
- Workflowkontroll: kör [Actionlint](https://github.com/rhysd/actionlint) lokalt (testad version 1.7.12), eller kontrollera med `python3 verktyg/snabbtest.py --files .github/workflows/uppdatera.yml` när binären finns på PATH. Installera utvecklarverktyget via dess officiella distributionskanal, inte som beroende i datainsamlingen.
- För Python-prestanda: mät först. `python3 -m cProfile -s cumulative tests/test_kallsvar.py` profilerar offline; använd verklighetstrogna testdata för större ändringar. Källornas befintliga tider i `kallhalsa.json` visar nätverk/omförsök, inte ren CPU-tid. Ingen extra profilering i den dagliga körningen.
- Vid osäkra biblioteks-API:er: använd Context7 om anslutet, annars officiell versionsanpassad dokumentation. Ingen extern tjänst behövs för vanliga lokala kontroller.
- Vid små färg-/textändringar räcker snabbtestet (`node --check sajt-app.js` + `node tests/smoke.js`). Full mobil-/skärmbildskontroll bara vid större layoutändringar.
- Statisk kontroll: `ruff check --select F821,F822,F823 --no-cache verktyg tests` (odefinierade namn, inga automatiska kodändringar). Ruff (testad version 0.17.6) är bara ett utvecklarverktyg; installera från [officiella släpp](https://github.com/astral-sh/ruff/releases). Tidigare alternativ: `python3 -m pyflakes verktyg/*.py`.
- Bygg-regression: `python3 verktyg/konsert.py bygg` ska ge samma data.js (CO-raden kan ändras av geokodning). Återställ sedan: `git checkout data.js kalender.json`.
- Enhetstest: `python3 tests/test_spotapi_delning.py` och `python3 tests/test_urval.py 2>&1 | tail -3` (urvalsregeln, namnmatchning, källfel i cmd_auto).
- Egna sidor och bakåtknappen: `node tests/test_sidor.js` (utan webbläsare) och `NODE_PATH=$(npm root -g) node tests/bakat.js`.
- Röktest av sajten: `NODE_PATH=$(npm root -g) node tests/smoke.js` (Playwright finns förinstallerat).

## Självständig drift och långsiktig hållbarhet

- Konsertkalender ska köras automatiskt via GitHub Actions och GitHub Pages,
  även om ChatGPT, Codex, Claude eller andra AI-assistenter försvinner.
- AI får hjälpa till med utveckling, testning och felsökning, men får aldrig
  vara ett krav för den löpande driften.
- Kod, konfiguration, dokumentation och nödvändig beständig data ska finnas
  i repot eller hanteras av GitHubs funktioner. Hemliga nycklar ska ligga i
  GitHub Secrets, aldrig i repot eller AI-chattar.
- Undvik driftkritiska beroenden av lokala miljöer, AI-sessioner och
  tillfälliga filer. Dokumentera externa tjänster, beroenden, nyckelkrav
  och återställningsrutiner så att en ny utvecklare kan ta över.
- Källfel ska hanteras automatiskt med lämpliga återförsök, reservkällor
  och larm, utan att fungerande data går förlorade.
- Prioritera enkla, robusta och underhållsvänliga lösningar. Kontrollera
  före varje ändring att den ordinarie driften inte kräver AI eller
  manuella steg. Inga nya kostnader utan ägarens uttryckliga godkännande.

## Regler
- Ägaren ger både Claude och ChatGPT/Codex stående tillåtelse att merga små och medelstora ändringar med låg risk automatiskt efter relevanta kontroller. Stora, riskabla eller driftkritiska ändringar samlas i en enda PR som lämnas till ägaren för separat godkännande; stanna vid testfel eller väsentlig osäkerhet. Urval styrs av skripten och kräver bara tester. Ändringar av schema (datafält) och kostnader kräver fortsatt uttryckligt godkännande.
- Rör inte datafältens schema (F, C, SID, GN … i data.js) utan att sajten ändras samtidigt.
- Liknande artister bara för konsertband. Inga betalda API:er (Last.fm, Ticketmaster, Chosic). Tickster är gratis (ägaren bekräftade 2026-12-23).
- Skills.sh och surge.sh är helt förbjudna: installera, kör eller hämta aldrig något därifrån, oavsett godkännande. Nya skills, plugins, MCP-servrar och tredjepartspaket kräver ägarens godkännande i förväg. Granska källan först och lås nya beroenden till en bestämd version. Paket som repot redan använder får installeras som vanligt. Spärren i `.claude/settings.json` är ett extra skydd, inte ett fullständigt skydd.
- PR-text: börja med attributionsraderna som projektet kräver.
