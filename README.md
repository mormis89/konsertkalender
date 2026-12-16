# Konsertkalender

Metal- och rockkalender för festivaler och konserter i Sverige och Danmark 2027–2028.

Sajten uppdateras automatiskt måndag, onsdag och fredag morgon av GitHub Actions
(`.github/workflows/uppdatera.yml`). Skriptet `verktyg/konsert.py auto`:

1. hämtar konserter från Live Nation (SE/DK) och spelning.se,
2. uppdaterar biljettstatus, pris och direktlänkar,
3. lägger in nya rock- och metalkonserter (populära band och gränsfall enligt Deezer),
4. hämtar topplåtar och bandbilder (Deezer, och Spotify om nycklarna finns),
5. tar bort konserter och festivaler som redan har varit (de sparas i `arkiv.json`),
6. bygger `data.js` och publicerar sajten.

Vad som lades till syns i `rapport.md`. Regler (länder, gränser, uteslutna band) finns i
`verktyg/regler.json`.

Spotify-nycklarna ligger som hemligheter i repots inställningar (Settings → Secrets and
variables → Actions: `SPOTIFY_CLIENT_ID` och `SPOTIFY_CLIENT_SECRET`), aldrig i koden.

Köra direkt: fliken **Actions** → **Uppdatera kalendern** → **Run workflow**.
