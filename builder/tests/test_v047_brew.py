"""Brew Companion 1.0.1 (U984): a tap the board hands over before the app's first frame starts its brew, and a new
runtime at ready rings no second chime. 1.0.2: READY pops up when the steep ends, even off screen. Set DEVKIT and STORE_APPS_HOST as test_v045_renamed1.py does + the chime test
needs a kit runtime with sounds."""
import os
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
DEVKIT = os.environ.get("DEVKIT") or str(Path.home() / "mooboard/tmp-store-apps/devkit")
HOST = os.environ.get("STORE_APPS_HOST") or str(Path.home() / "mooboard/tmp-store-apps/tools")
HAVE = os.path.isdir(os.path.join(DEVKIT, "mooboard")) and os.path.isfile(os.path.join(HOST, "host.py"))
if HAVE:
    sys.path.insert(0, HOST)
    import host

BREW = "Tools/Brew Companion"
BASE = 1795100000


def app(state=None):
    return host.App(str(ROOT / BREW), None, state)


def frame(a, at=BASE):
    return a.rt.frame(host.ctx(epoch=at))


def rings(a):
    sounds = getattr(a.rt, "sounds", None)
    if sounds is None:
        raise unittest.SkipTest("needs a kit runtime with sounds")
    return "done" in sounds()


@unittest.skipUnless(HAVE, "needs the dev kit's native runtime")
class BrewBeforeAFrame(unittest.TestCase):
    def test_a_tap_before_any_frame_starts_its_brew(self):
        a = app()
        a.press("green")
        frame(a)
        self.assertEqual((a.state()["left"], a.state()["brew"]), ("2:30", "Green tea"))

    def test_a_new_runtime_at_ready_rings_once(self):
        a = app()
        frame(a)
        a.press("black")
        frame(a)
        frame(a, at=BASE + 240)
        self.assertTrue(rings(a))
        b = app(a.state())
        frame(b, at=BASE + 300)
        self.assertEqual(b.state()["left"], "ready")
        self.assertFalse(rings(b))


def raised(a, at):
    """a frame of Brew Companion raised as a pop-up"""
    return a.rt.frame(dict(host.ctx(epoch=at), popup=True))


def asked(a):
    return a.rt.popup()


@unittest.skipUnless(HAVE, "needs the dev kit's native runtime")
class BrewPopsUp(unittest.TestCase):
    def test_a_brew_asks_to_pop_up_when_it_is_done(self):
        a = app()
        frame(a)
        a.press("green")
        frame(a, at=BASE + 5)
        self.assertEqual(asked(a), {"at": BASE + 155, "seconds": 10, "every": 0})

    def test_raised_at_its_end_it_says_ready_and_chimes_once(self):
        a = app()
        frame(a)
        a.press("black")
        frame(a)
        asked(a)
        raised(a, BASE + 240)
        self.assertEqual(a.state()["left"], "ready")
        self.assertTrue(rings(a))
        self.assertFalse(a.rt.popup_done())
        raised(a, BASE + 241)
        self.assertFalse(rings(a))
        self.assertFalse(a.rt.popup_done())

    def test_stop_clears_its_pop_up(self):
        a = app()
        frame(a)
        a.press("oolong")
        frame(a)
        asked(a)
        a.press("stop")
        frame(a, at=BASE + 30)
        self.assertEqual(asked(a)["at"], 0)

    def test_raised_with_nothing_brewing_it_hands_back(self):
        a = app()
        frame(a)
        raised(a, BASE + 60)
        self.assertTrue(a.rt.popup_done())

    def test_ready_seen_on_its_turn_drops_the_pop_up(self):
        a = app()
        frame(a)
        a.press("green")
        frame(a)
        asked(a)
        frame(a, at=BASE + 150)
        self.assertEqual(a.state()["left"], "ready")
        self.assertEqual(asked(a)["at"], 0)

    def test_boards_without_pop_ups_ring_on_its_turn(self):
        a = host.App.__new__(host.App)
        a.rt = host.Runtime(b"popup = nil\n" + (ROOT / BREW / "app.lua").read_bytes(), {}, None)
        frame(a)
        a.press("black")
        frame(a)
        frame(a, at=BASE + 240)
        self.assertEqual(a.state()["left"], "ready")
        self.assertTrue(rings(a))


if __name__ == "__main__":
    unittest.main()
