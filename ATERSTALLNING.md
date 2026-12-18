# Felsökning och återställning

GitHub Actions kör uppdateringen och GitHub Pages publicerar sajten. Ordinarie drift kräver inget lokalt verktyg eller någon AI-tjänst.

## Kontrollera en körning

Öppna Actions i GitHub och välj **Uppdatera kalendern**. Välj den misslyckade körningen och öppna det röda steget. Källfel och uteblivna eller ovanligt få evenemang rapporteras som larm. Testa källan igen genom **Run workflow** efter att orsaken åtgärdats. Starta inte en ny uppdatering samtidigt som en annan körning pågår.

Om valideringen misslyckas sparas och publiceras inte den uppdatering som har underkänts. Granska meddelandet och jämför kalender.json med senaste fungerande version. Validatorn kontrollerar obligatoriska fält, datum, länkformat, identiska poster, större antalstapp samt att data.js motsvarar kalender.json. Länkkollen kontrollerar veckovis om länkar faktiskt svarar.

En avsiktlig borttagning eller flytt kan behöva göras som en granskad kodändring. Rätta felet och kör uppdateringen igen. Kontrollera att körningen publicerar rätt version.

## Återställ till tidigare version

1. Öppna repots **History** för kalender.json och välj en commit där kalendern fungerade. Öppna även data.js från samma commit.
2. Skapa en ny branch från aktuell main. Återställ kalender.json och data.js från samma commit på den nya branchen. Behåll nyare programkod. Kontrollera om även andra avsiktliga dataändringar från tiden efter den valda versionen ska återföras.
3. Kör python3 verktyg/validera_data.py och granska ändringarna. En avsiktlig stor återställning kan kräva att valideringsfelet granskas och hanteras som en separat kodändring.
4. Skapa en pull request och granska skillnaderna. När ändringen har mergats publicerar arbetsflödet **Publicera sajten** de återställda filerna. Kontrollera körningen i Actions och verifiera sidan.

Git sparar tidigare commits. Radera inte historiken och lägg inte API-nycklar i filer eller loggar. Hemligheter hanteras via GitHub Secrets.
