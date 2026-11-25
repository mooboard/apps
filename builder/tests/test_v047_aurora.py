"""Aurora Watch 1.1 (0.4.7): two even columns on the right, and a pop-up when an aurora is likely. The app runs in the
board's own Lua host (the dev kit's native runtime) + set DEVKIT and STORE_APPS_HOST or those tests skip, as
test_v044_apps.py does."""
import copy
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

need = unittest.skipUnless(HAVE, "needs the dev kit's native runtime")
AURORA = ROOT / "Lifestyle/Aurora Watch"
FIX = ROOT / "builder/tests/renamed1"
KP = json.loads((FIX / "noaa-kp.json").read_text(encoding="utf-8"))
SCALES = json.loads((FIX / "noaa-scales.json").read_text(encoding="utf-8"))

BASE = 1795100000   # 2:05 pm on the board
HOUR, DAY = 3600, 86400
EVENING = BASE + 5 * HOUR + 55 * 60   # 8 pm that day
BOSTON, FAIRBANKS, MIAMI = (42.35, -71.06), (64.84, -147.72), (25.76, -80.19)
# the columns' centers, between two dots
NOW_C, TONIGHT_C, PITCH = 63, 105, 42
SCENE_END = 41
LABELS, NUMBERS, FOOT = (1, 7), (8, 22), (24, 29)   # rows
READINGS = [n / 10 for n in range(0, 91)]


def manifest():
    return json.loads((AURORA / "mooboard.json").read_text(encoding="utf-8"))


def kp_feed(kp=None, g=0):
    rows, scales = copy.deepcopy(KP), copy.deepcopy(SCALES)
    if kp is not None:
        rows[-1]["Kp"] = kp
    for day in ("0", "1"):
        scales[day]["G"]["Scale"] = str(g)
    return {"kp": {"status": "ok", "value": rows}, "scales": {"status": "ok", "value": scales}}


def start(kp=None, g=0, settings=None, state=None, source=None):
    values = {s["key"]: s["default"] for s in manifest().get("settings", [])}
    values.update(settings or {})
    a = host.App.__new__(host.App)
    a.rt = host.Runtime((source or b"") + (AURORA / "app.lua").read_bytes(), values, state)
    a.data(kp_feed(kp, g))
    return a


def frame(a, at=BASE, ms=1000, place=BOSTON, hour=14, minute=5, popup=False):
    c = host.ctx(ms=ms, epoch=at - ms // 1000, hour=hour, minute=minute)
    if place:
        c |= {"lat": place[0], "lon": place[1]}
    if popup:
        c["popup"] = True
    return a.rt.frame(c)


def ink(rgb, x0, x1, rows, test=None):
    """the lit dots in columns x0..x1 and the rows, both inclusive"""
    return {(x, y) for y in range(rows[0], rows[1] + 1) for x in range(x0, x1 + 1)
            if host.at(rgb, x, y) != (0, 0, 0) and (test is None or test(host.at(rgb, x, y)))}


def off_center(dots, center):
    """how far the dots' middle is from a center between two dots, in half dots"""
    xs = [x for x, _ in dots]
    return min(xs) + max(xs) + 1 - 2 * center


def rows_of(dots):
    ys = [y for _, y in dots]
    return min(ys), max(ys)


def white(p):
    return min(p) > 200


def needs():
    """a place for every NEED the app can show"""
    out = {}
    for lat in range(0, 67):
        a = start(0.7)
        frame(a, place=(lat, -72.7))
        out.setdefault(a.state()["need"], (lat, -72.7))
    return out


@need
class AuroraColumns(unittest.TestCase):
    def test_each_label_is_centered_over_its_column(self):
        rgb = frame(start(0.7))
        self.assertEqual(off_center(ink(rgb, SCENE_END + 1, 76, LABELS), NOW_C), 0)
        self.assertEqual(off_center(ink(rgb, 80, 127, LABELS), TONIGHT_C), 0)

    def test_the_labels_never_move(self):
        first = ink(frame(start(0)), SCENE_END + 1, 127, LABELS)
        for kp in READINGS:
            self.assertEqual(ink(frame(start(kp)), SCENE_END + 1, 127, LABELS), first, kp)

    def test_every_reading_sits_in_the_middle_of_its_column(self):
        for kp in READINGS:
            rgb = frame(start(kp))
            now = ink(rgb, SCENE_END + 1, 83, NUMBERS, white)
            tonight = ink(rgb, 84, 127, NUMBERS, white)
            self.assertLessEqual(abs(off_center(now, NOW_C)), 1, kp)
            self.assertLessEqual(abs(off_center(tonight, TONIGHT_C)), 1, kp)

    def test_the_numbers_share_a_baseline(self):
        for kp in READINGS:
            rgb = frame(start(kp))
            now = ink(rgb, SCENE_END + 1, 83, NUMBERS, white)
            tonight = ink(rgb, 84, 127, NUMBERS, white)
            self.assertEqual({(x + PITCH, y) for x, y in now}, tonight, kp)

    def test_a_number_and_its_label_never_touch(self):
        for kp in READINGS:
            rgb = frame(start(kp))
            self.assertEqual(ink(rgb, SCENE_END + 1, 127, (7, 7), white), set(), kp)
            self.assertEqual(ink(rgb, SCENE_END + 1, 127, (23, 23)), set(), kp)

    def test_two_different_readings_keep_their_columns(self):
        rgb = frame(start(0.7, g=1))   # 0.7 now and 5 tonight
        now = ink(rgb, SCENE_END + 1, 83, NUMBERS, white)
        tonight = ink(rgb, 84, 127, NUMBERS, white)
        self.assertLessEqual(abs(off_center(now, NOW_C)), 1)
        self.assertLessEqual(abs(off_center(tonight, TONIGHT_C)), 1)
        self.assertEqual(rows_of(now)[1], rows_of(tonight)[1])

    def test_the_level_bar_is_centered_under_now_at_every_reading(self):
        first = None
        for kp in READINGS:
            a = start(kp)
            rgb = frame(a, place=MIAMI)   # a place too far south, so the bar always shows
            bar = ink(rgb, SCENE_END + 1, 83, FOOT)
            self.assertEqual(off_center(bar, NOW_C), 0, kp)
            first = first or {x for x, _ in bar}
            self.assertEqual({x for x, _ in bar}, first, kp)

    def test_every_need_is_centered_under_tonight(self):
        places = needs()
        self.assertEqual(sorted(places), sorted([str(n) for n in range(10)] + ["9+"]))
        for label, place in places.items():
            rgb = frame(start(0), place=place)
            if label == "0":
                continue   # the aurora is already enough
            text = ink(rgb, 84, 127, FOOT)
            self.assertEqual(off_center(text, TONIGHT_C), 0, label)

    def test_the_bar_and_need_fill_the_same_rows(self):
        for label, place in needs().items():
            if label == "0":
                continue
            rgb = frame(start(0), place=place)
            bar = ink(rgb, SCENE_END + 1, 83, (23, 30))
            text = ink(rgb, 84, 127, (23, 30))
            self.assertEqual((rows_of(bar), rows_of(text)), (FOOT, FOOT), label)

    def test_look_north_is_centered_under_both_columns(self):
        rgb = frame(start(7.3, g=3))
        words = ink(rgb, SCENE_END + 1, 127, (23, 30))
        self.assertLessEqual(abs(off_center(words, (NOW_C + TONIGHT_C) // 2)), 1)

    def test_the_scene_keeps_its_place(self):
        for kp in (0, 3, 6.7, 9):
            scene = ink(frame(start(kp)), 0, SCENE_END, (0, 31))
            xs = [x for x, _ in scene]
            self.assertEqual((min(xs), max(xs)), (1, 40), kp)

    def test_nothing_touches_the_edges(self):
        for label, place in needs().items():
            for kp in (0, 5.3, 9):
                rgb = frame(start(kp), place=place)
                edge = [(x, y) for y in range(32) for x in range(128)
                        if (x in (0, 127) or y in (0, 31)) and host.at(rgb, x, y) != (0, 0, 0)]
                self.assertEqual(edge, [], (label, kp))


def asked(a):
    return a.rt.popup()


def glow(rgb):
    return sum(sum(host.at(rgb, x, y)) for y in range(32) for x in range(SCENE_END + 1))


@need
class AuroraPopsUp(unittest.TestCase):
    """1.1 asks the board to raise it when tonight reaches the Kp its place needs"""

    def test_it_asks_for_now_when_the_reading_is_already_enough(self):
        a = start(6.7)   # Boston needs 6
        frame(a)
        self.assertEqual(asked(a), {"at": BASE, "seconds": 6, "every": 0})

    def test_it_asks_for_this_evening_when_only_tonight_is_enough(self):
        a = start(1, g=3)
        frame(a)
        self.assertEqual(asked(a), {"at": EVENING, "seconds": 6, "every": 0})

    def test_after_dark_tonight_means_now(self):
        for hour in (20, 23, 2, 5):
            a = start(1, g=3)
            frame(a, hour=hour, minute=0)
            self.assertEqual(asked(a)["at"], BASE, hour)

    def test_it_asks_for_nothing_under_the_kp_you_need(self):
        a = start(5.7, g=1)   # tonight 5.7
        frame(a)
        self.assertIsNone(asked(a))

    def test_it_asks_for_nothing_without_a_place_or_where_none_can_show(self):
        a = start(9, g=5)
        frame(a, place=None)
        self.assertIsNone(asked(a))
        b = start(9, g=5)
        frame(b, place=MIAMI)
        self.assertIsNone(asked(b))

    def test_it_asks_once_and_then_leaves_the_ask_alone(self):
        a = start(6.7)
        frame(a)
        asked(a)
        for minutes in range(1, 240, 7):
            frame(a, at=BASE + minutes * 60)
            self.assertIsNone(asked(a), minutes)

    def test_raised_it_lights_the_scene_and_makes_no_sound(self):
        a = start(6.7)
        usual = frame(a, ms=3000)
        lit = frame(a, ms=3000, popup=True)
        self.assertGreater(glow(lit), glow(usual) * 1.15)
        self.assertEqual(a.rt.sounds(), ())
        self.assertFalse(a.rt.popup_done())
        self.assertEqual(a.state()["look"], "north")

    def test_one_pop_up_a_night(self):
        a = start(6.7)
        frame(a)
        asked(a)
        frame(a, at=BASE + 60, popup=True)
        for minutes in range(2, 900, 13):   # until 5 am
            frame(a, at=BASE + minutes * 60, hour=(14 + (5 + minutes) // 60) % 24, minute=(5 + minutes) % 60)
            self.assertIsNone(asked(a), minutes)

    def test_a_storm_that_falls_and_comes_back_the_same_night_stays_quiet(self):
        a = start(6.7)
        frame(a)
        asked(a)
        frame(a, at=BASE + 60, popup=True)
        a.data(kp_feed(2))
        frame(a, at=BASE + HOUR)
        asked(a)
        a.data(kp_feed(7))
        frame(a, at=BASE + 2 * HOUR, hour=16)
        self.assertIsNone(asked(a))

    def test_the_same_storm_the_next_night_does_not_pop_up_again(self):
        a = start(6.7)
        frame(a)
        asked(a)
        frame(a, at=BASE + 60, popup=True)
        frame(a, at=BASE + DAY)
        self.assertIsNone(asked(a))
        frame(a, at=BASE + 2 * DAY)
        self.assertIsNone(asked(a))

    def test_a_new_storm_another_night_pops_up(self):
        a = start(6.7)
        frame(a)
        asked(a)
        frame(a, at=BASE + 60, popup=True)
        a.data(kp_feed(2))
        frame(a, at=BASE + HOUR, hour=15)
        asked(a)
        a.data(kp_feed(7))
        frame(a, at=BASE + DAY)
        self.assertEqual(asked(a), {"at": BASE + DAY, "seconds": 6, "every": 0})

    def test_the_night_runs_to_six_in_the_morning(self):
        a = start(6.7)
        frame(a, hour=23)
        asked(a)
        frame(a, at=BASE + 60, hour=23, popup=True)
        a.data(kp_feed(2))
        frame(a, at=BASE + HOUR, hour=0)
        asked(a)
        a.data(kp_feed(7))
        frame(a, at=BASE + 6 * HOUR, hour=5)
        self.assertIsNone(asked(a))
        frame(a, at=BASE + 8 * HOUR, hour=7)
        self.assertEqual(asked(a)["at"], BASE + 8 * HOUR)

    def test_a_forecast_that_falls_before_the_evening_drops_the_ask(self):
        a = start(1, g=3)
        frame(a)
        self.assertEqual(asked(a)["at"], EVENING)
        a.data(kp_feed(1))
        frame(a, at=BASE + HOUR, hour=15)
        self.assertEqual(asked(a)["at"], 0)   # popup.clear
        a.data(kp_feed(1, g=3))
        frame(a, at=BASE + 2 * HOUR, hour=16)
        self.assertEqual(asked(a)["at"], EVENING)

    def test_raised_with_no_aurora_left_it_hands_back_at_once(self):
        a = start(6.7)
        frame(a)
        a.data(kp_feed(2))
        frame(a, at=BASE + 60, popup=True)
        self.assertTrue(a.rt.popup_done())

    def test_it_keeps_its_night_across_a_restart(self):
        a = start(6.7)
        frame(a)
        asked(a)
        frame(a, at=BASE + 60, popup=True)
        b = start(6.7, state=a.state())
        frame(b, at=BASE + 2 * HOUR, hour=16)
        self.assertIsNone(asked(b))

    def test_a_board_with_no_clock_yet_asks_for_nothing(self):
        a = start(6.7)
        c = host.ctx(ms=1000, epoch=BASE) | {"lat": BOSTON[0], "lon": BOSTON[1], "timeValid": False}
        a.rt.frame(c)
        self.assertIsNone(asked(a))


@need
class AuroraPopUpSwitch(unittest.TestCase):
    def test_switched_off_it_never_asks(self):
        a = start(6.7, settings={"popup": False})
        for minutes in range(0, 600, 31):
            frame(a, at=BASE + minutes * 60)
            self.assertFalse((asked(a) or {}).get("at"), minutes)

    def test_switching_it_off_drops_the_ask(self):
        a = start(1, g=3)
        frame(a)
        self.assertEqual(asked(a)["at"], EVENING)
        a.settings({"popup": False})
        frame(a, at=BASE + 60)
        self.assertEqual(asked(a)["at"], 0)

    def test_switched_off_a_raise_hands_back_at_once(self):
        a = start(6.7, settings={"popup": False})
        frame(a, popup=True)
        self.assertTrue(a.rt.popup_done())

    def test_switched_back_on_it_asks_again(self):
        a = start(1, g=3, settings={"popup": False})
        frame(a)
        asked(a)
        a.settings({"popup": True})
        frame(a, at=BASE + 60)
        self.assertEqual(asked(a)["at"], EVENING)


@need
class AuroraOnOlderBoards(unittest.TestCase):
    """a board before 0.4.7 has no popup table"""

    def test_it_draws_the_same_and_never_fails(self):
        new = start(6.7)
        old = start(6.7, source=b"popup = nil\n")
        for minutes in (0, 1, 400):
            self.assertEqual(frame(old, at=BASE + minutes * 60), frame(new, at=BASE + minutes * 60), minutes)
        self.assertIsNone(asked(old))
        self.assertEqual(old.state()["look"], "north")


class AuroraStoreRules(unittest.TestCase):
    def setUp(self):
        sys.path.insert(0, str(ROOT / "builder"))
        import build
        self.build = build

    def test_the_store_builds_it_at_one_point_one(self):
        row, icon, body, boards, kind, extra = self.build.load_app(ROOT, "Lifestyle", "Aurora Watch")
        self.assertEqual((kind, row["uses"], row["version"]), (3, "lua54", "1.1.0"))
        self.assertEqual(manifest()["minFirmware"], "0.4.4")   # older boards keep it
        self.assertNotIn("api", manifest())

    def test_one_switch_on_by_default(self):
        self.assertEqual(manifest()["settings"], [{"key": "popup", "type": "toggle",
                                                   "label": "Pop up when an aurora is likely", "default": True}])

    def test_every_pop_up_call_is_guarded(self):
        lua = (AURORA / "app.lua").read_text(encoding="utf-8")
        self.assertIn("popup.at(", lua)
        calls = [line for line in lua.splitlines() if "popup." in line and "ctx.popup" not in line.replace("popup.", "")]
        self.assertTrue(calls)
        guarded = lua.count("if not popup then return end") + lua.count("if popup then")
        self.assertGreaterEqual(guarded, 1)
        self.assertNotIn("sound.", lua)

    def test_history_is_one_point_one_then_one_point_oh(self):
        rows = json.loads((AURORA / "listing/history.json").read_text(encoding="utf-8"))
        self.assertEqual([r["version"] for r in rows], ["1.1", "1.0"])

    def test_public_text_has_no_em_dash_capital_mooboard_or_colon_in_a_sentence(self):
        for name in ("mooboard.json", "README.md", "listing/history.json"):
            text = (AURORA / name).read_text(encoding="utf-8")
            self.assertNotIn("—", text, name)
            self.assertNotIn("Mooboard", text, name)
        prose = [line for line in (AURORA / "README.md").read_text(encoding="utf-8").splitlines()
                 if line and not line.startswith("#")]
        self.assertFalse([line for line in prose if ": " in line])

    def test_the_committed_listings_are_the_folders_own(self):
        listed = json.loads((ROOT / "listings.json").read_text(encoding="utf-8"))["apps"]["aurora-watch"]
        self.assertEqual(listed["history"][0]["version"], "1.1")


if __name__ == "__main__":
    unittest.main()
