"""Nätfria tester av gemensamma artistuppslag och cache."""
import os
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "verktyg"))
import artistmetadata as A
import bandinfo as B
import genre as G

SID = "a" * 22
MBID = "12345678-1234-1234-1234-123456789abc"


def rad(n, qid, f, v):
    return {"key": {"value": str(n)}, "item": {"value": "http://www.wikidata.org/entity/" + qid},
            "field": {"value": f}, "value": {"value": v}}


class TestArtistmetadata(unittest.TestCase):
    def setUp(self):
        A.WD_CACHE.clear()
        A.WD_ANROP[0] = 0
        A.WD_AV[0] = False
        B.MB_CACHE.clear()
        B.MB_STOPP_TILL[0] = 0

    def test_samma_svar_land_fakta_genre(self):
        nyck = [("Band", "P1902", SID), ("Alias", "P1902", SID)]
        rader = [rad(0, "Q123", "c495", "SE"), rad(0, "Q123", "gl", "metalcore"),
                 rad(0, "Q123", "P434", MBID), rad(0, "Q123", "dsv", "svenskt band")]
        with patch.object(A, "_sparql", return_value=rader) as anrop:
            self.assertEqual(A.wd_artister(nyck)["Band"]["land"], "Sverige")
            self.assertEqual(G.wd_band(nyck)["Alias"]["d"], "Svenskt band")
            self.assertEqual(G.wd_genrer([("Band", "qid", "Q123"), ("Band", "P434", MBID),
                                         ("Band", "P1902", SID)])["Band"], ["metalcore"])
            self.assertEqual(anrop.call_count, 1)
            q = anrop.call_args.args[0]
            self.assertIn("P495", q)
            self.assertIn("P136", q)
            self.assertIn("P434", q)

    def test_tvetydighet_och_flera_lander(self):
        ids = frozenset({("P1902", SID)})
        self.assertEqual(A._tolka([rad(0, "Q123", "c495", "SE"),
                                   rad(0, "Q999", "c495", "US")], [ids]), [{}])
        self.assertIsNone(A._tolka([rad(0, "Q123", "c495", "SE"),
                                   rad(0, "Q123", "c495", "NO"),
                                   rad(0, "Q123", "c740", "SE")], [ids])[0]["land"])

    def test_natfel_inte_negativ_cache(self):
        with patch.object(A, "_sparql", side_effect=TimeoutError) as anrop:
            for _ in range(2):
                with self.assertRaises((TimeoutError, RuntimeError)):
                    A.wd_artister([("Band", "P1902", SID)])
            self.assertEqual(anrop.call_count, 1)
            self.assertFalse(A.WD_CACHE)

    def test_anropsbudget(self):
        A.WD_ANROP[0] = A.WD_MAX_ANROP
        with patch.object(A, "_sparql") as anrop:
            with self.assertRaises(RuntimeError):
                A.wd_artister([("Band", "P1902", SID)])
            anrop.assert_not_called()

    def test_mb_artist_och_omrade_cache(self):
        a = {"country": "SE", "genres": [{"name": "metalcore"}], "relations": []}
        db = {"Band": {"mbid": MBID}}
        with patch.object(B, "_musicbrainz", return_value=a) as anrop:
            self.assertIsNone(B.deezer_via_musicbrainz(db, "Band", SID))
            self.assertEqual(B.band_land(db, "Band", SID), "Sverige")
            self.assertEqual(G.musicbrainz(B.mb_artist_url(MBID))["genres"], a["genres"])
            self.assertEqual(anrop.call_count, 1)
        with patch.object(B, "_musicbrainz", return_value={"iso-3166-1-codes": ["SE"]}) as anrop:
            for _ in range(3):
                self.assertEqual(B.mb_omrade_land({"id": "teststad"}), "SE")
            self.assertEqual(anrop.call_count, 1)

    def test_ingen_osaker_deezer_eller_fel_spotify(self):
        db = {"Band": {"mbid": MBID, "deezer_id": 123, "spotify_fel": SID}}
        self.assertEqual(A.artistnycklar({"SID": {"Band": SID}}, db, "Band"), [("Band", "P434", MBID)])


if __name__ == "__main__":
    unittest.main()
