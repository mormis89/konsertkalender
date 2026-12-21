# Riffkalendern – designstudio

Utgå från aktuell produktionsdesign, inte generiska nya mallar. Behåll identitet, verkliga artistbilder, navigation och kalenderfunktioner. Förbättra UX, typografi, hierarki, färg, startsidor och små placeringar. Visa hela sidan i vanlig webbläsare. Testa dator och mobil före presentation. Spara varje variant och feedback i GitHub; återupprepa inte avvisade idéer. ChatGPT och Claude läser denna fil och FEEDBACK.md innan designarbete. Använd befintlig genererad data; inga extra scrapers eller betaltjänster. Produktionsdesign ändras först efter Tims godkännande. Publicering får inte ändra insamlingsschema eller urval.

## Teknik och tester
Studion hämtar originalets HTML från samma publicerade sajt och visar den i en iframe med sandbox och tillfällig lagring. Den använder befintlig CSS, JavaScript och genererad data; externa länkar är avstängda i förhandsvisningen. Varianter väljs i varianter.js och kan länkas med ?variant=6. Test: node tests/designstudio.js (Playwright), samt tests/smoke.js för originalet. GitHub Actions testar designändringar i PR och sparar skärmbilder för jämförelse.

## Roadmap – Studio 2.0 (2026-12-20)

Alla etapper är godkända för utveckling. Separata testade PR:er; produktionen
förblir oförändrad tills Tim uttryckligen godkänner designbyte. Inga nya bilder,
datakällor, kostnader eller ändringar av insamlingsschemat.

1. Navigering (pilar/tangentbord), favoriter, betyg, kommentarer, avvisa/arkivera/
   återställ, helskärm och tio genomarbetade, tydligt skilda koncept.
2. Jämför två designer eller originalet sida vid sida; dator, surfplatta, mobil.
3. Interaktiv redigerare: färger, typsnitt, textstorlek, knappar, mellanrum,
   hörn och komponentplacering; ångra/återställ och extrahera färg från befintlig bild.
4. Byggare: kombinera återanvändbara komponenter, flytta/visa/dölj sektioner,
   spara egna varianter, slumpa kombinationer, lås valda egenskaper.
5. Versioner; import/export av design och feedback, punktkommentarer,
   automatiska tillgänglighetskontroller, prestandajämförelser, publiceringskandidater.

### Etapp 1 – teknikbeslut

Originalet (index 0) är skyddad referens. Index 1–10 behålls och arkiveras som
standard; gamla länkar fortsätter att fungera. Nya koncept får index 11–20.
Studion använder samma sandboxade iframe och befintliga kalenderfunktioner.
Feedback lagras lokalt i webbläsaren under riffstudio.feedback.v2, separat från
produktion; den synkas inte till GitHub automatiskt (export/import planeras).
Designförslag och gemensam feedback dokumenteras här och i FEEDBACK.md.
Ingen ny runtime-dependency. Publicering sker via befintlig Pages-adress.

### Etapp 2 – jämförelse

A följer befintlig navigering och feedback. B är en oberoende referens med
egen tillfällig lagring och skapas bara vid jämförelse. Byt plats med ⇄ för
att bedöma B. Original är alltid variant 0. Exempel på delbar länk
`?variant=11&compare=0&width=820`. Feedback följer aldrig med i länken.

Automatisk bredd följer hela studion. Fasta bredder är 1440, 820 och 390 CSS-px.
Båda ramarna skalas efter layout, med höjd anpassad till tillgänglig yta.
Vid högst 720 px staplas panelerna. Byte över 1000 px laddar om respektive
förhandsvisning och återställer dess tillfälliga kalenderläge.

### Feedbackutbyggnad

Översikt med sortering, komponentbetyg, åtgärdsstatus och punktkommentarer
kopplade till element i vy A. Import/export av JSON; nyare lokal feedback
bevaras vid import. Punktval använder befintlig sandbox med meddelanden
från rätt iframe. Backend för opt-in GitHub App-synk är förberedd under
design/backend/README.md. Synk aktiveras först efter att ägaren konfigurerat
GitHub App och kostnadsfri Worker; före dess fungerar feedback lokalt.

### Etapp 3 – interaktiv redigerare

Redigering i vy A som CSS-överlagring med validerade inställningar:
accent, bakgrund, kort, text, sidhuvud, typsnitt, textstorlek, radie,
avstånd, knappar och vänster/höger listplacering på dator. B visar
grundkonceptet, originalvariant 0 är låst. Utkast sparas per design
i localStorage; ångra (50 steg per session) och återställ.
Färgpalett från synlig artistbild beräknas lokalt med Canvas där
bildserverns CORS tillåter det. Inga nya bilder eller källor.

### Etapp 4 – lokal designbyggare

Bibliotek med recept från de tio befintliga koncepten. Välj palett,
typografi, navigation, kort och fokusbild separat; gruppernas CSS-regler
läggs ovanpå grundkonceptet. Slumpa olåsta grupper, flytta sektioner eller
visa/dölj fokusbild, statistik och kort i startsidan. Spara kombinationen under
eget namn som ny lokal variant. Grundkoncept och tidigare sparade versioner
behålls. Egna varianter har UUID så synkad feedback kan identifiera dem;
lokala index är stabila i samma webbläsare. Originalet är fortsatt låst.

### Etapp 5 – historik och kvalitet

Versioner sparas lokalt med recept och tidsstämpel, kan återställas och
ångras. Projekt-JSON innehåller eget bibliotek, inställningar, feedback och
versionshistorik; import slår ihop via stabila ID:n och bevarar befintliga
lokala utkast. Kandidatmarkering och filter skapar inget publiceringsbeslut.
Kvalitetsvyn gör en avgränsad automatisk kontroll av grundfärgers WCAG-kontrast,
namn på synliga kontroller och alt-attribut. Den visar även DOM-storlek,
CSS-överlagring och observerad frameladdtid i A/B. Inte en fullständig
WCAG-granskning eller ett reproducerbart prestandabenchmark; nät och cache
kan skilja sig. Inga extra runtime-beroenden eller ändringar av produktion.

### Redigerbar originalkopia

Original 0 är fortsatt skyddad. Redigera kopia skapar en lokal variant med bas 0, öppnar redigeraren och lämnar produktionsdesignen oförändrad. Kopian kan återställas och sparas som en ny variant.

### Separat experiment – Design Lab (GrapesJS)

Tim vill pröva en färdig visuell redigerare innan Studio byggs vidare.
Labbet publiceras på `/design-lab/` utan att ersätta `/design/` eller
produktionssajten. Källfiler finns under design/lab/. Originalets kalender
renderas i en separat sandbox och blir en statisk, redigerbar kopia med samma
artistbilder och CSS (de första 20 konsertraderna för snabb redigering; testvyn har full kalender). Dator, surfplatta och mobil har egna utkast eftersom
originalets JavaScript flyttar komponenter vid olika brytpunkter. Lokal
lagring och export (projektdata, HTML och CSS för aktiv vy) skriver aldrig till
GitHub. Testvyn kör originalets kalenderfunktioner isolerat; struktur- och
stiländringar i editorn överförs inte dit eller till produktion. Ingen import
av godtycklig HTML eller JavaScript. Labbet är ett experiment, inte en ersättare
för nuvarande Studio eller en färdig publiceringsprocess.

GrapesJS Core 0.23.9 (BSD-3-Clause), oförändrade gzip-komprimerade
distributionsfiler och licens från npm-paketet. `publicera.sh` packar upp dem
lokalt vid Pages-publicering; ingen npm-installation, CDN, extern
redigerartjänst eller ny datainsamling krävs. Båda publiceringsflödena kopierar
labbet som separat, icke driftkritisk katalog. Test: `node tests/designlab.js`.

### Fler GrapesJS-verktyg

Labbet har en panel för komponentegenskaper, bildväljare med bilder från
originalet, lokal projektimport och redigering av HTML och CSS för aktiv
skärmstorlek. Innehåll med aktiva skript och inbäddade ramar avvisas.
GrapesJS Basic Blocks 1.0.2 (BSD-3-Clause) paketeras lokalt med licens.
Enheterna har fortfarande separata utkast och testvyn visar originalet.

### Design Lab – snabbval för kalenderns befintliga CSS

Menyytan på dator ritas av ett pseudoelement, så snabbvalet ändrar både
det och menybakgrunden. Snabbval finns även för turnémärkning, korttext
och startsidans NY-märken. Reglerna sparas i det aktuella GrapesJS-utkastet.
Kortens snabbval gäller hela vyn och följer med kort som flyttas till ett
annat block. Ursprungs-CSS som bygger på andra föräldrar kan fortfarande
ändras när andra element flyttas. Dator, surfplatta och mobil är fortsatt
separata utkast. Interaktiv testvy visar fortfarande originalet.

### Fyra nya fokusförslag

Konsertbiljetten, Scenen, Affischen och Upptäck har lagts till som 14–17.
Befintliga förslag 11–13 behålls. Bildlagret använder contain och har en
särskild mobilvy. Ingen bildgenerering eller ändring av produktionen.
Lokala feedback-, utkast- och byggarindex från 14 flyttas fyra steg vid
första laddning, med säkerhetskopia i localStorage, så sparade egna varianter
inte blandas ihop med de nya inbyggda indexen. Gamla numeriska länkar till
egna varianter kan dock behöva väljas på nytt.
