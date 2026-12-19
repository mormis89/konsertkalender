# Nortic – test och källoptimering

Nortic är ett förslag i en separat PR. Slå inte ihop innan täckning och belastning
har utvärderats. Källan hämtar bara publika `robots.txt`, `sitemap-events.xml`
och eventsidor på tickets.nortic.se. Inga interna API:er, checkout-sidor eller
nycklar används. Kontrollera aktuella användarvillkor före drift; inget
publikt API-avtal för evenemang har verifierats.

## Drift

- `nortic: true` i verktyg/regler.json aktiverar källan. PR:en lämnar false
  tills köstorleken och den faktiska unika nyttan är verifierade.
- Endast konsertmarkerade poster eller MusicEvent läses till konsertinsamlingen.
  Festivaler utan konsertmarkering täcks inte. Befintliga urvalsregler används.
- Normaliserade poster (även tomma resultat) och sitemap-lastmod sparas i det
  redan beständiga kallor.json, via befintliga artifact-steg. Inget nytt schema
  för kalender.json och ingen ändring av schemat i GitHub Actions.
- Oförändrade poster återanvänds i högst 30 dagar, eller 7 dagar utan lastmod.
  Cacheversion ändras om parsern ändras så att tidigare resultat behöver läsas om.
- Högst 180 detaljanrop och 150 sekunders startbudget per körning, minst en
  sekund mellan anrop (längre om robots.txt anger det). Ett pågående anrop kan
  överskrida tiden med upp till sin timeout. HTTP 403, 429 och 503 avbryter
  källan; gamla cacheposter bevaras. Återstående arbete rapporteras.
- Kallstart är avsiktligt ofullständig. Varken full täckning eller hållbar
  tömning av kön är verifierad. Om inflödet överstiger budgeten måste metoden
  ändras, inte bara hastigheten höjas. Artistnamn från titlar och olika
  arenanamn kan behöva ytterligare validering mot befintliga källor.

Lokalt liveprov: 2 319 poster i sitemap, tre detaljanrop och 3 cacheposter på
12,9 s, inga konserter bland de tre. Två riktade liveprov gav Beherit (2,7 s)
och Sportlov (2,6 s) med datum, stad och genre. Det visar att parsern fungerar
för exemplen, men inte att en komplett genomsökning är snabb eller lönsam.

## Övriga källor: prioriterade nästa steg

Källhälsan 19 december 2026 visar: Live Nation UK läste 1 235 poster på 50,5 s
(endast festivaler används), spelning.se 1 493 på 25,8 s, MetalGigs 60 på
15,5 s, Billetto SE 55 på 2,5 s. Genomgången filtrerade 514 redan kända
kalenderposter och 936 pop/mjuk genre-poster. Det betyder inte lika många
onödiga HTTP-anrop; list-API:n levererar många poster i samma svar.

1. MetalGigs: cache för per-gig JSON-LD, villkorliga HTTP-anrop där servern
   stöder dem; återläs periodiskt och vid ändring, behåll vid fel. Mät antal
   detaljanrop, träffar, ändringar och körtid.
2. Live Nation UK: kontrollera dokumenterat serverfilter för festivaler,
   jämför full täckning före ändring. Behåll nuvarande listning tills dess.
3. Tickster-status: mät antal enskilda anrop, gemensam hostbegränsning,
   villkorliga anrop där möjligt. En 1 s paus per tråd är inte en global gräns.
4. Gemensam HTTP-hantering: undvik dubbla omförsök på käll- och anropsnivå;
   respektera 429/Retry-After och avbryt vid åtkomstnekad 403. Återanvänd
   anslutningar om test visar nytta och inga nya driftberoenden behövs.
5. Artistdata: cache finns redan och SpotAPI uppdaterar gamla poster selektivt;
   delad kandidatlista för fyra jobb kan spara upprepade beräkningar.

Kontrollera före optimering att stödda källfilter, villkorliga anrop och cache
inte döljer nya eller flyttade bokningar. Inga urvalsregler eller scheman ska
ändras utan separat godkännande.
