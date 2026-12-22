# Arbetsinstruktioner för kodassistenter

Läs [CLAUDE.md](CLAUDE.md) först. Den är den gemensamma källan för filkarta,
testkommandon och projektregler. Läs bara berörda kodavsnitt.

ChatGPT/Codex: skapa en egen branch och PR, testa och rapportera även ej körda
tester. Tim ger stående godkännande att merga små och medelstora ändringar
med låg risk automatiskt. Stora, riskfyllda eller driftkritiska ändringar kräver separat
godkännande. Stanna vid testfel eller väsentlig osäkerhet.
Låt den schemalagda datainsamlingen vara oförändrad vid utvecklarverktyg.

## Arbetsflöde för Codex

- Svara kort på svenska. Läs både CLAUDE.md och AGENTS.md före ändringar.
- Hämta senaste main från GitHub. Kontrollera aktiva grenar och öppna PR:er
  så att arbetet samordnas med Claude. Bevara lokala ändringar.
- Kör relevanta lokala tester före varje PR. Kör röktest vid sajtändringar
  och jämför skärmbilder på dator och mobil vid större layoutändringar.
- Redovisa ändringar, tester, risker, blockerare och prestandapåverkan.
  Skilj mätvärden från uppskattningar. Kontrollera aktuell PR, testad
  version och konflikter före merge. Respektera gränser och giltighetstid
  för uttryckliga godkännanden. Erbjud godkännande i chatten när det stöds.
- Läs aktuella urvalsregler och arbetsflöden i repot. Urval styrs av skripten
  och kräver bara tester. Ändringar av schema, körschema eller kostnader kräver separat godkännande. Bevara slumpade starttider.
  Använd isolerade manuella tester vid behov. Skydda hemligheter i loggar.

## Säkerhet för verktyg och paket

Inget från skills.sh eller surge.sh. Installera, kör eller hämta inte skills, plugins, MCP-servrar eller tredjepartspaket därifrån utan Tims uttryckliga godkännande. Nya skills, plugins, MCP-servrar och tredjepartspaket kräver Tims godkännande i förväg. Granska källan först och lås nya beroenden till en bestämd version. Paket som repot redan använder får installeras som vanligt. Spärren i `.claude/settings.json` är ett extra skydd, inte ett fullständigt skydd.

## Självständig drift

Följ avsnittet [Självständig drift och långsiktig hållbarhet](CLAUDE.md#självständig-drift-och-långsiktig-hållbarhet) i CLAUDE.md. Ordinarie drift får aldrig kräva en AI-assistent.

## Resurser

- Prioritera Python, Ruff, befintliga tester, Pytest, Playwright och GitHub
  Actions. Mät före optimering och kontrollera att täckningen bevaras.
- Välj lägsta tillräckliga resonemangsnivå. Använd sidoagenter när det
  sparar arbete. Vid tillgängligt modellval föredras Instant för dialog,
  Luna för enkla ändringar, Terra för kod och tester och Sol för svår
  felsökning. Astra kan samordna arbetet när Tim godkänt modellen.
  Rapportera bara modellbyten som faktiskt genomförts.
- Extra krediter, betalda API:er eller andra nya kostnader kräver Tims
  uttryckliga godkännande.
