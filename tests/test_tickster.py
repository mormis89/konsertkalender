"""Offline-test av Ticksters listor, detaljer och beständiga kö."""

import io
import sys
import unittest
from datetime import timedelta
from email.message import Message
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "verktyg"))
import kallor
import tickster

DAY = (tickster.IDAG + timedelta(days=10)).isoformat()
CODE = "abc123def456ghi"
CODE2 = "bcd234efg567hij"
URL = f"{tickster.HOST}/se/sv/events/{CODE}/{DAY}/band"
ROBOTS = "User-agent: *\nCrawl-delay: 2\nDisallow: /search\n"


def tile(kod=CODE):
    return f'''
<div class="c-tile" data-requestcode="{kod.upper()}">
<a href="/se/sv/events/{kod}/{DAY}/band"><h2 class="c-tile__title">Band &amp; gäster</h2></a>
<span class="c-tile__label">1 jan, Arena utan ort</span>
<a href="https://secure.tickster.com/sv/{kod}" data-eventrequestcode="{kod.upper()}">Köp</a>
</div>'''


def detail(kod=CODE):
    return f'''
<h1 itemprop="name">Band &amp; gäster</h1>
<meta itemprop="url" content="{tickster.HOST}/se/sv/events/{kod}/{DAY}/band">
<span itemprop="startDate" content="{DAY}T19:00:00"></span>
<span itemprop="location"><a href="/se/sv/events/at/test/arena"><span itemprop="name">Arena</span></a>
<a href="/se/sv/events/in/malmo"><span itemprop="addressLocality">Malmö</span></a></span>
<a class="performer" href="/se/sv/events/with/band?string=band">Band</a>
<a class="performer" href="/se/sv/events/with/support">Support</a>
<a rel="tag" href="/se/sv/events/tagged/pop">pop</a>
<a rel="tag" href="/se/sv/events/tagged/huskvarna-folkets-park">Huskvarna Folkets Park</a>
<footer><span itemprop="addressLocality">Arvika</span></footer>'''


class Svar(io.BytesIO):
    status = 200

    def __init__(self, data, typ):
        super().__init__(data.encode())
        self.headers = Message()
        self.headers["Content-Type"] = typ


class TicksterTest(unittest.TestCase):
    def setUp(self):
        self.cache = {}
        self.regler = {
            "fran": DAY,
            "till": DAY,
            "lyssnare_min": 80000,
            "mjuka_genre_ord": ["folk", "pop"],
        }
        self.anrop = []

    def svar(self, req, **kwargs):
        u = urlsplit(req.full_url)
        self.anrop.append(req.full_url)
        if u.path == "/robots.txt":
            return Svar(ROBOTS, "text/plain")
        if "/tagged/" in u.path:
            if u.path.endswith("metal"):
                skip = int(parse_qs(u.query)["skip"][0])
                return Svar(
                    "Vi hittade <strong>2</strong>"
                    + tile(CODE if skip == 0 else CODE2),
                    "text/html",
                )
            return Svar("Vi hittade <strong>1</strong>" + tile(), "text/html")
        return Svar(detail(u.path.split("/")[4]), "text/html")

    def kor(self):
        with (
            patch.object(tickster, "TAGGAR", ("metal", "hårdrock")),
            patch.object(tickster, "hamta_url", side_effect=self.svar),
            patch.object(tickster.time, "sleep"),
        ):
            return tickster.hamta_tickster(
                self.regler, self.cache, {"C": [], "F": []}, {}
            )

    def test_paginering_cache_genrer_och_ort(self):
        r, antal, fel = self.kor()
        self.assertEqual((len(r), antal, fel), (2, 2, []))
        e = next(e for e in r if e["kalla_id"] == CODE)
        self.assertEqual(e["stad"], "Malmö")
        self.assertEqual(e["band"], ["Band", "Support"])
        self.assertEqual(e["genrer"], ["metal", "hard rock", "pop"])
        self.assertEqual(len(self.anrop), 6)
        self.anrop.clear()
        self.assertEqual(self.kor()[0], r)
        self.assertEqual(len(self.anrop), 4)

    def test_felaktig_detalj(self):
        _, p = tickster.listposter("Vi hittade <strong>1</strong>" + tile())
        with self.assertRaises(ValueError):
            tickster.eventpost(CODE, p[CODE], detail(CODE2))
        with self.assertRaises(ValueError):
            tickster.eventpost(
                CODE, p[CODE], detail().replace("/events/in/malmo", "/annat")
            )

    def test_robots_och_trafik(self):
        robot, forbud, paus = tickster.robots(ROBOTS.replace("2", "3.5"))
        self.assertEqual(paus, 3.5)
        self.assertFalse(robot.can_fetch(tickster.UA_BOT, tickster.HOST + "/search"))
        self.assertTrue(forbud[0].match("/search"))

    def test_listfel(self):
        with self.assertRaises(ValueError):
            tickster.listposter(tile())
        with self.assertRaises(ValueError):
            tickster.listposter("Vi hittade <strong>1</strong>" + tile() + tile())

    def test_kallista(self):
        self.assertIn(
            "Tickster SE",
            dict(kallor.kallor_att_hamta({"livenation": [], "lander": ["Sverige"]})),
        )
        self.assertNotIn(
            "Tickster SE",
            dict(kallor.kallor_att_hamta({"livenation": [], "tickster": False})),
        )


if __name__ == "__main__":
    unittest.main()
