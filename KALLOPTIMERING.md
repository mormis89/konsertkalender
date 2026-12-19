# Källoptimering 2026-12-19

## Resultat

- MetalGigs: den publika startsidan har en JSON-lista i Next.js siddata.
  76 av 76 befintliga giglänkar hade en motsvarande post; tre detaljprov
  matchade listans datum, artister, arena, pris och länk. Ingen ETag eller
  Last-Modified observerades på dessa sidor. Använd listpostens hash som
  ändringssignal och cacha det befintliga detaljparserns resultat. Ny/ändrad
  post läses direkt; oförändrad post läses om efter högst sju dagar.
  Vid schemaändring eller ofullständig lista används gamla detaljhämtningen.
  Vid källfel finns gammal cache kvar men felande detaljposter larmas.
  Första körningen läser alla detaljsidor. Vid 76 oförändrade färska poster
  blir det 1 i stället för 77 nätanrop (beräknat, ej mätt i GitHub).
  Cachefilen metalgigs_cache.json överförs genom båda artifact-stegen och
  sparas med övrig data i repot. kallor.json är ignorerad och är inte beständig.
- Tickster: en statuskontroll per unik länk; gemensam hostgräns för båda
  HTTP-anropen som krävs för en sessionscookie. Högst ett anropsstart/s,
  inte en sekund per tråd. spelning.se behåller 1,5 s; MetalGigs 0,5 s.
- Nät: gemensam processlokal takthållning, delad Retry-After (sekunder/datum),
  stoppa vid 403 eller upprepad 429. Vid för lång begärd paus avbryts källan.
  Starta inte om hela källan om dess egna HTTP-försök är uttömda.
  Redan startade anrop kan avslutas; köade får inte fortsätta vid stopp.
  Separata GitHub-jobb delar inte denna processlokala kvot.
- SpotAPI: samma kandidatberäkning en gång i stället för fyra; kontroll av
  versionsnummer, källdata, kalender, regler, banddata, datum och commit.
  Saknas rätt artefakt beräknar varje del som förut.
- Live Nation UK: filtrera bort icke-festivaler innan biljettfält beräknas;
  befintlig festivaldefinition och sidindelning oförändrade. Ett liveprov
  av rock-sidan gav 939 evenemang, 20 per sida, HTTP 200 på 5,91 s.
  ETag fungerade, HTTP 304 tog 5,74 s i uppföljningsprovet: sparar bytes
  men inte antal anrop och gav ingen tydlig tidsvinst. Inget dokumenterat
  serverfilter med bevarad festival-/genretäckning har verifierats.
- Anslutningspoolning införs inte nu: urllib stänger anslutningar och en
  ny transport måste testas med TLS, proxy, cookies, redirect och nycklar.
  Inga nya driftberoenden.

## Kontroll före merge

Ingen förändring av urval, schema eller slumpade starttider. Ingen livekörning
av hela insamlingen från utvecklingsmiljön. Verifiera första och efterföljande
GitHub-körning: antal cacheträffar, detaljposter, källfel och faktisk väggtid.
Verifiera att statusändringar syns och nya bokningar inte försvinner.
PR #187 (Nortic) överlappar kallor.py och testfiler; behåll avstängd och
anpassa dess cache till en separat beständig fil före aktivering.
