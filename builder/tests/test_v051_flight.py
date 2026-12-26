"""Flight Glance 2.0: what it draws from the server's planes, in the board's own Lua host + set DEVKIT and STORE_APPS_HOST
or these skip, as test_v047_nudges.py does."""
import json
import os
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
DEVKIT = os.environ.get("DEVKIT") or str(Path.home() / "mooboard/tmp-store-apps/devkit")
HOST = os.environ.get("STORE_APPS_HOST") or str(Path.home() / "mooboard/tmp-store-apps/tools")
HAVE = os.path.isdir(os.path.join(DEVKIT, "mooboard", "native")) and os.path.isfile(os.path.join(HOST, "host.py"))
if HAVE:
    sys.path.insert(0, HOST)
    import host

FLIGHT = ROOT / "Tools/Flight Glance"
MARK = {"p": ["#ff0000", "#0000ff"], "r": ["0" * 14 + "1" * 14] * 28}
need = unittest.skipUnless(HAVE, "needs the dev kit's native runtime")


def plane(id="a", **more):
    p = {"id": id, "kind": "airliner", "call": "DAL142", "airline": "DELTA", "number": "142", "color": "#ee4157",
         "mark": MARK, "type": "AIRBUS A330", "feet": 34000, "mph": 540, "from": "JFK", "to": "LHR", "city": "London"}
    p.update(more)
    return {k: v for k, v in p.items() if v is not None}


class Board:
    def __init__(self, detail=False):
        self.rt = host.Runtime((FLIGHT / "app.lua").read_bytes(), {"miles": "15", "detail": detail}, None)

    def news(self, planes, status="ok"):
        self.rt.json("data", {"near": {"status": status, "value": None if planes is None else {"planes": planes}}})

    def at(self, ms, **more):
        ctx = dict(host.ctx(ms=ms, epoch=1798300000 + ms // 1000, hour=10), lat=41.98, lon=-87.9, online=True, red=False)
        ctx.update(more)
        return self.rt.frame(ctx)

    def now(self):
        return self.rt.state().get("now")


def lit(rgb, x0=0, x1=128, y0=0, y1=32):
    return {(x, y) for y in range(y0, y1) for x in range(x0, x1) if host.at(rgb, x, y) != (0, 0, 0)}


@need
class FlightGlance(unittest.TestCase):
    def test_a_plane_shows_its_mark_and_route_with_nothing_cut(self):
        for kind in ("AIRBUS A330", "BOEING 787 DREAMLINER", "AN AIRCRAFT WITH A VERY LONG NAME"):
            b = Board()
            b.news([plane(type=kind)])
            b.at(1000)
            rgb = b.at(3500)
            self.assertEqual(b.now(), "DELTA 142, JFK to LHR")
            self.assertTrue(lit(rgb, 0, 28))
            words = [x for x, _ in lit(rgb, 32, 128, 25)]
            self.assertEqual(len(lit(rgb, 28, 32)), 0)   # clear of the mark
            self.assertLessEqual(abs(min(words) + max(words) - 159), 2, kind)   # centered in its side

    def test_the_line_is_the_kind_of_plane_and_altitude_and_speed_are_a_choice(self):
        def lines(detail, **more):
            b = Board(detail)
            b.news([plane(**more)])
            b.at(1000)
            return {frozenset(lit(b.at(1000 + 2000 + i * 4000), 32, 128, 25)) for i in range(8)}
        self.assertEqual(len(lines(False)), 1)
        self.assertEqual(lines(False), lines(False, city="Chicago"))   # the code says where
        self.assertNotEqual(lines(False), lines(False, type="BOEING 737"))
        self.assertEqual(len(lines(True)), 3)

    def test_three_take_turns_and_the_board_never_goes_black(self):
        b, seen = Board(), []
        b.news([plane("a"), plane("b", number="1"), plane("c", number="2")])
        b.at(1000)
        for ms in range(1500, 26000, 50):
            self.assertGreater(len(lit(b.at(ms), 32, 128, 0, 23)), 60, ms)
            if not seen or seen[-1] != b.now():
                seen.append(b.now())
        self.assertEqual([s.split(",")[0] for s in seen], ["DELTA 142", "DELTA 1", "DELTA 2", "DELTA 142"])

    def test_a_plane_that_left_finishes_its_round_then_goes(self):
        b = Board()
        b.news([plane()])
        b.at(1000)
        b.news([])
        b.at(5000)
        self.assertEqual(b.now(), "DELTA 142, JFK to LHR")
        b.at(9100)
        b.at(10000)
        self.assertEqual(b.now(), "Quiet sky")

    def test_no_route_shows_the_call_sign(self):
        b = Board()
        b.news([plane(**{"from": None, "to": None, "city": None})])
        b.at(1000)
        self.assertEqual(b.now(), "DELTA DAL142")

    def test_a_rare_plane_says_hello_by_day_only(self):
        rare = plane(type="AIRBUS A380", rare=True)
        day, night = Board(), Board()
        for b, dark in ((day, False), (night, True)):
            b.news([rare])
            b.at(1000, night=dark)
        self.assertNotEqual(lit(day.at(2500)), lit(night.at(2500, night=True)))
        self.assertEqual(lit(day.at(3600 + 2000), 32, 128, 0, 24), lit(night.at(1000 + 2000, night=True), 32, 128, 0, 24))

    def test_no_news_and_no_place(self):
        b = Board()
        b.news(None, "loading")
        b.at(1000)
        self.assertEqual(b.now(), "Looking up")
        b.news([])
        b.at(2000)
        self.assertEqual(b.now(), "Quiet sky")
        b.at(3000, lat=None, lon=None)
        self.assertEqual(b.now(), "Set your board's place")
        # old planes go a minute after the last news
        b.news([plane()])
        b.at(4000)
        b.news([plane()], "error")
        b.at(50000)
        self.assertEqual(b.now(), "DELTA 142, JFK to LHR")
        b.at(70000)
        b.at(71000)
        self.assertEqual(b.now(), "No plane news right now")

    def test_a_red_clock_makes_everything_red(self):
        b = Board()
        b.news([plane()])
        b.at(1000, red=True)
        rgb = b.at(3500, red=True)
        self.assertTrue(lit(rgb))
        self.assertEqual({c[1:] for c in (host.at(rgb, x, y) for x, y in lit(rgb))}, {(0, 0)})

    def test_broken_news_never_stops_it(self):
        for planes in ([{}], ["x", 5], [plane(mark={"p": [], "r": []}, type=None, airline="", feet=None)],
                       [plane(airline="SUPERCALIFRAGILISTIC", number="123456", type="X" * 60, **{"from": "KSFOX"})]):
            b = Board(True)
            b.news(planes)
            for ms in range(1000, 22000, 500):
                b.at(ms)


class Manifest(unittest.TestCase):
    def test_it_asks_mooboard_and_nobody_else(self):
        man = json.loads((FLIGHT / "mooboard.json").read_text(encoding="utf-8"))
        self.assertEqual([s["url"].split("?")[0] for s in man["sources"]], ["https://api.mooboard.co/flights/near"])
        self.assertIn("ODbL", man["description"])


if __name__ == "__main__":
    unittest.main()
