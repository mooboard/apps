"""Brew Companion 1.0.1 (U984): a tap the board hands over before the app's first frame starts its brew, and a new
runtime at ready rings no second chime. Set DEVKIT and STORE_APPS_HOST as test_v045_renamed1.py does + the chime test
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


if __name__ == "__main__":
    unittest.main()
