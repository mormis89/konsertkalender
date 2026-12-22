# CLAUDE.md – konsertkalender (läs detta först, sedan bara det du behöver)

Sajt: https://mormis89.github.io/konsertkalender/ . Svenska i kod, kommentarer och svar.

## Projektstatus (kort)
GitHub är facit för aktivt arbete: [öppna PR:er](https://github.com/mormis89/konsertkalender/pulls), [Actions](https://github.com/mormis89/konsertkalender/actions), [main-historiken](https://github.com/mormis89/konsertkalender/commits/main/).
- Senast verifierad fullkörning: [50585014024](https://github.com/mormis89/konsertkalender/actions/runs/50585014024), 9 min 44 s, före dessa ändringar.
- Beslut 2026-12-20: Nortic avstängd i ordinarie hämtning; kod och cache finns kvar. Spotify-lyssnare avgör popularitet, inga Deezer-fans som reserv i konserturvalet. Arena- och supportundantag kvar; okända siffror prövas igen. Deezer kan fortfarande användas för metadata.
- Tickster återanvänder verifierade kontroller per kod med 1/3/7 dagars intervall efter konsertdatum; fel cachas inte som framgång. Beständig tickster_cache.json sparas via ordinarie git-steg. Jämför tider och nya kandidater efter nästa dagskörning.
- Tickster SE som ny källa (PR #232): publika svenska tagglistor med 100 poster/sida, 14 bekräftade taggar och minst 2 s mellan anrop enligt robots.txt. Verifierar namn, ort, arena, datum och ID på detaljsidor; tar med källans genreord från detaljtaggar. En budget på 72 s och en beständig `tickster_listcache.json` som förs vidare via befintliga artifacts gör att den första insamlingen gradvis kompletteras. Källans fel stoppar inte andra källor. Ingen ändring av urvalsregler eller schema. Testa med `python3 tests/test_tickster.py` och manuella Tickster-workflowet; vid behov kan källan stängas av med `"tickster": false` i regler.json.
- Arenakoordinater (VP): nya arenor först; arenor utan träff prövas om (max 10/körning, efter 30 dagar, datum i `arena_forsok.json`) med Nominatim och Photon som reserv. Handrättade platser i `arenakoordinater.json` (arenor/festivaler) går före sökningarna. Test: `python3 tests/test_arenakoord.py`.
- Fokusbilder (PR i tråden 2026-12-21): `verktyg/fokusbild.py` hämtar Deezers 1000 px-bild (Spotify ger max 640) bara för toppbanden/festivalhuvudbanden som kan hamna i fokusbilden. Artist kontrolleras via MusicBrainz (Spotify-ID -> Deezer-ID), annars exakt namn + tydligt flest fans. Cache `fokusbild_cache.json` (90 dagar, misslyckade 7), data.js får `HI` (band -> bild-URL), sajten använder `HI` när den finns och Spotify-bilden annars. Test: `python3 tests/test_fokusbild.py`; kör `python3 verktyg/konsert.py fokusbild`. Stäng av genom att ta bort steget i `cmd_auto`.
- Tickster API: en dump per dygn (`events/dump/upcoming`, nyckel i `x-api-key`, hemlighet `TICKSTER_API_KEY`). Ger pris, biljettlänk och lagerstatus (båda riktningarna) till befintliga spelningar, samt nya spelningar av kända band och av okända artister när arrangörens taggar säger rock/metal/punk; de okända går genom det vanliga urvalet. Den ersätter Tickster SE (webblistorna, avstängd med `"tickster": false`) och webbkontrollen av status, som bara används för koder som saknas i dumpen.
- Beslut 2026-12-21: ett band vars egen genre redan är känd som rock stoppas inte av källans "pop/rock"-tagg (tribute stoppas fortfarande). Live Nation UK hämtas var sjunde dag (`"var_dag": 7` i regler.json, styrs av `senast_ok` i kallhalsa.json). Live Nation-poster med 12 band eller fler räknas som festival. Rättningar i `kvalitetsfixar.json` används även i urvalet (`fixalias`).
- Sajten (2026-12-21): sökningen bortser från prickar/punkter och tål stavfel när inget matchar exakt (`K.fold`, `K.list`); filtervalen sparas i adressens query (`urlRead`/`urlWrite`, Nära mig aldrig), `#slug` är fortsatt en enskild spelning; "Lägg i kalender" ger heldagshändelse (Google, Outlook, .ics).
- Startsidan (2026-12-21, godkänd av Tim): håll över fokusbilden (dator) så lyfter namnet och turné/största band, låtar och text vecklas ut (`heroInfoC/F`, `.hx`; text från sv.wikipedia vid hover, annars egna uppgifter). Slumphjul (`wheelHTML`, `.ld-wheel`) ersätter statistikrutorna på dator; mobilen är oförändrad. Förslagen ligger kvar på /design/panel/.
- Detaljpanelen (2026-12-22): ingress från Wikipedia (sv, annars en) hämtas när en spelning/festival öppnas (`omRad`/`omFill`, delar `wikiIntro` med fokusbilden), kommande festivaler som rader i turnélistan märkta Festival (`bandFests`/`festTd` i `tourList`), texten kortas till hela meningar upp till ca 300 tecken (`kortText`) och festivalens "Största namnen" (`topRad`). Lyssnare: band som SpotAPI inte kan läsa får siffran från artistens öppna Spotify-sida (`spotify_sida_lyssnare`, före streamclout/MMV).
- Beslut 2026-12-22 (Tim): akter med "&" som har en egen Spotify-artist (annat ID än första delen) behåller hela namnet vid genre/lyssnare/berikning (`akt` i grund.py), så "Sofie Svensson & Dom Där" inte får soloartistens genre. Övriga delas som förut med `huvudband`.
- Uppdatera detta avsnitt kort i samma PR vid väsentliga beslut. Duplicera ingen historik som redan finns i GitHub, och gör inga separata statuscommits för ordinarie datakörningar. Ingen del av driften beror på denna fil eller på AI.

## Designstudio
- Gemensamt designminne: [design/DESIGN.md](design/DESIGN.md) och [design/FEEDBACK.md](design/FEEDBACK.md). Designvarianter i design/varianter.js. Förhandsvisning via /design/ efter Pages-publicering; produktionen ändras först efter Tims godkännande. Kör node tests/designstudio.js vid designändringar.

## Datakvalitet (PR #230)
- `verktyg/kvalitet.py`: nätverksfri identifiering av kända biljettleverantörers event-ID, ortsvarianter för samma fysiska arena och exakta källverifierade rättningar i `kvalitetsfixar.json`. Separata datum, orter, artister och olika ID:n slås inte ihop av byggkontrollen. Inga nya nätanrop eller ändrat körschema.
- Vid osäkra träffar, kör `python3 verktyg/kvalitet.py --prov` för en skrivskyddad kontroll av utfallet och kvarvarande namn/kartproblem. Utan `--prov` granskas data i befintligt skick. Utöka endast rättningsregistret med källbelägg. Tyngre nätverksvalidering hör hemma i separat körning; ingen destruktiv automatisk gissning.

## Driftoptimeringar (aktiva beslut)
- [#190](https://github.com/mormis89/konsertkalender/pull/190): MetalGigs cachar detaljresultat med listpostens hash (ny/ändrad eller minst 7 dagar gammal läses om); fallback vid ofullständig lista. Tickster-status dedupliceras per länk; gemensam hosttakt och Retry-After. SpotAPI-kandidater beräknas en gång; fyra parallella jobb och säker fallback kvar. Live Nation UK behåller festivalurval och full sidindelning; ETag-provet gav ingen tydlig tidsvinst. Byt inte HTTP-transport utan test av TLS, proxy, cookies, redirect och nycklar.
- [#193](https://github.com/mormis89/konsertkalender/pull/193) och [#198](https://github.com/mormis89/konsertkalender/pull/198): Nortic använder tillåtna publika kategorier/sitemap/eventsidor, prioriterar relevanta poster utan att utesluta sitemap-kön. Konsertmarkerade poster/MusicEvent går vidare till befintligt urval; felkategoriserade festivaler kan saknas. Max 180 detaljanrop/150 s startbudget, minst 1 s paus enligt robots, avbrott och beständig Retry-After vid 403/429/503. Lastmod och kontrolltid cachas, omkontroll efter 30 dagar (7 utan lastmod) när budget räcker. Kallstart är ofullständig; kölogg är information, faktiska källfel larmas. Inga interna API:er eller nycklar. Källa/cache och MetalGigs-cache följer artifact-stegen i uppdatera.yml och sparas i repot; tillfällig kallor.json är ignorerad.
- [#197](https://github.com/mormis89/konsertkalender/pull/197): max 60 saknade genregrupper, på lugna dagar max 5 äldre; TTL 180/60/30 dagar för verifierad/osäker/okänd, nätfelsbackoff 1–14 dagar. MusicBrainz först, Wikidata delad budget, Metal Archives stopp vid nätfel, Deezer reserv. Behåll tidigare genre vid fel. Summer Breeze stöder h3/span för teasertiteln. Historiska mätningar och stickprov finns i respektive PR; följ upp faktiska tider och datatäckning i ordinarie drift.
- Rensa oanvänd kod och gamla utvecklingsanteckningar i små testade PR:er. Slå inte ihop moduler, flytta cachefiler eller ändra arbetsflöden utan mätbar nytta; genererade driftfiler och återställningsrutiner bevaras.

## Spara tokens
- Aktuella beslut och nästa steg finns i avsnittet "Projektstatus" ovan. Uppdatera det kort i samma PR vid väsentliga ändringar; GitHubs commit- och körhistorik är facit för version och tid.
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
- `genre.py` – Wikidata/Wikipedia-fakta, genre (`genre_och_reserv`, `synka_genre`), `genretax.py` (taxonomi, viktat genreval, ren logik); Metal Archives via curl (`ma_genre`)
- `berika.py` – `cmd_berika`, spellistor, `cmd_festivaler`, `cmd_status`, id-overrides
- `bygg.py` – `cmd_bygg` (skriver data.js), rensa passerade
- `auto.py` – avisering/mejl, `cmd_auto` (hela uppdateringen), `cmd_testmejl`
- `konsert.py` – bara kommandotabell + star-import (spotapi_hamta.py använder `konsert as K`)
- `spotapi_hamta.py` / `spotapi_ihop.py` – SpotAPI-hämtning (delas upp i delar av workflowen) och sammanslagning
- `delningssidor.js` – delningssidor `s/<slug>.html`; `lankkoll.py` – länkkoll; `bygg_artifact.py` – en-fils-version
- Data: `regler.json` (källregler), `id_overrides.json`, `biljettlankar.json`, i roten `kalender.json` (källa till data.js), `band.json`, `hoppade.json`, `kallhalsa.json`, `spotapi_ogiltiga.json`, `streamclout_anrop.json`, `favoriter.txt`
- Sajten: `index.html` (HTML), `sajt.css`, `sajt-logik.js` (K: gemensam logik), `sajt-app.js` (appen). `data.js` genereras – redigera aldrig för hand.
- `.github/workflows/`: `uppdatera.yml` (dagligen ca kl. 05–06 svensk tid: hämta, SpotAPI, auto, bygg, Pages), `test.yml` (röktest, bara manuellt), `lankkoll`, `felvarning`, `stada`, `tagga`, `testmejl`, `sla-pa-igen`.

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
  manuella steg. Inga nya kostnader utan Tims uttryckliga godkännande.

## Regler
- Tim ger både Claude och ChatGPT/Codex stående tillåtelse att merga små och medelstora ändringar med låg risk automatiskt efter relevanta kontroller. Stora, riskabla eller driftkritiska ändringar kräver separat godkännande; stanna vid testfel eller väsentlig osäkerhet. Ändringar av urval, schema och kostnader kräver fortsatt uttryckligt godkännande.
- Rör inte datafältens schema (F, C, SID, GN … i data.js) utan att sajten ändras samtidigt.
- Liknande artister bara för konsertband. Inga betalda API:er (Last.fm, Ticketmaster, Chosic).
- PR-text: börja med attributionsraderna som projektet kräver.
