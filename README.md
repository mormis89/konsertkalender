# Konsertkalender

Metal- och rockkalender för festivaler och konserter i Sverige, Danmark, Norge, Finland och Tyskland 2027–2028 (festivaler i hela Europa).

Sajten uppdateras automatiskt måndag, onsdag och fredag morgon av GitHub Actions
(`.github/workflows/uppdatera.yml`). Skriptet `verktyg/konsert.py auto`:

1. hämtar konserter från Live Nation (SE, DK, NO, FI och DE), spelning.se, VEGA i Köpenhamn och Kafé de luxe (öppna flöden),
2. uppdaterar biljettstatus, pris och direktlänkar,
3. lägger in nya rock- och metalkonserter (populära band och gränsfall enligt Deezer),
4. uppdaterar line-up för svenska festivaler och lägger till nya rock- och metalfestivaler från spelning.se. Dessutom läses line-up direkt från 18 europeiska festivalers egna
   sajter (Hellfest, Graspop, Wacken, Copenhell, Rock am Ring, Brutal Assault m.fl., se `festivalsajter` i
   `verktyg/regler.json`). Bara band läggs till, aldrig tas några bort. En sajt som ändrats (för få namn eller en
   lista som inte liknar den vi har) hoppas över och ger ett larm,
5. hämtar topplåtar och bandbilder (Spotify och Deezer; MusicBrainz ser till att rätt band väljs när flera heter likadant),
   samt bandens ursprungsland (Wikidata via Spotify-ID, annars MusicBrainz) och månadslyssnare på Spotify
   (Music Metrics Vault, eller streamclout.io:s API om hemligheten `STREAMCLOUT_API_KEY` finns; gratisnyckel
   på streamclout.io/api). Lyssnarsiffror hämtas om var 30:e dag, högst 60 band per körning,
6. letar upp en färdig Spotify-spellista för varje festival (sökning på "Festival År"; festivalens eget konto
   först, sedan listor med hela festivalnamnet och rätt år, aktuella och med flest låtar). Den visas som knappen
   "Spellista". Saknas lista kan knappen "Skapa spellista" visas i stället (slås på med `skapa_spellista` i
   `verktyg/regler.json`; kräver att sajtens adress är Redirect URI i Spotify-appen),
7. tar bort konserter och festivaler som redan har varit (de sparas i `arkiv.json`),
8. bygger `data.js` och publicerar sajten.

Vad som lades till syns i `rapport.md`. Regler (länder, gränser, uteslutna band) finns i
`verktyg/regler.json`.

Spotify-nycklarna ligger som hemligheter i repots inställningar (Settings → Secrets and
variables → Actions: `SPOTIFY_CLIENT_ID` och `SPOTIFY_CLIENT_SECRET`), aldrig i koden.

Nyhetsbrevet skickas som HTML-mejl via Resend om hemligheterna `RESEND_API_KEY` och `MAIL_TILL`
finns. Annars skickas en enkel lista som GitHub-ärende (issue) som GitHub mejlar.

Köra direkt: fliken **Actions** → **Uppdatera kalendern** → **Run workflow**.
