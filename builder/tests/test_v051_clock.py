"""A board shows an opened app before its clock is set, after a power cut say, and gives it 1969 for a date. An app that
saves by the day or the hour must change nothing then. Med Reminder 1.0.1, Desk Sprout 1.0.1, Desk Pet 1.0.1, Nudges
1.3.1, and Brew Companion 1.0.3, in the board's own Lua host + set DEVKIT and STORE_APPS_HOST or these skip. The kit
must be from firmware 0.4.7 or later, for its pop-ups. STORE_ROOT runs the same tests on another copy of the Store."""
import datetime
import json
import os
from pathlib import Path
import sys
import unittest
import zoneinfo

ROOT = Path(os.environ.get("STORE_ROOT") or Path(__file__).resolve().parents[2])
DEVKIT = os.environ.get("DEVKIT") or str(Path.home() / "mooboard/tmp-store-apps/devkit")
HOST = os.environ.get("STORE_APPS_HOST") or str(Path.home() / "mooboard/tmp-store-apps/tools")
HAVE = os.path.isdir(os.path.join(DEVKIT, "mooboard", "native")) and os.path.isfile(os.path.join(HOST, "host.py"))
if HAVE:
    sys.path.insert(0, HOST)
    import host
need = unittest.skipUnless(HAVE, "needs the dev kit's native runtime")

MEDS, SPROUT, PET = "Lifestyle/Med Reminder", "Lifestyle/Desk Sprout", "Lifestyle/Desk Pet"
NUDGES, BREW = "Lifestyle/Nudges", "Tools/Brew Companion"
APPS = (MEDS, SPROUT, PET, NUDGES, BREW)
NEW_YORK = zoneinfo.ZoneInfo("America/New_York")
DAY, HOUR = 86400, 3600


def at(y, m, d, h=0, mi=0, s=0, fold=0):
    return int(datetime.datetime(y, m, d, h, mi, s, tzinfo=NEW_YORK, fold=fold).timestamp())


class Board:
    """one app on a board: its clock as DevAppScene gives it, and restarts that keep only the saved state"""

    def __init__(self, folder, settings=None, state=None):
        self.folder, self.settings, self.ms = folder, settings or {}, 0
        self.start(state)

    def start(self, state):
        self.a = host.App(str(ROOT / self.folder), self.settings, state)
        self.rt = self.a.rt
        self.rt.popup(), self.rt.sounds()

    def restart(self):
        self.start(self.rt.state())

    def frame(self, epoch):
        """a frame at `epoch`, or with no clock at 0: the date is then 1969 in New York"""
        self.ms += 100
        t = datetime.datetime.fromtimestamp(epoch, NEW_YORK)
        return self.rt.frame({
            "monoMs": self.ms, "elapsedMs": self.ms, "epochSec": epoch, "year": t.year, "month": t.month, "day": t.day,
            "weekday": t.isoweekday() % 7, "hour": t.hour, "minute": t.minute, "second": t.second, "timeValid": epoch > 0,
            "clock24": False, "seconds": True, "night": False, "red": False, "online": epoch > 0, "popup": False})

    def no_clock(self, seconds=60):
        for _ in range(seconds):
            rgb = self.frame(0)
        return rgb

    def press(self, control):
        self.a.press(control)

    def state(self):
        return self.rt.state()

    def asked(self):
        got = self.rt.popup()
        return got["at"] if got and got["at"] else None


NOON = at(2026, 12, 30, 12)
SAVED = {MEDS: ({"doses": "Twice a day"}, {"day": 20261230, "taken": 1}), SPROUT: ({}, {"born": NOON - 20 * DAY, "watered": NOON - 2 * DAY}),
         PET: ({}, {"fed": NOON - HOUR}), NUDGES: ({}, {"water_at": NOON - 600, "stand_at": NOON - 600, "standing": True}),
         BREW: ({}, {"pick": 2, "ends": NOON + 120})}


@need
class NoClock(unittest.TestCase):
    def test_a_minute_with_no_clock_changes_nothing_saved_and_asks_nothing(self):
        for folder, (settings, state) in SAVED.items():
            b = Board(folder, settings, state)
            before = b.state()
            self.assertEqual({k: before[k] for k in state}, state)
            rgb = b.no_clock()
            self.assertEqual(b.state(), before, folder)
            self.assertIsNone(b.asked(), folder)
            self.assertEqual(b.rt.sounds(), (), folder)
            self.assertGreater(host.count_lit(rgb), 40, folder)

    def test_a_new_install_with_no_clock_saves_no_date(self):
        for folder in APPS:
            b = Board(folder)
            before = b.state()
            b.no_clock(3)
            self.assertEqual(b.state(), before, folder)
            b.frame(NOON)

    def test_every_option_draws_with_no_clock(self):
        for folder in APPS:
            for s in json.loads((ROOT / folder / "mooboard.json").read_text(encoding="utf-8")).get("settings", []):
                for option in s.get("options", []):
                    Board(folder, {s["key"]: option}).no_clock(2)

    def test_nothing_touches_the_edges_with_no_clock(self):
        for folder, (settings, state) in SAVED.items():
            rgb = Board(folder, settings, state).no_clock(2)
            rim = [(x, y) for y in range(32) for x in range(128) if (x in (0, 127) or y in (0, 31)) and host.at(rgb, x, y) != (0, 0, 0)]
            self.assertEqual(rim, [], folder)


@need
class Meds(unittest.TestCase):
    TWICE = {"doses": "Twice a day"}

    def look(self, b):
        s = b.state()
        return s["taken"], s["due"], s["next"]

    def test_a_power_cut_keeps_the_dose_taken_this_morning(self):
        b = Board(MEDS, self.TWICE)
        b.frame(at(2026, 12, 30, 8, 1))
        b.press("took")
        b.frame(at(2026, 12, 30, 8, 2))
        self.assertEqual(self.look(b), (1, 0, "8 pm"))
        b.restart()
        b.no_clock()
        b.frame(at(2026, 12, 30, 8, 10))
        self.assertEqual(self.look(b), (1, 0, "8 pm"))   # it said TAKE MEDS again

    def test_two_power_cuts_and_a_day_between(self):
        b = Board(MEDS, self.TWICE, {"day": 20261230, "taken": 2})
        b.no_clock()
        b.restart()
        b.no_clock()
        b.frame(at(2026, 12, 31, 7))
        self.assertEqual(self.look(b), (0, 0, "8 am"))

    def test_a_press_before_the_first_frame_counts_once_there_is_a_day(self):
        b = Board(MEDS, self.TWICE, {"day": 20261230, "taken": 0})
        b.press("took")
        b.no_clock()
        self.assertEqual(b.state()["taken"], 0)
        b.frame(at(2026, 12, 30, 9))
        self.assertEqual(self.look(b), (1, 0, "8 pm"))
        b.frame(at(2026, 12, 30, 9, 1))
        self.assertEqual(b.state()["taken"], 1)

    def test_presses_never_pass_the_days_doses(self):
        b = Board(MEDS, self.TWICE)
        for _ in range(5):
            b.press("took")
        b.no_clock(2)
        b.frame(NOON)
        self.assertEqual(b.state()["taken"], 2)

    def test_midnight_starts_the_count_over_once(self):
        b = Board(MEDS, self.TWICE, {"day": 20261230, "taken": 2})
        for s in range(-30, 0):
            b.frame(at(2026, 12, 31) + s)
            self.assertEqual(b.state()["taken"], 2)
        for s in range(0, 30):
            b.frame(at(2026, 12, 31) + s)
            self.assertEqual(self.look(b), (0, 0, "8 am"))

    def test_a_clock_put_back_over_midnight_keeps_both_days(self):
        b = Board(MEDS, self.TWICE, {"day": 20261230, "taken": 2})
        b.frame(at(2026, 12, 31, 0, 0, 5))
        b.frame(at(2026, 12, 30, 23, 59, 50))
        self.assertEqual(self.look(b), (2, 0, "tomorrow"))
        b.frame(at(2026, 12, 31, 0, 0, 1))
        self.assertEqual(self.look(b), (0, 0, "8 am"))

    def test_a_wrong_day_put_right_gets_the_count_back(self):
        b = Board(MEDS, self.TWICE, {"day": 20261230, "taken": 1})
        b.frame(at(2027, 6, 1, 12))
        b.frame(at(2026, 12, 30, 12))
        self.assertEqual(self.look(b), (1, 0, "8 pm"))

    def test_the_daylight_saving_nights(self):
        for night, morning in ((at(2027, 3, 13, 22), at(2027, 3, 14, 8)), (at(2027, 11, 6, 22), at(2027, 11, 7, 8))):
            b = Board(MEDS, self.TWICE)
            b.frame(night)
            b.press("took"), b.press("took")
            days = []
            for t in range(night, morning + 1, 600):
                b.frame(t)
                s = b.state()
                if not days or days[-1] != s["day"]:
                    days.append(s["day"])
                self.assertEqual(s["due"], 1 if t >= morning else 0, datetime.datetime.fromtimestamp(t, NEW_YORK))
            self.assertEqual(len(days), 2)   # one new day, the hour that comes twice included


@need
class SproutAndPet(unittest.TestCase):
    def test_a_power_cut_keeps_the_watering_and_the_age(self):
        b = Board(SPROUT, state=SAVED[SPROUT][1])
        b.no_clock()
        b.frame(NOON)
        s = b.state()
        self.assertEqual((s["next"], s["mood"], s["born"], s["watered"]), ("in 5 days", "happy", NOON - 20 * DAY, NOON - 2 * DAY))

    def test_a_new_plant_is_as_old_as_its_first_real_day(self):
        b = Board(SPROUT)
        b.no_clock()
        b.frame(NOON)
        self.assertEqual((b.state()["born"], b.state()["next"]), (NOON, "in 7 days"))

    def test_watering_with_no_clock_counts_from_when_it_is_set(self):
        b = Board(SPROUT, state={"born": NOON - 20 * DAY, "watered": NOON - 9 * DAY})
        b.press("watered")
        b.no_clock()
        self.assertEqual(b.state()["watered"], NOON - 9 * DAY)
        b.frame(NOON)
        self.assertEqual((b.state()["watered"], b.state()["next"]), (NOON, "in 7 days"))

    def test_a_clock_that_goes_back_and_comes_right_loses_nothing(self):
        for folder, key in ((SPROUT, "watered"), (PET, "fed")):
            b = Board(folder, state=SAVED[folder][1])
            saved = b.state()[key]
            for t in (NOON, at(2026, 1, 1), NOON - 5 * DAY, NOON):
                b.frame(t)
                self.assertEqual(b.state()[key], saved, (folder, t))
            self.assertEqual(b.state()["mood"], "happy")

    def test_the_days_over_midnight_and_the_daylight_saving_nights(self):
        for noon in (at(2026, 12, 30, 12), at(2027, 3, 13, 12), at(2027, 11, 6, 12)):
            b = Board(SPROUT, {"every": "2 days"}, {"born": noon, "watered": noon})
            seen = []
            for t in range(noon, noon + 2 * DAY + 1, 1800):
                b.frame(t)
                if not seen or seen[-1] != b.state()["mood"]:
                    seen.append(b.state()["mood"])
            self.assertEqual((seen, b.state()["next"]), (["happy", "thirsty", "wilting"], "now"))

    def test_a_power_cut_keeps_the_pet_fed(self):
        b = Board(PET, state={"fed": NOON - HOUR})
        b.no_clock()
        b.frame(NOON)
        self.assertEqual((b.state()["mood"], b.state()["fed"]), ("happy", NOON - HOUR))
        b.frame(NOON + 6 * HOUR)
        self.assertEqual(b.state()["mood"], "hungry")

    def test_a_meal_with_no_clock_counts(self):
        b = Board(PET, state={"fed": NOON - 20 * HOUR})
        b.press("feed")
        b.no_clock()
        b.frame(NOON)
        self.assertEqual((b.state()["mood"], b.state()["fed"]), ("happy", NOON))


@need
class NudgesAndBrew(unittest.TestCase):
    def test_a_power_cut_brings_no_nudge(self):
        b = Board(NUDGES, state=SAVED[NUDGES][1])
        b.no_clock()
        b.frame(NOON)
        self.assertEqual(b.rt.sounds(), ())
        self.assertEqual((b.state()["water_left"], b.state()["stand_left"]), ("50 min", "35 min"))
        self.assertEqual(b.asked(), NOON - 600 + 45 * 60)

    def test_presses_with_no_clock_count_when_it_is_set(self):
        b = Board(NUDGES, state=SAVED[NUDGES][1])
        b.press("drank"), b.press("moved")
        b.no_clock()
        b.frame(NOON)
        s = b.state()
        self.assertEqual((s["water_at"], s["stand_at"], s["standing"]), (NOON, NOON, False))

    def test_nudges_over_midnight_and_a_clock_put_back_a_little(self):
        b = Board(NUDGES, {"quiet": "Night mode"}, {"water_at": at(2026, 12, 30, 23, 50), "stand_at": at(2026, 12, 30, 23, 50)})
        b.frame(at(2026, 12, 31, 0, 0, 5))
        b.frame(at(2026, 12, 30, 23, 59, 50))
        self.assertEqual(b.rt.sounds(), ())
        self.assertEqual(b.state()["water_at"], at(2026, 12, 30, 23, 50))

    def test_a_brew_asked_for_with_no_clock_starts_once_it_is_set(self):
        b = Board(BREW)
        b.press("black")
        b.no_clock()
        self.assertIsNone(b.asked())
        b.frame(NOON)
        left = b.asked() - NOON
        self.assertTrue(60 <= left <= 900, left)
        b.frame(NOON + 60)
        self.assertNotEqual(b.state()["left"], "off")

    def test_a_brew_under_way_is_kept(self):
        b = Board(BREW, state=SAVED[BREW][1])
        b.no_clock()
        b.frame(NOON)
        self.assertEqual((b.state()["ends"], b.state()["left"]), (NOON + 120, "2:00"))


class Versions(unittest.TestCase):
    def test_the_patches_keep_their_minimum_and_their_page(self):
        for folder, version in ((MEDS, "1.0.1"), (SPROUT, "1.0.1"), (PET, "1.0.1"), (NUDGES, "1.3.1"), (BREW, "1.0.3")):
            man = json.loads((ROOT / folder / "mooboard.json").read_text(encoding="utf-8"))
            self.assertEqual((man["version"], man["minFirmware"]), (version, "0.4.1"), folder)


if __name__ == "__main__":
    unittest.main()
