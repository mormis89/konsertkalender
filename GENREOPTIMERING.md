# Genre och källhälsa – 19 december 2026

Utgångspunkt: Actions-körning 50496564559, 222 s genreberikning för 25
artistgrupper, 36 MusicBrainz-, 2 Wikidata- och 14 Metal Archives-anrop.
8 rättade genrer, 0 nya. Tiderna är väggtid och innefattar nätverksväntan.

- Nya/saknade genrer prioriteras, totalt högst 60 grupper per körning.
  Dagar då saknade genrer behöver uppslag skjuts befintliga genrers
  omprövning upp; på lugna dagar görs högst fem äldre grupper.
  Detta är begränsat underhåll i befintlig körning, inte ett nytt schema.
- Cache 180 dagar för verifierade genrer, 60 för osäkra, 30 för okända.
  Negativa resultat och nätfel har beständig cache (1, 2, 4, 8, 14 dagar).
  Tidigare genre behålls vid misslyckad omprövning; inga nya urvalsregler.
- MusicBrainz först, återanvänd gemensam artist-URL. Komplett, tillräckligt
  specifik och stark genre behöver inte fler källor. Vid motstridig
  befintlig genre eller otillräckligt stöd används reservkällor som tidigare.
  Wikidatas ID-, festival- och namnfrågor delar anropsbudget, timeout och
  felstopp. Metal Archives stannar vid nätfel. Deezer är sista reserv.
- En Nortic-kö inom den avsiktliga hämtbudgeten är information i loggen,
  inte ett källfel; riktiga detaljfel och nekad åtkomst larmas fortfarande.
- Summer Breeze ändrade h3 till span med samma klass teaser__title.
  Publikt HTTP-test med båda selektorerna gav 90 unika namn på 4,4 s.
  Befintlig minimi- och överlappskontroll skyddar kalendern.

Ingen ändring av schema, taxonomi, Spotify-matris, sidas genererade data
eller beroenden. Ingen full dagskörning från utvecklingsmiljön.
Mät faktisk körtid vid kommande ordinarie körning. Vid behov kan separat
underhållsworkflow utvärderas senare; detta PR inför inget ytterligare
GitHub-schema.
