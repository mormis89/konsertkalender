# Riffkalendern – designstudio

Utgå från aktuell produktionsdesign, inte generiska nya mallar. Behåll identitet, verkliga artistbilder, navigation och kalenderfunktioner. Förbättra UX, typografi, hierarki, färg, startsidor och små placeringar. Visa hela sidan i vanlig webbläsare. Testa dator och mobil före presentation. Spara varje variant och feedback i GitHub; återupprepa inte avvisade idéer. ChatGPT och Claude läser denna fil och FEEDBACK.md innan designarbete. Använd befintlig genererad data; inga extra scrapers eller betaltjänster. Produktionsdesign ändras först efter Tims godkännande. Publicering får inte ändra insamlingsschema eller urval.

## Teknik och tester
Studion hämtar originalets HTML från samma publicerade sajt och visar den i en iframe med sandbox och tillfällig lagring. Den använder befintlig CSS, JavaScript och genererad data; externa länkar är avstängda i förhandsvisningen. Varianter väljs i varianter.js och kan länkas med ?variant=6. Test: node tests/designstudio.js (Playwright), samt tests/smoke.js för originalet. GitHub Actions testar designändringar i PR och sparar skärmbilder för jämförelse.
