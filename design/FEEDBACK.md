# Designfeedback

- Tidigare tio fristående designer avvisades: för långt från originalet.
- HTML-bilagor i ChatGPT gav felaktig helhetsbild. Använd publicerad webbläsarvy.
- Ägaren vill jämföra små UX-förbättringar, alternativa startsidor och färger med originalet. Inga nya bilder behövs.

## 2026-12-20 – uppdaterat uppdrag från ägaren

- De tio små CSS-varianterna (01–10) avvisas som för lika och fantasilösa;
  arkivera dem, behåll originalet och gamla länkar.
- Eftersträva professionella, distinkta layouter, startsidor, navigation,
  typografi, paletter, knappar samt konsert- och festivalpresentation.
- Återanvänd verkliga artistbilder, kalenderdata och funktioner. Inga nya bilder.
- Nya förslag behöver inget separat konceptgodkännande; följ projektets merge-regler.
- Senaste feedback ersätter den tidigare preferensen för enbart små UX-ändringar.

- Etapp 2 (2026-12-20). Ägaren vill kunna jämföra två valfria koncept eller
  använda produktionsdesignen som referens på dator, surfplatta och mobil.

- Ägaren vill att feedback kan läsas från GitHub utan manuella filexporter.
  Kostnadsfri GitHub App med separat backend och säker inloggning godkänd
  för förberedelse. Lokal feedback och export ska finnas kvar som reserv.
  2026-12-23: Synken togs bort oanvänd när ägaren godkände städningen.

- Ägaren vill testa en separat GrapesJS-studio för att utvärdera färdiga
  redigeringsverktyg i stället för att bygga om all funktionalitet själva.
  Den befintliga studion och produktionsdesignen ska vara kvar.
  2026-12-23: ägaren skrotade Design Lab (GrapesJS). Det gav inget mot att ändra
  sajt.css direkt. /design/ finns kvar för testversioner.

- 2026-12-21 (ägaren): alla tidigare koncept (GPT:s tio och Claudes fyra färgvarianter) rensades bort; ägaren vill inte behålla något av dem. Han vill ha olika upplägg och fräscha idéer, inte bara färgskalor, men inte överdrivet spaceade. Index 1–10 är kvar som arkiverade platshållare (studiokoden räknar med dem).
- Nya förslag 11–14 (ägaren 2026-12-21): de fyra hela layouterna föll inte i smaken och ersattes av fyra upplägg för fokusbilden (Helbild, Delad, Bildband, Ram), eftersom bildens form (foto, logotyp, omslag) ställer till det. Ägaren: går inget bra tillbaka till tidigare utseende.
- 2026-12-21 (ägaren): fokusbilden ska göras bra och kreativt. Fyra nya upplägg 15–18 (Duoton, Glasremsa, Skivomslag, Diagonal) utöver 11–14.
- 2026-12-21 (ägaren): fokusförslagen 11–18 rensades; ingen blev bra (för mycket kapas, eller hård kant mot infokortet). Riktning: bilden i rätt storlek med snygg fade in i infokortet. Nya 11–13 (Fade vänster, Fade runt om, Infokort) använder bildens proportion via --r (sätts av sajt-app.js).
- 2026-12-21 (ägaren): fyra ytterligare fokusförslag ska läggas in utan att
  ersätta de befintliga. Hela artistbilder ska visas och beskärning undvikas.
- 2026-12-21: Spotify ger som mest 640 px för artistbilder (i.scdn.co ab6761610000e5eb); Deezer ger 1000 px (picture_xl) gratis men kan vara en annan bild/felmatchning. Claudes studiovarianter 8–10 (index 18–20): Spotify-header (vinjett + korn), Dice-kort (lodrät fade in i kortet), Fade + kvalitetsfilter. Nr 8 och 9 beskär bilden medvetet; 10 visar den hel. Sparade lokala index flyttas av en andra migrering (builtin-18-21).

- 2026-12-21: ägaren vill använda Fokus 8 (Spotify-header) nu när bilderna är 1000 px. Fokus 11–14 testar fyra sätt att hålla texten läsbar: gradient-scrim, glasruta, progressiv blur, textskugga.

- 2026-12-21 (ägaren bad om visuella förslag för statistikytan bredvid fokusbilden): fem förslag (sidan borttagen 2026-12-23) (Riffpulsen, Upptäck mer, Vad är du sugen på?, Nästa för dig + Just nu, Blandningen). Väntar på ägarens val; produktionen oförändrad.
- 2026-12-21 (ägaren): gillar 1 (Riffpulsen) men befarar dubbelinfo mot startsidans listor, och slump/roliga filter i 3. Frågade efter inforuta kopplad till fokusbilden: nya förslag 6 (Bandet i fokus) och 7 (Slumphjulet).
- 2026-12-21 (ägaren): 6 delar uppmärksamheten; vill ha infon vid hover på fokusbilden. Gillar 7 men rubrikerna ska slipas och småbilderna kanske bli mindre. Skiss 8 (hover, lugnare rubrik, små kort) skickad som bild, inte publicerad.
- 2026-12-21 (ägaren): vill att namnet på fokusbilden lyfter vid hover och infon dyker upp där; rutan till höger utgår från förslag 7; små kort avvaktar. Förslag 8 "Namnet lyfter" publicerat.
- 2026-12-21 (ägaren): älskar namnlyftet. Ville ha Spotifyikoner, kort artistruta (ej liknande), mjukare rörelse, nedtoning bara bakom texten, samma för festivaler; bort med Fredag/lördag. Infört i förslag 8.
- 2026-12-21 (ägaren): förslag 8 godkänt och infört på riktiga sajten.
- 2026-12-22 (ägaren): slumphjulet passar inte för festivaler (få). Valde förslag 12 (nedräkning, prickrad, nya line-uper); favoritbaserade idéer avvisade. Infört på sajten.

- 2026-12-26: ägaren bad om en helt ny uppbyggnad av sajten och gillade första skissen. Andra vändan (utan typiska AI-drag: inga kort med skugga, inga piller, ett stort band per månad) ligger klickbar i design/ny/ (/design/ny/). Kalendern är startsidan. Produktionen oförändrad.
