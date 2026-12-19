# Konsertkalender – aktuell projektstatus

Senast verifierade huvudversion före denna ändring: **2026-12-19 15:36 CET**,
[`5274b4d`](https://github.com/mormis89/konsertkalender/commit/5274b4d017ba3363270adb6577e4e9a0d85d9ce2).
Aktuell version och tid hämtas från [main-historiken](https://github.com/mormis89/konsertkalender/commits/main/);
PR-nummer och commit-ID är versionsreferenser, inga extra versionsnummer behövs.

## Status
- #190: HTTP/cache och delad SpotAPI-kandidatlista (fyra parallella hämtningar kvar).
- #193: Nortic aktiverad med beständig cache och begränsad hämtning.
- #197: genreoptimering, Wikidata-budget och Summer Breeze-parser; mergad.
- Senast verifierad fullkörning: [50496564559](https://github.com/mormis89/konsertkalender/actions/runs/50496564559),
  lyckad publicering, cirka 12 min 25 s före #197.
- Denna ändring: Nortic prioriterar publika konsert-/festivallistor vid stor kö,
  men behåller hela sitemap-kön. Sidindelningen kan ge samma sida upprepade
  gånger; kontrollen stoppar sådana svar. 29 källtester, 10 nättester och urvalstest godkända lokalt.
  Ingen ny fullkörning eller mätt tidsvinst ännu.

## Nästa steg
- Följ upp faktisk körtid och unika nya bokningar efter nästa dagskörning.
- Undvik ytterligare Nortic-utredning om inte driftloggar visar ett konkret problem.
- Öppna testutkast #187, #166 och #170: kontrollera om de fortfarande behövs innan arbete.

## Samordning
ChatGPT och Claude: läs denna korta status och relevanta öppna PR:er före arbete.
GitHub är facit för aktivt arbete, merge-status, datum, tester och körningar:
[öppna PR:er](https://github.com/mormis89/konsertkalender/pulls),
[Actions](https://github.com/mormis89/konsertkalender/actions).
Uppdatera denna fil kort vid väsentliga beslut/ändringar i samma PR. Duplicera
inte historik som redan finns i GitHub och gör inga separata statuscommits för
ordinarie datakörningar. Ingen del av driften beror på denna fil eller AI.
