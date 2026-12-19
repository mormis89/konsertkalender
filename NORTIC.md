# Nortic – ordinarie källa med begränsad hämtning

Nortic är aktiverad enligt Tims beslut (`nortic: true` i
`verktyg/regler.json`). Publik hämtning med begränsad belastning; följ upp
faktiska bidrag och körtid vid ordinarie körningar. Inga interna API:er,
checkout-sidor eller nycklar används.
Källan läser bara publika robots.txt, sitemap och tillåtna eventsidor på
tickets.nortic.se. Konsertmarkerade poster och MusicEvent går vidare till
befintligt urval; festivaler utan sådan markering kan saknas.

## Drift och cache

- Normaliserade poster (även tomma resultat), sitemap-lastmod och
  kontrolltid sparas atomärt i `nortic_cache.json`. Filen är inte git-ignorerad.
  Båda artifact-överlämningarna i uppdatera.yml inkluderar filen, så att den
  kan sparas i repot med befintligt git add -A. Den försvinner alltså inte
  mellan dagliga lyckade uppdateringar.
- Ändrad lastmod kontrolleras på nytt. Oförändrade poster kontrolleras
  senast efter 30 dagar, eller 7 dagar om lastmod saknas, förutsatt att
  detaljbudgeten räcker. Äldre väntande poster varvas med nya ändringar.
- Max 180 detaljanrop och 150 sekunders startbudget per körning, minst en
  sekund mellan anrop (längre om robots.txt anger det). Ett påbörjat
  anrop kan avslutas efter startbudgeten. HTTP 403, 429 och 503 avbryter
  källan; tidigare resultat behålls och serverns Retry-After (minst en
  timmes paus) sparas i cache. Inga ytterligare försök under pausen.
- Ingen ändring av schemat, urvalsregler eller kalenderformat.
- Kallstart är ofullständig, och kön kan växa om inflödet är större än
  budgeten. Rapportera köstorlek och mät unika bidrag vid drift.

## Utförda kontroller

19 december 2026: 2 319 poster i sitemap, tre detaljanrop och 3 cacheposter
på 12,9 s, inga konserter bland de tre. Två riktade liveprov gav Beherit
(2,7 s) och Sportlov (2,6 s) med datum, stad och genre. Av åtta relevanta
stickprov fanns sex redan i kalendern; de två övrigas slutliga urval är
inte bekräftat. Publik konsertkategori har omkring 44 sidor och saknar
verifierat rock/metalfilter. Publik sökning på metal gav inte verifierade
filtrerade träffar. Full täckning är inte verifierad.

Ett litet isolerat nätprov kan köras från repots rot, utan skrivning,
publicering eller nycklar (respektera alltid eventuell paus från tidigare
prov och kör inte om efter åtkomstnekad):

    PYTHONPATH=verktyg python -c 'import nortic; ut, cache, varningar = nortic.hamta({}, max_detaljer=5, max_sekunder=30); print([(e["namn"], e["datum"], e["stad"]) for e in ut]); print(varningar)'

## Kvarvarande optimeringar

Live Nation UK: publika filter för plats, datum och genre har verifierats,
men inget serverfilter som säkert returnerar alla festivaler. Den
kuraterade festivalsidan är inte en verifierat komplett ersättning. Behåll
befintlig hämtning. HTTP-anslutningspoolning kan ge nytta men ett byte från
urllib behöver en kontrollerad mätning av faktisk vinst och regressioner
för proxy, TLS, omdirigeringar och felhantering. Inget transportbyte införs
utan detta. Se även KALLOPTIMERING.md för tidigare genomförda förbättringar.
