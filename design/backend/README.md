# Feedbacksynk – separat backend

Koden är förberedd för en Cloudflare Worker på gratisnivån. Ingen tjänst
eller GitHub App har skapats automatiskt. Säkerhetsgränsen är origin
https://mormis89.github.io och repo mormis89/konsertkalender.

## Engångskonfiguration
1. Skapa ett särskilt GitHub-ärende för Studiofeedback. Ärenderubriken bör
   vara `Studiofeedback – automatiska uppdateringar`. Ärenderubriken och
   samtliga kommentarer är offentliga om repot är offentligt.
2. Skapa en privat GitHub App under Developer settings, med åtkomst till
   endast konsertkalender, Issues: Read & write och Metadata: Read, inga
   andra behörigheter eller webhooks. Installera appen i det repot.
   Lägg in Workerns exakta HTTPS-url följd av /callback som callback URL.
3. Skapa en Worker på gratisplanen. Driftsätt worker.mjs som ES-modul.
   Använd Worker Secrets för CLIENT_SECRET, SESSION_KEY (32 slumpbyte
   base64url, kan skapas med `node -e "console.log(require('crypto').randomBytes(32).toString('base64url'))"`),
   och CLIENT_ID. Sätt OWNER_LOGIN till mormis89 och FEEDBACK_ISSUE till
   det dedikerade ärendets nummer. Dela aldrig värden i chat eller commit.
4. Sätt `syncOrigin` i design/index.html till Workerns verifierade
   HTTPS-origin; gör en separat granskad PR. Knappen är avstängd tills dess.
5. Logga in via Studio → Översikt → Anslut GitHub. Bekräfta att feedback
   får publiceras. Efter test, se att en kommentar har skapats och att
   inga andra resurser har ändrats.

## Beteende
GitHub Appens användartoken lämnar aldrig Workern i klartext. Den kortlivade
krypterade sessionsbiljetten i sessionStorage gäller bara feedback-API:t,
högst åtta timmar och samma flik. OAuth-state krypteras, callback kontrollerar
ägarens login och Studio kontrollerar nonce. Inga tokens i loggar eller
query-parametrar; callbackfragmentet tas bort omedelbart. Ny flik eller
utgången session kräver ny auktorisering. GitHub Appens användartoken
återkallas vid behov i GitHub Settings → Applications.

Synken skickar ändrade designer i omgångar efter 2,5 s inaktivitet.
Varje kommentar innehåller JSON med variantindex och senaste ändring.
Gamla kommentarer skrivs inte över. Vid nätfel eller 401 är lokal kö kvar;
använd Synka nu, ny ändring eller återanslut. Vid mycket stora poster kan
export användas. ChatGPT/Claude läser ärendets kommentarer och väljer
nyaste `updated` per variant. Lokala ändringar före första anslutning
inkluderas. Feedback från andra enheter importeras inte automatiskt ännu.
Ett misslyckat svar efter att GitHub redan accepterat en kommentar kan
orsaka en identisk kommentar vid återförsök; senaste ändring gäller.

Kör `node design/backend/test.mjs` för isolerade API-tester med mockade
GitHub-svar. Gör ett riktigt inloggningsprov först efter konfiguration.
Inga schemalagda körningar eller produktionsfiler behöver ändras.
