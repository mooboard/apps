"""Rocket Launches 1.1 (0.4.7): the app once named Rocket Launch Pad. An unknown mission gives its line to the launch
site, the United States choice knows every US site, and the final 15 minutes hold the screen. The store's rules and
the LED icon need nothing but Pillow, and the app runs in the board's own Lua host (the dev kit's native runtime) +
set DEVKIT and STORE_APPS_HOST or those tests skip, as test_v044_apps.py does."""
import datetime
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

BASE = 1795100000
EAST = -5 * 3600
need = unittest.skipUnless(HAVE, "needs the dev kit's native runtime")
BLACK = (0, 0, 0)
RED = (255, 59, 48)
# the board's pop-ups, faked
POPUP = ('popup = {live = function(at, sec) state.ask = at state.sec = sec state.asks = (state.asks or 0) + 1 end, '
         'clear = function() state.ask = nil state.sec = nil state.clears = (state.clears or 0) + 1 end, '
         'done = function() state.done = (state.done or 0) + 1 end, at = function() end}\n')
OLD = 'popup = {at = function() state.old = true end, clear = function() end, done = function() end}\n'


def folder():
    """the app keeps its id through the rename"""
    for path in sorted((ROOT / "Lifestyle").glob("*/mooboard.json")):
        if json.loads(path.read_text(encoding="utf-8")).get("id") == "rocket-launch-pad":
            return path.parent
    raise AssertionError("no app with the id rocket-launch-pad")


def manifest():
    return json.loads((folder() / "mooboard.json").read_text(encoding="utf-8"))


def utc(t):
    return datetime.datetime.fromtimestamp(t, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def launch(name, net, status="Go", where="Cape Canaveral SFS, FL, USA", precision="MIN", mission=None, pad=None,
           orbit=None):
    return {"id": name, "name": name, "status": {"abbrev": status}, "net": utc(net),
            "net_precision": {"abbrev": precision}, "location": where, "pad": pad, "orbit": orbit,
            "mission": name.partition(" | ")[2] if mission is None else mission}


def launches(*rows):
    return {"launches": {"status": "ok", "value": {"count": len(rows), "results": list(rows)}}}


def start(data=None, settings=None, shim=POPUP):
    values = {s["key"]: s["default"] for s in manifest()["settings"]}
    values.update(settings or {})
    a = host.App.__new__(host.App)
    a.rt = host.Runtime(shim.encode() + (folder() / "app.lua").read_bytes(), values, None)
    if data is not None:
        a.data(data)
    return a


def frame(a, sec=0, ms=None, raised=False):
    """a frame `sec` after BASE, raised as a pop-up or not"""
    at = BASE + sec
    loc = datetime.datetime.fromtimestamp(at + EAST, datetime.timezone.utc)
    c = host.ctx(ms=0, epoch=at, hour=loc.hour, minute=loc.minute, second=loc.second, year=loc.year, month=loc.month,
                 day=loc.day)
    c["monoMs"] = c["elapsedMs"] = sec * 1000 if ms is None else ms
    if raised:
        c["popup"] = True
    return a.rt.frame(c)


def shown(mission, where="Cape Canaveral SFS, FL, USA", pad=None, orbit=None, name="Long March 2D"):
    a = start(launches(launch(name, BASE + 5 * 3600, where=where, mission=mission, pad=pad, orbit=orbit)))
    return frame(a)


def blue_line(rgb):
    """the lit dots of the line under the countdown"""
    return [(x, y) for y in range(24, 32) for x in range(36, 128) if host.at(rgb, x, y) != BLACK]


XICHANG = "Xichang Satellite Launch Center, People's Republic of China"
JIUQUAN = "Jiuquan Satellite Launch Center, People's Republic of China"
MAHIA = "Rocket Lab Launch Complex 1, Mahia Peninsula, New Zealand"
GUIANA = "Guiana Space Centre, French Guiana"
US_SITES = ("Cape Canaveral SFS, FL, USA", "Kennedy Space Center, FL, USA", "Vandenberg SFB, CA, USA",
            "Wallops Flight Facility, Virginia, USA", "SpaceX Starbase, TX, USA",
            "Pacific Spaceport Complex, Alaska, USA",
            "Ronald Reagan Ballistic Missile Defense Test Site, Kwajalein Atoll, Marshall Islands",
            "Spaceport America, NM, USA", "Corn Ranch, Van Horn, TX, USA",
            "Pacific Missile Range Facility, Barking Sands, HI, USA", "White Sands Missile Range",
            "Edwards Air Force Base")
ELSEWHERE = (XICHANG, JIUQUAN, MAHIA, GUIANA, "Baikonur Cosmodrome, Republic of Kazakhstan", "Sea Launch",
             "Haiyang Oriental Spaceport", "Andoya Spaceport", "Satish Dhawan Space Centre, India",
             "Tanegashima Space Center, Japan", "Musa Bay, Iran")


@need
class UnknownMission(unittest.TestCase):
    """the blue line under the countdown"""

    def test_an_unknown_payload_shows_the_launch_site(self):
        self.assertEqual(shown("Unknown Payload", XICHANG), shown("Xichang, China", XICHANG))
        self.assertEqual(shown("Unknown Payload", JIUQUAN), shown("Jiuquan, China", JIUQUAN))

    def test_every_placeholder_counts_as_unknown(self):
        want = shown("Xichang, China", XICHANG)
        for words in ("", "Unknown", "unknown payload", "UNKNOWN", "TBD", "tbd", "TBA", "TBC", "N/A", "None", "?",
                      " Unknown Payload "):
            self.assertEqual(shown(words, XICHANG), want, repr(words))

    def test_the_names_mission_half_can_be_unknown_too(self):
        a = start(launches(launch("Long March 2D | Unknown Payload", BASE + 5 * 3600, where=XICHANG, mission="")))
        b = start(launches(launch("Long March 2D | Xichang, China", BASE + 5 * 3600, where=XICHANG, mission="")))
        self.assertEqual([host.at(frame(a), x, y) for y in range(23, 32) for x in range(128)],
                         [host.at(frame(b), x, y) for y in range(23, 32) for x in range(128)])

    def test_a_known_mission_keeps_its_line(self):
        self.assertNotEqual(shown("Shenzhou 24", XICHANG), shown("Xichang, China", XICHANG))
        self.assertNotEqual(shown("SatNet LEO Group TBD?", XICHANG), shown("Xichang, China", XICHANG))

    def test_a_long_site_is_cut_to_its_name(self):
        self.assertEqual(shown("Unknown Payload", MAHIA), shown("Rocket Lab", MAHIA))
        self.assertEqual(shown("Unknown Payload", "Cape Canaveral SFS, FL, USA"), shown("Canaveral"))
        self.assertEqual(shown("Unknown Payload", "Pacific Spaceport Complex, Alaska, USA"), shown("Kodiak, USA"))
        self.assertEqual(shown("Unknown Payload", US_SITES[6]), shown("Kwajalein"))
        self.assertEqual(shown("Unknown Payload", "Vandenberg SFB, CA, USA"), shown("Vandenberg"))
        self.assertEqual(shown("Unknown Payload", "SpaceX Starbase, TX, USA"), shown("Starbase, USA"))
        self.assertEqual(shown("Unknown Payload", "Sea Launch"), shown("Sea Launch"))
        for where in US_SITES + ELSEWHERE:
            line = blue_line(shown("Unknown Payload", where))
            self.assertTrue(line, where)
            self.assertLessEqual(max(x for x, _ in line), 125, where)
            self.assertGreaterEqual(min(x for x, _ in line), 39, where)

    def test_no_site_shows_the_pad(self):
        self.assertEqual(shown("Unknown Payload", "", pad="Launch Area 95A"), shown("Launch Area 95A", ""))
        self.assertEqual(shown("Unknown Payload", None, pad="Launch Area 95A"), shown("Launch Area 95A", ""))

    def test_no_site_and_no_pad_shows_the_orbit(self):
        self.assertEqual(shown("Unknown Payload", "", pad="Unknown Pad", orbit="LEO"), shown("LEO", ""))
        self.assertEqual(shown("Unknown Payload", "", orbit={"abbrev": "SSO", "name": "Sun-Synchronous Orbit"}),
                         shown("SSO", ""))
        self.assertEqual(shown("Unknown Payload", "Unknown", orbit="GTO"), shown("GTO", ""))

    def test_nothing_known_shows_nothing(self):
        self.assertEqual(blue_line(shown("Unknown Payload", "", pad="Unknown Pad", orbit="Unknown")), [])
        self.assertEqual(blue_line(shown("Unknown Payload", None)), [])
        self.assertTrue(blue_line(shown("Shenzhou 24", "")))


@need
class UnitedStates(unittest.TestCase):
    def pick(self, where):
        a = start(launches(launch("Long March 2D | Unknown Payload", BASE + 3600, where=XICHANG),
                           launch("Falcon 9 | Starlink", BASE + 7200, where=where)), {"where": "United States"})
        frame(a)
        return a.state()["next"]

    def test_every_us_site_counts(self):
        for where in US_SITES:
            self.assertEqual(self.pick(where), "Falcon 9 in 2h 0m", where)

    def test_no_other_site_counts(self):
        for where in ELSEWHERE + ("", "Australia", "USA Today Pad, Not America"):
            self.assertEqual(self.pick(where), "No launches", where)

    def test_a_missing_site_is_not_the_us(self):
        row = launch("Falcon 9 | Starlink", BASE + 7200)
        del row["location"]
        a = start(launches(row), {"where": "United States"})
        frame(a)
        self.assertEqual(a.state()["next"], "No launches")

    def test_the_feed_asks_for_enough_launches_to_reach_a_us_one(self):
        url = manifest()["sources"][0]["url"]
        self.assertIn("limit=10&", url)
        self.assertIn("mode=list", url)


@need
class FilterAtOnce(unittest.TestCase):
    def test_a_changed_choice_shows_on_the_next_frame(self):
        feed = launches(launch("Long March 2D | Unknown Payload", BASE + 3600, where=XICHANG),
                        launch("Falcon 9 | Starlink", BASE + 7200))
        a = start(feed)
        frame(a)
        self.assertEqual(a.state()["next"], "Long March 2D in 1h 0m")
        a.settings({"where": "United States", "final": True})
        frame(a)
        self.assertEqual(a.state()["next"], "Falcon 9 in 2h 0m")
        a.settings({"where": "Anywhere", "final": True})
        frame(a)
        self.assertEqual(a.state()["next"], "Long March 2D in 1h 0m")

    def test_the_choice_moves_the_hold_at_once(self):
        feed = launches(launch("Long March 2D | Unknown Payload", BASE + 3600, where=XICHANG),
                        launch("Falcon 9 | Starlink", BASE + 7200))
        a = start(feed)
        frame(a)
        self.assertEqual(a.state()["ask"], BASE + 3600 - 900)
        a.settings({"where": "United States", "final": True})
        frame(a)
        self.assertEqual(a.state()["ask"], BASE + 7200 - 900)


T0 = 3600   # liftoff, seconds after BASE


def one(net=T0, status="Go", precision="MIN", where="Cape Canaveral SFS, FL, USA"):
    return launches(launch("Falcon 9 | Starlink", BASE + net, status, where, precision))


@need
class FinalFifteen(unittest.TestCase):
    """the hold over the final 15 minutes"""

    def test_it_asks_for_fifteen_minutes_before_the_launch(self):
        a = start(one())
        frame(a)
        s = a.state()
        self.assertEqual((s["ask"], s["sec"], s["asks"]), (BASE + T0 - 900, 960, 1))

    def test_it_asks_once_not_every_frame(self):
        a = start(one())
        for sec in range(0, 30):
            frame(a, sec)
        self.assertEqual(a.state()["asks"], 1)
        self.assertIsNone(a.state().get("clears"))

    def test_the_ask_follows_the_filter(self):
        a = start(launches(launch("Long March 2D | Unknown Payload", BASE + 1800, where=XICHANG),
                           launch("Falcon 9 | Starlink", BASE + T0)), {"where": "United States"})
        frame(a)
        self.assertEqual(a.state()["ask"], BASE + T0 - 900)

    def test_a_time_change_moves_the_ask(self):
        a = start(one())
        frame(a)
        a.data(one(net=T0 + 1200))
        frame(a, 1)
        s = a.state()
        self.assertEqual((s["ask"], s["asks"]), (BASE + T0 + 1200 - 900, 2))

    def test_a_scrub_clears_the_ask(self):
        for gone in (launches(), one(status="Hold"), one(precision="DAY"), one(status="TBD")):
            a = start(one())
            frame(a)
            a.data(gone)
            frame(a, 1)
            s = a.state()
            self.assertIsNone(s.get("ask"), gone)
            self.assertEqual(s["clears"], 1, gone)
            frame(a, 2)
            self.assertEqual(a.state()["clears"], 1, gone)

    def test_a_launch_back_on_asks_again(self):
        a = start(one())
        frame(a)
        a.data(one(status="Hold"))
        frame(a, 1)
        a.data(one())
        frame(a, 2)
        self.assertEqual(a.state()["ask"], BASE + T0 - 900)

    def test_a_date_only_launch_is_never_asked_for(self):
        a = start(one(precision="DAY"))
        frame(a)
        self.assertIsNone(a.state().get("ask"))
        self.assertIsNone(a.state().get("asks"))

    def test_a_lost_feed_keeps_the_ask(self):
        a = start(one())
        frame(a)
        a.data({"launches": {"status": "error"}})
        frame(a, 1)
        s = a.state()
        self.assertEqual((s["ask"], s.get("clears")), (BASE + T0 - 900, None))

    def test_a_start_with_no_feed_leaves_an_old_ask_alone(self):
        a = start()
        frame(a)
        self.assertIsNone(a.state().get("clears"))
        self.assertIsNone(a.state().get("asks"))

    def test_a_start_with_nothing_to_hold_clears_an_old_ask(self):
        a = start(launches())
        frame(a)
        self.assertEqual(a.state()["clears"], 1)

    def test_the_switch_off_clears_it_and_on_asks_again(self):
        a = start(one())
        frame(a)
        a.settings({"where": "Anywhere", "final": False})
        frame(a, 1)
        self.assertIsNone(a.state().get("ask"))
        a.settings({"where": "Anywhere", "final": True})
        frame(a, 2)
        self.assertEqual(a.state()["ask"], BASE + T0 - 900)
        b = start(one(), {"final": False})
        frame(b)
        self.assertIsNone(b.state().get("asks"))

    def test_the_switch_is_on_until_turned_off(self):
        row = [s for s in manifest()["settings"] if s["key"] == "final"][0]
        self.assertEqual((row["type"], row["label"], row["default"]), ("toggle", "Show final 15 minutes", True))

    def test_raised_it_counts_down_then_lifts_off_then_hands_back(self):
        a = start(one())
        frame(a)
        for sec in range(T0 - 900, T0, 60):
            frame(a, sec, raised=True)
            self.assertIsNone(a.state().get("done"), sec)
        self.assertEqual(a.state()["next"], "Falcon 9 in 1 min")
        for sec in range(T0, T0 + 8):
            frame(a, sec, raised=True)
            self.assertEqual(a.state()["next"], "Falcon 9 liftoff")
            self.assertIsNone(a.state().get("done"), sec)
        frame(a, T0 + 8, raised=True)
        self.assertEqual(a.state()["done"], 1)

    def test_after_liftoff_it_does_not_ask_for_that_launch_again(self):
        a = start(one())
        frame(a)
        frame(a, T0 + 8, raised=True)
        for sec in range(T0 + 9, T0 + 40):
            frame(a, sec)
        self.assertEqual(a.state()["asks"], 1)

    def test_raised_after_a_scrub_it_hands_back_at_once(self):
        for gone in (launches(), one(status="Hold"), one(net=T0 + 7200)):
            a = start(one())
            frame(a)
            a.data(gone)
            frame(a, T0 - 600, raised=True)
            self.assertEqual(a.state()["done"], 1, gone)

    def test_raised_with_the_switch_off_it_hands_back_at_once(self):
        a = start(one(), {"final": False})
        frame(a, T0 - 600, raised=True)
        self.assertEqual(a.state()["done"], 1)

    def test_raised_with_no_feed_it_waits_a_little_then_hands_back(self):
        a = start()
        frame(a, 0, raised=True)
        frame(a, 19, raised=True)
        self.assertIsNone(a.state().get("done"))
        frame(a, 21, raised=True)
        frame(a, 22, raised=True)
        self.assertEqual(a.state()["done"], 1)

    def test_on_its_own_turn_it_never_hands_back(self):
        a = start(one())
        for sec in range(T0 - 60, T0 + 60, 5):
            frame(a, sec)
        self.assertIsNone(a.state().get("done"))

    def test_boards_without_the_hold_act_as_before(self):
        for shim in ("popup = nil\n", OLD):
            a = start(one(), shim=shim)
            frame(a)
            frame(a, T0 - 600)
            self.assertEqual(a.state()["next"], "Falcon 9 in 10 min", shim)
            frame(a, T0 + 2)
            self.assertEqual(a.state()["next"], "Falcon 9 liftoff", shim)
            self.assertIsNone(a.state().get("old"), shim)


class Renamed(unittest.TestCase):
    def test_it_is_rocket_launches_under_its_old_id(self):
        man = manifest()
        self.assertEqual((man["name"], man["id"], folder().name), ("Rocket Launches", "rocket-launch-pad",
                                                                   "Rocket Launches"))
        self.assertFalse((ROOT / "Lifestyle/Rocket Launch Pad").exists())

    def test_it_is_one_point_one_and_older_boards_keep_it(self):
        man = manifest()
        self.assertEqual((man["version"], man["minFirmware"]), ("1.1.0", "0.4.4"))

    def test_history_is_one_point_one_then_one_point_oh(self):
        rows = json.loads((folder() / "listing/history.json").read_text(encoding="utf-8"))
        self.assertEqual([r["version"] for r in rows], ["1.1", "1.0"])
        self.assertIn("final 15 minutes", rows[0]["notes"])

    def test_no_page_keeps_the_old_name(self):
        for name in ("README.md", "mooboard.json", "listing/history.json", "app.lua"):
            self.assertNotIn("launch pad", (folder() / name).read_text(encoding="utf-8").lower(), name)
        self.assertTrue((folder() / "README.md").read_text(encoding="utf-8").startswith("# Rocket Launches\n"))

    def test_the_listing_row_follows_the_folder(self):
        row = json.loads((ROOT / "listings.json").read_text(encoding="utf-8"))["apps"]["rocket-launch-pad"]
        self.assertEqual(row["path"], "Lifestyle/Rocket Launches/listing/")
        self.assertEqual(row["history"][0]["version"], "1.1")


class RedNoseCone(unittest.TestCase):
    """Home's icon: a white rocket with a red nose cone beside its tower"""
    WHITE, TOWER, FIRE = (216, 222, 230), (90, 106, 116), {(255, 242, 168), (255, 184, 28), (255, 90, 31)}

    def setUp(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("needs Pillow")
        img = Image.open(folder() / "listing/icon-led.png").convert("RGB")
        self.frames = [[[img.getpixel((x, f * 12 + y)) for x in range(12)] for y in range(12)]
                       for f in range(img.height // 12)]
        self.icon = Image.open(folder() / "icon.png").convert("RGB")

    def rocket(self, f):
        """the rocket's dots, with the tower's column and the pad's row left out"""
        return [[p if x >= 3 and y < 11 else BLACK for x, p in enumerate(row)] for y, row in enumerate(f)]

    def test_the_nose_cone_is_red_and_comes_to_a_point(self):
        r = self.rocket(self.frames[0])
        top = min(y for y in range(12) if any(p != BLACK for p in r[y]))
        tip = [x for x in range(12) if r[top][x] != BLACK]
        base = [x for x in range(12) if r[top + 1][x] != BLACK]
        self.assertEqual({r[top][x] for x in tip} | {r[top + 1][x] for x in base}, {RED})
        self.assertEqual((tip, base), ([5, 6], [4, 5, 6, 7]))
        self.assertEqual({r[top + 2][x] for x in base}, {self.WHITE})

    def test_the_rocket_is_the_same_on_both_sides_of_the_middle(self):
        for n, f in enumerate(self.frames):
            if n >= 6:
                continue   # the smoke rolls
            for row in self.rocket(f):
                self.assertEqual(row[3:9], row[3:9][::-1], n)
                self.assertEqual(row[9:], [BLACK] * 3, n)

    def test_the_tower_its_light_and_the_flames_stay(self):
        first = self.frames[0]
        self.assertEqual([first[y][1] for y in range(3, 11)], [self.TOWER] * 8)
        self.assertEqual(first[2][1], RED)
        self.assertNotEqual(self.frames[1][2][1], RED)
        self.assertTrue(any(p in self.FIRE for f in self.frames[7:] for row in f for p in row))

    def test_it_still_lifts_off(self):
        top = [min((y for y in range(12) for x in range(3, 12) if f[y][x] == RED), default=12) for f in self.frames]
        self.assertLess(min(top[8:]), top[0])
        self.assertEqual(len(self.frames), 16)

    def test_the_still_is_the_first_frame(self):
        self.assertEqual(self.icon.size, (32, 32))
        self.assertEqual([[self.icon.getpixel((4 + x * 2, 4 + y * 2)) for x in range(12)] for y in range(12)],
                         self.frames[0])


if __name__ == "__main__":
    unittest.main()
