"""Nudges 1.1, 1.2, and 1.3 (0.4.7): one app for water and for sitting and standing. The store's rules and the LED icon need
nothing but Pillow, and the app runs in the board's own Lua host (the dev kit's native runtime) + set DEVKIT and
STORE_APPS_HOST or those tests skip, as test_v044_apps.py does."""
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
NUDGES = ROOT / "Lifestyle/Nudges"
need = unittest.skipUnless(HAVE, "needs the dev kit's native runtime")
# stands in for the board's speaker
HEARD = 'sound = {play = function(name) state.heard = (state.heard or "") .. name .. " " end}\n'
# 1.3: the new sound, then the one older firmware plays instead, in one frame
WATER = ["drip", "bonus"]
STAND = ["bell", "phase"]


def manifest():
    return json.loads((NUDGES / "mooboard.json").read_text(encoding="utf-8"))


def start(settings=None, state=None, hour=14):
    values = {s["key"]: s["default"] for s in manifest()["settings"]}
    values.update(settings or {})
    a = host.App.__new__(host.App)
    a.rt = host.Runtime(HEARD.encode() + (NUDGES / "app.lua").read_bytes(), values, state)
    frame(a, 0, hour=hour)
    return a


def frame(a, minutes, ms=0, hour=14, night=False):
    """a frame `minutes` after BASE with the board `ms` into its run"""
    return a.rt.frame(host.ctx(ms=ms, epoch=BASE + int(minutes * 60), hour=hour, night=night))


def left(a):
    return a.state().get("water_left"), a.state().get("stand_left")


def heard(a):
    return (a.state().get("heard") or "").split()


def art(rgb, x0=0, x1=32):
    """the lit dots left of the words"""
    return {(x, y) for y in range(32) for x in range(x0, x1) if host.at(rgb, x, y) != (0, 0, 0)}


@need
class NudgesPopUp(unittest.TestCase):
    def test_a_due_nudge_plays_five_seconds_then_goes_away_on_its_own(self):
        a = start({"show": "Water"})
        frame(a, 59, ms=1000)
        self.assertNotEqual(left(a)[0], "now")
        frame(a, 61, ms=10000)
        self.assertEqual(left(a)[0], "now")
        frame(a, 61, ms=14900)
        self.assertEqual(left(a)[0], "now")
        frame(a, 61, ms=15100)
        self.assertEqual(left(a)[0], "1h")
        frame(a, 100, ms=20000)
        self.assertNotEqual(left(a)[0], "now")
        frame(a, 122, ms=30000)
        self.assertEqual(left(a)[0], "now")

    def test_each_nudge_sounds_once(self):
        a = start({"show": "Water"})
        for ms in range(10000, 16000, 100):
            frame(a, 61, ms=ms)
        self.assertEqual(heard(a), WATER)
        b = start({"show": "Stand"})
        for ms in range(10000, 16000, 100):
            frame(b, 46, ms=ms)
        self.assertEqual(heard(b), STAND)

    def test_nothing_sounds_before_a_nudge_or_in_quiet_hours(self):
        a = start()
        frame(a, 30, ms=1000)
        frame(a, 600, ms=2000, hour=23)
        self.assertEqual(heard(a), [])

    def test_both_due_play_one_after_the_other_water_first(self):
        a = start({"water": "30 min", "stand": "30 min"})
        frame(a, 31, ms=10000)
        self.assertEqual(left(a), ("now", "now"))
        self.assertEqual(heard(a), WATER)
        frame(a, 31, ms=15100)
        self.assertEqual(left(a), ("30 min", "now"))
        self.assertEqual(heard(a), WATER + STAND)
        frame(a, 31, ms=20200)
        self.assertEqual(left(a), ("30 min", "30 min"))

    def test_the_glass_fills_while_water_plays(self):
        a = start({"show": "Water"})
        blue = lambda rgb: sum(1 for p in host.lit(rgb) if p[2] > p[0] + 40)
        early = blue(frame(a, 61, ms=10200))
        late = blue(frame(a, 61, ms=13500))
        self.assertGreater(late, early)

    def test_the_figure_gets_up_then_the_next_nudge_sits_it_down(self):
        a = start({"show": "Stand"})
        top = lambda rgb: min(y for x, y in art(rgb))
        seated = top(frame(a, 46, ms=10000))
        self.assertLess(top(frame(a, 46, ms=12500)), seated)
        frame(a, 46, ms=15100)
        self.assertTrue(a.state()["standing"])
        up = top(frame(a, 92, ms=30000))
        self.assertGreater(top(frame(a, 92, ms=32500)), up)
        frame(a, 92, ms=35100)
        self.assertFalse(a.state()["standing"])

    def test_one_kind_alone_never_plays_the_other(self):
        a = start({"show": "Water"})
        frame(a, 50, ms=10000)
        self.assertEqual(left(a)[1], "off")
        self.assertEqual(heard(a), [])
        b = start({"show": "Stand"})
        frame(b, 200, ms=10000)
        self.assertEqual((left(b)[0], heard(b)), ("off", STAND))

    def test_nothing_touches_the_edges(self):
        a = start({"water": "30 min", "stand": "30 min"})
        for minutes, ms in ((5, 0), (31, 10000), (31, 12000), (31, 15100), (31, 17500)):
            rgb = frame(a, minutes, ms=ms)
            edge = [(x, y) for y in range(32) for x in range(128)
                    if (x in (0, 127) or y in (0, 31)) and host.at(rgb, x, y) != (0, 0, 0)]
            self.assertEqual(edge, [], (minutes, ms))


@need
class NudgesSounds(unittest.TestCase):
    """1.3: water drips and stand rings a bell + each asked beside bonus or phase in its first frame, so firmware that
    knows drip and bell plays them and older firmware plays the old sound"""

    def first_heard(self, show, minutes):
        a = start({"show": show})
        for ms in range(10000, 11000, 100):
            frame(a, minutes, ms=ms)
            if heard(a):
                return heard(a)
        return []

    def test_water_asks_drip_then_bonus_in_one_frame(self):
        self.assertEqual(self.first_heard("Water", 61), ["drip", "bonus"])

    def test_stand_asks_bell_then_phase_in_one_frame(self):
        self.assertEqual(self.first_heard("Stand", 46), ["bell", "phase"])

    def test_no_sound_table_is_no_error(self):
        a = host.App.__new__(host.App)
        a.rt = host.Runtime(b"sound = nil\n" + (NUDGES / "app.lua").read_bytes(),
                            {s["key"]: s["default"] for s in manifest()["settings"]}, None)
        frame(a, 0)
        for ms in range(10000, 11000, 100):
            frame(a, 61, ms=ms)
        self.assertEqual(left(a)[0], "now")


@need
class NudgesButtons(unittest.TestCase):
    def test_snooze_holds_every_nudge_ten_minutes(self):
        a = start({"water": "30 min", "stand": "30 min"})
        frame(a, 31, ms=10000)
        a.press("snooze")
        frame(a, 31, ms=10100)
        self.assertEqual(left(a), ("10 min", "10 min"))
        frame(a, 40, ms=20000)
        self.assertNotIn("now", left(a))
        frame(a, 42, ms=30000)
        self.assertEqual(left(a)[0], "now")
        self.assertEqual(heard(a), WATER + WATER)

    def test_i_drank_ends_the_water_nudge_and_starts_its_timer_over(self):
        a = start({"show": "Water"})
        frame(a, 61, ms=10000)
        a.press("drank")
        frame(a, 61, ms=10100)
        self.assertEqual(left(a)[0], "1h")

    def test_i_switched_flips_the_figure_and_starts_its_timer_over(self):
        a = start({"show": "Stand"})
        frame(a, 20, ms=1000)
        a.press("moved")
        frame(a, 20, ms=1100)
        self.assertTrue(a.state()["standing"])
        self.assertEqual(left(a)[1], "45 min")


@need
class NudgesQuiet(unittest.TestCase):
    def test_quiet_hours_hold_every_nudge_and_dim_the_screen(self):
        a = start()
        quiet = frame(a, 600, ms=1000, hour=23)
        self.assertEqual(left(a), ("quiet", "quiet"))
        self.assertGreater(host.count_lit(quiet), 0)
        self.assertTrue(all(max(p) < 120 for p in host.lit(quiet)))

    def test_the_first_nudge_comes_a_full_interval_after_quiet_ends(self):
        a = start()
        frame(a, 600, ms=1000, hour=6)
        frame(a, 601, ms=2000, hour=7)
        self.assertEqual(left(a), ("59 min", "44 min"))
        self.assertEqual(heard(a), [])

    def test_night_mode_follows_the_boards_night(self):
        a = start({"quiet": "Night mode"})
        frame(a, 5, ms=1000, hour=12, night=True)
        self.assertEqual(left(a)[0], "quiet")
        b = start({"quiet": "Off"})
        frame(b, 5, ms=1000, hour=3, night=True)
        self.assertNotEqual(left(b)[0], "quiet")


@need
class NudgesGlass(unittest.TestCase):
    """the glass is straight: both walls the same height, a level base, and even water"""

    def glasses(self):
        a = start({"show": "Water"})
        out = [art(frame(a, 20, ms=1000), 34, 50)]
        b = start({"show": "Water"})
        out += [art(frame(b, 61, ms=ms)) for ms in (10000, 11500, 13200, 14500)]
        both = start()
        out.append(art(frame(both, 20, ms=1000), 0, 16))
        quiet = start({"show": "Water"})
        out.append(art(frame(quiet, 5, ms=1000, hour=23), 34, 50))
        return out

    def test_every_glass_mirrors_left_to_right(self):
        for n, dots in enumerate(self.glasses()):
            xs = [x for x, _ in dots]
            lo, hi = min(xs), max(xs)
            self.assertEqual(dots, {(lo + hi - x, y) for x, y in dots}, n)

    def test_both_walls_are_straight_and_the_same_height(self):
        for n, dots in enumerate(self.glasses()):
            xs = [x for x, _ in dots]
            lo, hi = min(xs), max(xs)
            wall = lambda x: sorted(y for xx, y in dots if xx == x)
            self.assertEqual(wall(lo), wall(hi), n)
            self.assertEqual(wall(lo), list(range(wall(lo)[0], wall(lo)[0] + 16)), n)

    def test_the_base_is_level_and_as_wide_as_the_glass(self):
        for n, dots in enumerate(self.glasses()):
            xs = [x for x, _ in dots]
            bottom = max(y for _, y in dots)
            self.assertEqual(sorted(x for x, y in dots if y == bottom), list(range(min(xs), max(xs) + 1)), n)


class NudgesStoreRules(unittest.TestCase):
    def setUp(self):
        sys.path.insert(0, str(ROOT / "builder"))
        import build
        self.build = build

    def test_the_store_builds_it_at_one_point_three(self):
        row, icon, body, boards, kind, extra = self.build.load_app(ROOT, "Lifestyle", "Nudges")
        self.assertEqual((kind, row["uses"], row["version"]), (3, "lua54", "1.3.0"))
        self.assertEqual(manifest()["minFirmware"], "0.4.1")   # older boards keep it
        self.assertEqual(manifest()["sources"], [])

    def test_four_settings_and_no_more(self):
        self.assertEqual([(s["key"], s["type"]) for s in manifest()["settings"]],
                         [("show", "choice"), ("water", "choice"), ("stand", "choice"), ("quiet", "choice")])

    def test_saved_choices_from_one_point_oh_still_fit(self):
        options = {s["key"]: s["options"] for s in manifest()["settings"]}
        self.assertEqual(options["show"], ["Both", "Water", "Stand"])
        for key, old in (("water", ["30 min", "45 min", "1 hour", "90 min", "2 hours"]),
                         ("stand", ["20 min", "30 min", "45 min", "1 hour", "90 min"]),
                         ("quiet", ["Off", "9 pm to 7 am", "10 pm to 7 am", "11 pm to 8 am", "Night mode"])):
            self.assertEqual(options[key], old, key)

    def test_done_buttons_a_snooze_and_two_readouts(self):
        self.assertEqual({c["key"]: c["type"] for c in manifest()["controls"]},
                         {"drank": "button", "moved": "button", "snooze": "button", "water_left": "readout",
                          "stand_left": "readout"})

    def test_every_option_and_button_the_lua_reads_is_in_the_manifest(self):
        import re
        lua = (NUDGES / "app.lua").read_text(encoding="utf-8")
        for s in manifest()["settings"]:
            for option in s["options"]:
                if option not in ("Both", "Off"):
                    self.assertIn('"%s"' % option, lua, option)
        keys = re.findall(r'input\.control == "([a-z_]+)"', lua)
        self.assertEqual(sorted(keys), ["drank", "moved", "snooze"])

    def test_history_is_one_point_three_down_to_one_point_oh(self):
        rows = json.loads((NUDGES / "listing/history.json").read_text(encoding="utf-8"))
        self.assertEqual([r["version"] for r in rows], ["1.3", "1.2", "1.1", "1.0"])

    def test_public_text_promises_no_sound_or_pop_up_a_board_lacks(self):
        rows = json.loads((NUDGES / "listing/history.json").read_text(encoding="utf-8"))
        readme = (NUDGES / "README.md").read_text(encoding="utf-8")
        for text in [manifest()["description"], readme] + [r["notes"] for r in rows]:
            self.assertNotRegex(text.lower(), r"\bdrips?\b|\bbells?\b|;")
            if "sound" in text:
                self.assertIn("supported", text)
            if "pop" in text:
                self.assertIn("0.4.7 or later", text)
        self.assertIn("while Nudges is showing", readme)

    def test_every_pop_up_call_is_guarded_and_no_api_level_is_asked(self):
        self.assertNotIn("api", manifest())
        a = host.App.__new__(host.App) if HAVE else None
        if a is None:
            self.skipTest("needs the dev kit's native runtime")
        a.rt = host.Runtime(b"popup = nil\n" + HEARD.encode() + (NUDGES / "app.lua").read_bytes(),
                            {s["key"]: s["default"] for s in manifest()["settings"]}, None)
        frame(a, 0)
        for ms in range(10000, 11000, 100):
            frame(a, 61, ms=ms)
        self.assertEqual(left(a)[0], "now")

    def test_public_text_has_no_em_dash_capital_mooboard_or_colon_in_a_sentence(self):
        for name in ("mooboard.json", "README.md", "listing/history.json"):
            text = (NUDGES / name).read_text(encoding="utf-8")
            self.assertNotIn("—", text, name)
            self.assertNotIn("Mooboard", text, name)
        prose = [line for line in (NUDGES / "README.md").read_text(encoding="utf-8").splitlines()
                 if line and not line.startswith("#")]
        self.assertFalse([line for line in prose if ": " in line])

    def test_water_reminder_and_sit_stand_left_the_store(self):
        for folder in ("Lifestyle/Water Reminder", "Lifestyle/Sit Stand"):
            self.assertFalse((ROOT / folder).exists(), folder)
        listed = json.loads((ROOT / "listings.json").read_text(encoding="utf-8"))["apps"]
        self.assertIn("nudges", listed)
        self.assertNotIn("water-reminder", listed)
        self.assertNotIn("sit-stand", listed)
        folders = [f for _, f in self.build.find_apps(ROOT)]
        self.assertIn("Nudges", folders)
        self.assertNotIn("Water Reminder", folders)
        self.assertNotIn("Sit Stand", folders)

    def test_the_committed_listings_are_the_folders_own(self):
        listed = json.loads((ROOT / "listings.json").read_text(encoding="utf-8"))["apps"]["nudges"]
        self.assertEqual(listed["history"][0]["version"], "1.3")


class NudgesLedIcon(unittest.TestCase):
    """Home's icon: the glass fills, then the figure gets up, then back + icon.png is the glass, its first frame"""

    def setUp(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("needs Pillow")
        self.Image = Image
        path = NUDGES / "listing/icon-led.png"
        img = Image.open(path).convert("RGB")
        self.assertEqual((img.width, img.height % 12), (12, 0))
        self.assertLessEqual(path.stat().st_size, 4096)
        self.frames = [[[img.getpixel((x, f * 12 + y)) for x in range(12)] for y in range(12)]
                       for f in range(img.height // 12)]

    @staticmethod
    def blue(frame):
        return sum(1 for row in frame for p in row if p[2] > p[0] + 40)

    @staticmethod
    def amber(frame):
        return sum(1 for row in frame for p in row if p[0] > p[2] + 100)

    def test_it_is_twenty_to_thirty_two_frames(self):
        self.assertTrue(20 <= len(self.frames) <= 32, len(self.frames))

    def test_the_still_icon_is_the_glass_and_the_loops_first_frame(self):
        icon = self.Image.open(NUDGES / "icon.png").convert("RGB")
        self.assertEqual(icon.size, (32, 32))
        got = [[icon.getpixel((4 + x * 2, 4 + y * 2)) for x in range(12)] for y in range(12)]
        self.assertEqual(got, self.frames[0])
        self.assertEqual(self.amber(self.frames[0]), 0)
        self.assertGreater(self.blue(self.frames[0]), 0)

    @staticmethod
    def pushed(frame):
        """a push shows dots in the outer columns, where neither picture has any"""
        return any(row[0] != (0, 0, 0) or row[11] != (0, 0, 0) for row in frame)

    def test_the_glass_fills_then_the_figure_gets_up(self):
        still = [(i, f) for i, f in enumerate(self.frames) if not self.pushed(f)]
        figure = [i for i, f in still if self.amber(f) and not self.blue(f)]
        glass = [i for i, f in still if self.blue(f) and not self.amber(f)]
        self.assertEqual(len(glass) + len(figure), len(still))
        self.assertGreaterEqual(len(glass), 8)
        self.assertGreaterEqual(len(figure), 6)
        self.assertLess(max(glass), min(figure))
        self.assertGreater(self.blue(self.frames[max(glass)]), self.blue(self.frames[0]))
        top = lambda f: min(y for y in range(12) if any(p[0] > p[2] + 100 or p == (245, 233, 214) for p in f[y]))
        self.assertLess(top(self.frames[max(figure)]), top(self.frames[min(figure)]))

    def test_each_change_is_a_two_frame_push(self):
        pushes = [i for i, f in enumerate(self.frames) if self.pushed(f)]
        self.assertEqual(len(pushes), 4)
        self.assertEqual(pushes[1] - pushes[0], 1)
        self.assertEqual(pushes[2:], [len(self.frames) - 2, len(self.frames) - 1])
        self.assertTrue(self.blue(self.frames[pushes[0] - 1]) and self.amber(self.frames[pushes[1] + 1]))

    def test_the_glass_is_straight_in_every_frame_it_stands_alone(self):
        wall = (110, 135, 147)
        for i, f in enumerate(self.frames):
            if self.amber(f) or self.pushed(f):
                continue
            cols = sorted({x for y in range(12) for x in range(12) if f[y][x] == wall})
            lo, hi = cols[0], cols[-1]
            rows = lambda x: [y for y in range(12) if f[y][x] == wall]
            self.assertEqual(rows(lo), rows(hi), i)
            self.assertEqual(lo + hi, 11, i)
            base = max(rows(lo))
            self.assertTrue(all(f[base][x] == wall for x in range(lo, hi + 1)), i)
            water = [[x for x in range(12) if f[y][x] == (60, 170, 255)] for y in range(12)]
            self.assertTrue(all(w == list(range(lo + 1, hi)) for w in water if w), i)


def raised(a, minutes, ms=0, hour=14, night=False):
    """a frame of Nudges raised as a pop-up"""
    return a.rt.frame(dict(host.ctx(ms=ms, epoch=BASE + int(minutes * 60), hour=hour, night=night), popup=True))


def asked(a):
    return a.rt.popup()


@need
class NudgesPopsUp(unittest.TestCase):
    """1.2 asks the board to raise it at its next nudge and hands back when the nudge is done"""

    def test_it_asks_for_its_next_nudge(self):
        a = start({"show": "Water"})
        self.assertEqual(asked(a), {"at": BASE + 3600, "seconds": 10, "every": 3600})
        b = start()
        self.assertEqual(asked(b), {"at": BASE + 45 * 60, "seconds": 10, "every": 45 * 60})

    def test_snooze_moves_the_ask(self):
        a = start({"show": "Water"})
        asked(a)
        frame(a, 55)
        a.press("snooze")
        frame(a, 55, ms=100)
        self.assertEqual(asked(a)["at"], BASE + 65 * 60)

    def test_quiet_hours_move_it_a_full_interval_past_their_end(self):
        a = start({"show": "Water", "water": "2 hours"}, hour=21)
        # 9:05 pm plus two hours is quiet, so 7 am plus two hours
        self.assertEqual(asked(a)["at"], BASE + (2 * 3600 + 55 * 60) + 9 * 3600)
        b = start({"show": "Water", "water": "2 hours", "quiet": "Night mode"}, hour=21)
        self.assertEqual(asked(b)["at"], BASE + 2 * 3600)   # the board's night keeps it away

    def test_raised_it_plays_sounds_once_then_hands_back(self):
        a = start({"show": "Water"})
        asked(a)
        raised(a, 60, ms=10000)
        self.assertEqual(heard(a), WATER)
        self.assertFalse(a.rt.popup_done())
        for ms in range(10100, 15000, 100):
            raised(a, 60, ms=ms)
        self.assertFalse(a.rt.popup_done())
        raised(a, 60, ms=15100)
        self.assertTrue(a.rt.popup_done())
        self.assertEqual(asked(a)["at"], BASE + 60 * 60 + 15 + 3600)

    def test_raised_with_nothing_due_it_hands_back_at_once(self):
        a = start({"show": "Water"})
        a.press("drank")
        raised(a, 30, ms=10000)
        self.assertTrue(a.rt.popup_done())

    def test_boards_without_pop_ups_play_it_on_its_turn(self):
        values = {s["key"]: s["default"] for s in manifest()["settings"]}
        values["show"] = "Water"
        a = host.App.__new__(host.App)
        a.rt = host.Runtime(b"popup = nil\n" + HEARD.encode() + (NUDGES / "app.lua").read_bytes(), values, None)
        frame(a, 0)
        frame(a, 61, ms=10000)
        self.assertEqual(left(a)[0], "now")
        self.assertEqual(heard(a), WATER)


if __name__ == "__main__":
    unittest.main()
