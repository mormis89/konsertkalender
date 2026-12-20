"""Offline: nyupptäckta länkar får företräde utan att äldre kö svälter."""
import io
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "verktyg"))
import nortic

ROBOTS = b"User-agent: *\nDisallow: /api\n"
URL = nortic.VARD + "/ticket/event/{}"


def sitemap(ids):
    return ("<urlset>" + "".join(f"<url><loc>{URL.format(i)}</loc></url>" for i in ids)
            + "</urlset>").encode()


def event():
    data = {"@type": "MusicEvent", "name": "Band", "startDate": "2099-01-01",
            "location": {"name": "Arena", "address": {"addressLocality": "Stockholm",
                                                         "addressCountry": "SE"}}}
    return ('<script type="application/ld+json">' + json.dumps(data) + '</script>').encode()


def run(cache, ids, details, limit):
    with patch("urllib.request.build_opener") as opener, patch("time.sleep"):
        opener.return_value.open.side_effect = [io.BytesIO(ROBOTS), io.BytesIO(sitemap(ids))] + [
            io.BytesIO(e) if isinstance(e, bytes) else e for e in details]
        result = nortic.hamta(cache, max_detaljer=limit)
        calls = [r.args[0].full_url for r in opener.return_value.open.call_args_list]
    return result, calls


class TestFarskhet(unittest.TestCase):
    def test_baslinje_ny_lank_och_aldre_ko(self):
        (_, cache, _), _ = run({}, [1, 2, 3], [], 0)
        self.assertNotIn("nya_lankar", cache)
        (_, cache, _), calls = run(cache, [1, 2, 3, 4], [event(), event()], 2)
        self.assertEqual(calls[2:], [URL.format(4), URL.format(1)])
        self.assertNotIn("nya_lankar", cache)
        self.assertEqual(set(cache["poster"]), {URL.format(1), URL.format(4)})

    def test_nya_sparas_tills_hamtning_och_vid_sitemapfel(self):
        (_, cache, _), _ = run({}, [1, 2], [], 0)
        (_, cache, _), _ = run(cache, [1, 2, 3], [], 0)
        self.assertEqual(cache["nya_lankar"], [URL.format(3)])
        with patch("urllib.request.build_opener") as opener, patch("time.sleep"):
            opener.return_value.open.side_effect = [io.BytesIO(ROBOTS), OSError("fel")]
            _, cache, warnings = nortic.hamta(cache)
        self.assertTrue(warnings)
        self.assertEqual(cache["nya_lankar"], [URL.format(3)])
        (_, cache, _), calls = run(cache, [1, 2, 3], [event()], 1)
        self.assertEqual(calls[2], URL.format(3))
        self.assertNotIn("nya_lankar", cache)

    def test_misslyckad_detalj_finns_kvar_i_ko(self):
        (_, cache, _), _ = run({}, [1], [], 0)
        (_, cache, warnings), _ = run(cache, [1, 2], [OSError("fel")], 1)
        self.assertTrue(warnings)
        self.assertEqual(cache["nya_lankar"], [URL.format(2)])
        (_, cache, _), calls = run(cache, [1, 2], [event()], 1)
        self.assertEqual(calls[2], URL.format(2))


if __name__ == "__main__":
    unittest.main()
