"""Games take Difficulty (Easy, Normal, Hard) in place of Speed: every game's manifest, history, and README, the
builder's key table, and the firmware floor that reads the new key."""
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "builder"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build  # noqa: E402
import test_build  # noqa: E402

VERSIONS = {
    "Asteroid Lander": "1.3.0", "Breakout": "1.2.0", "Dino Dash": "1.3.0", "Falling Blocks": "1.2.0",
    "Flappy": "1.2.0", "Invaders": "1.2.0", "Jetpack Run": "1.3.0", "Light Cycles": "1.2.0", "Maze": "1.2.0",
    "Micro Racer": "1.3.0", "Minesweeper": "1.3.0", "Missile Defense": "1.3.0", "Pixel Pinball": "1.3.0",
    "Pixel Rally": "1.3.0", "Pong Clock": "1.2.0", "Snake": "1.2.0", "Target Practice": "1.3.0",
    "Tiny Dungeon Crawler": "1.3.0", "Word Guess": "1.3.0"}
LEVEL = {"key": "difficulty", "type": "choice", "label": "Difficulty", "default": "Normal",
         "options": ["Easy", "Normal", "Hard"]}
GAME_USES = ("pong", "snake", "blocks", "maze", "breakout", "invaders", "flappy", "cycles", "microracer",
             "pixelpinball", "microrogue", "spacelander", "dinorunner", "missiledefense", "minesweeper", "wordguess",
             "game")
SPEED_USES = ("lava", "aurora", "raincode", "synthwave", "dune")
FLOOR = "0.4.7-alpha.2"


def manifest(folder):
    return json.loads((ROOT / "Games" / folder / "mooboard.json").read_text(encoding="utf-8"))


class Manifests(unittest.TestCase):
    def test_every_game_with_settings_is_listed(self):
        with_settings = sorted(p.parent.name for p in (ROOT / "Games").glob("*/mooboard.json")
                               if json.loads(p.read_text(encoding="utf-8")).get("settings"))
        self.assertEqual(with_settings, sorted(VERSIONS))

    def test_each_takes_difficulty_and_no_speed(self):
        for folder, version in VERSIONS.items():
            man = manifest(folder)
            self.assertEqual([s for s in man["settings"] if s["key"] in ("difficulty", "speed")], [LEVEL], folder)
            self.assertNotIn("Speed", [s["label"] for s in man["settings"]], folder)
            self.assertGreaterEqual(build.order(man["version"]), build.order(version), folder)
            self.assertGreaterEqual(build.order(man["minFirmware"]), build.order(FLOOR), folder)

    def test_the_floor_is_the_first_firmware_with_the_key(self):
        self.assertEqual(build.DIFFICULTY_FIRMWARE, FLOOR)
        for folder in VERSIONS:
            self.assertEqual(manifest(folder)["minFirmware"], FLOOR, folder)

    def test_each_history_and_readme_say_so(self):
        for folder, version in VERSIONS.items():
            history = json.loads((ROOT / "Games" / folder / "listing" / "history.json").read_text(encoding="utf-8"))
            [row] = [r for r in history if r["version"] == version.rsplit(".", 1)[0]]
            self.assertIn("Difficulty", row["notes"], folder)
            readme = (ROOT / "Games" / folder / "README.md").read_text(encoding="utf-8")
            self.assertIn("- Difficulty: easy, normal, or hard.", readme, folder)
            for old in ("Speed:", "Game speed:", "Gravity:"):
                self.assertNotIn(old, readme, folder)

    def test_word_guess_does_not_promise_six_tries(self):
        self.assertEqual(manifest("Word Guess")["description"], "Find the five-letter word.")
        readme = (ROOT / "Games" / "Word Guess" / "README.md").read_text(encoding="utf-8")
        self.assertNotIn("six tries", readme)

    def test_listings_carry_the_new_history(self):
        listings = json.loads((ROOT / "listings.json").read_text(encoding="utf-8"))["apps"]
        for folder, version in VERSIONS.items():
            history = listings[manifest(folder)["id"]]["history"]
            self.assertIn(version.rsplit(".", 1)[0], [r["version"] for r in history], folder)


class Builder(unittest.TestCase):
    def test_the_table_names_difficulty_for_games_alone(self):
        for uses in GAME_USES:
            keys = build.RENDERER_KEYS[uses]["settings"]
            self.assertEqual(keys.get("difficulty"), ("choice", 3), uses)
            self.assertNotIn("speed", keys, uses)
        for uses in SPEED_USES:
            keys = build.RENDERER_KEYS[uses]["settings"]
            self.assertEqual(keys.get("speed"), ("choice", 3), uses)
            self.assertNotIn("difficulty", keys, uses)


class Floor(test_build.Catalog):
    def game(self, **changes):
        out = dict(test_build.manifest(id="breakout", name="Breakout", uses="breakout", category="Games",
                                       minFirmware=FLOOR, description="A paddle clears the wall."),
                   settings=[dict(LEVEL)])
        out.update(changes)
        return out

    def test_a_game_with_difficulty_builds_at_the_floor(self):
        self.tree(self.game(), None, "Games", "Breakout").build()

    def test_an_older_floor_is_refused(self):
        self.refused(self.game(minFirmware="0.4.6"), "needs minFirmware %s or later" % FLOOR,
                     category="Games", folder="Breakout")

    def test_speed_is_no_longer_a_games_key(self):
        speed = dict(LEVEL, key="speed", label="Speed", options=["Slow", "Normal", "Fast"])
        self.refused(self.game(settings=[speed]), "speed", category="Games", folder="Breakout")


if __name__ == "__main__":
    unittest.main()
