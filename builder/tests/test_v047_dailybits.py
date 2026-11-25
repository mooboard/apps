"""Daily Bits 1.0 (0.4.7): Fun Facts, Joke of the Day, Word of the Day, and Quotes as one app on the firmware's
dailybits renderer. The builder's rules for its four lists, the app in the repo, and the four old apps gone.
The icon tests need Pillow."""
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_build as tb  # noqa: E402

build = tb.build
APP = ROOT / "Lifestyle" / "Daily Bits"
OLD = {"fun-facts": "Fun Facts", "joke-of-the-day": "Joke of the Day", "word-of-the-day": "Word of the Day",
       "quotes": "Quotes"}
KINDS = ("facts", "jokes", "word", "quotes")
SWITCHES = [{"key": key, "type": "toggle", "label": label, "default": True}
            for key, label in zip(KINDS, ("Facts", "Jokes", "Word", "Quotes"))]
SRC = "https://en.wikipedia.org/wiki/Octopus"
LISTS = {"facts": [["An octopus has three hearts.", SRC]],
         "jokes": [["Why?", "Because."]],
         "word": [["lucid", "adjective", "clear and easy to understand"]],
         "quotes": [["Well begun is half done.", "Aristotle", "Politics", -350]]}


def man(**changes):
    fields = dict(id="daily-bits", name="Daily Bits", uses="dailybits", minFirmware="0.4.7-alpha.1",
                  description="Facts, jokes, words, and quotes.", settings=SWITCHES)
    return tb.manifest(**dict(fields, **changes))


def data(**changes):
    out = {kind + ".json": json.dumps({"format": 1, "items": items}).encode() for kind, items in LISTS.items()}
    for name, items in changes.items():
        if items is None:
            del out[name + ".json"]
        else:
            out[name + ".json"] = json.dumps({"format": 1, "items": items}).encode()
    return out


class Builder(unittest.TestCase):
    def tree(self, manifest, lists):
        tree = tb.Tree(self)
        tree.app("Lifestyle", "Daily Bits", manifest, lists)
        return tree

    def refused(self, words, manifest=None, lists=None):
        with self.assertRaises(build.Refused) as caught:
            self.tree(manifest or man(), data() if lists is None else lists).build()
        self.assertIn(words, str(caught.exception))

    def test_the_renderer_is_last_with_four_switches(self):
        self.assertEqual(build.CATALOG_USES[-1], "dailybits")
        row = build.RENDERER_KEYS["dailybits"]
        self.assertEqual((row["kind"], row["needs"], row["controls"]), ("card", ("clock",), {}))
        self.assertEqual(list(row["settings"].items()), [(kind, ("toggle", 0)) for kind in KINDS])
        self.assertEqual(build.USES_FIRMWARE["dailybits"], "0.4.7-alpha.1")

    def test_it_packs_its_four_lists_cut_as_the_four_apps_cut_theirs(self):
        out = self.tree(man(), data()).build()
        package = zipfile.ZipFile(os.path.join(out, "daily-bits-1.0.0.mooboard"))
        self.assertEqual(package.namelist(), ["mooboard.json", "icon.png", "data/facts.json", "data/jokes.json",
                                              "data/quotes.json", "data/word.json"])
        items = lambda kind: json.loads(package.read("data/%s.json" % kind))["items"]
        self.assertEqual(items("facts"), [["An octopus has three hearts."]])   # no source
        self.assertEqual(items("quotes"), [["Well begun is half done.", "Aristotle"]])
        self.assertEqual(items("jokes"), LISTS["jokes"])
        self.assertEqual(items("word"), LISTS["word"])

    def test_every_list_is_needed_and_nothing_else(self):
        words = "its data/ is facts.json, jokes.json, quotes.json, and word.json alone"
        self.refused(words, lists=data(word=None))
        self.refused(words, lists={})
        self.refused(words, lists=dict(data(), **{"list.json": b"{}"}))

    def test_each_list_keeps_its_own_apps_rules(self):
        self.refused("word", lists=data(word=[["lucid", "pronoun", "clear"]]))
        self.refused("repeats a joke", lists=data(jokes=[["Why?", "Because."], ["Why?", "Because."]]))
        self.refused("the fact must be 1 to 96", lists=data(facts=[["Two\nlines.", SRC]]))
        self.refused("must be format 1", lists=dict(data(), **{"quotes.json": b'{"items": [["a"]]}'}))

    def test_it_needs_the_first_firmware_with_the_renderer(self):
        self.refused("needs minFirmware 0.4.7-alpha.1 or later", man(minFirmware="0.4.6"))
        self.refused("", man(settings=SWITCHES + [{"key": "riddles", "type": "toggle", "label": "Riddles",
                                                   "default": True}]))


class Store(unittest.TestCase):
    def test_the_manifest(self):
        m = json.loads((APP / "mooboard.json").read_text(encoding="utf-8"))
        self.assertEqual((m["id"], m["name"], m["version"], m["category"], m["uses"], m["minFirmware"]),
                         ("daily-bits", "Daily Bits", "1.0.0", "Lifestyle", "dailybits", "0.4.7-alpha.1"))
        self.assertEqual(m["settings"], SWITCHES)

    def test_the_lists_are_the_four_apps_whole(self):
        counts = {kind: len(json.loads((APP / "data" / (kind + ".json")).read_text(encoding="utf-8"))["items"])
                  for kind in KINDS}
        self.assertEqual(counts, {"facts": 400, "jokes": 366, "word": 366, "quotes": 398})

    def test_the_four_old_apps_are_out_of_the_store(self):
        listings = json.loads((ROOT / "listings.json").read_text(encoding="utf-8"))["apps"]
        for app_id, folder in OLD.items():
            self.assertFalse((ROOT / "Lifestyle" / folder).exists(), folder)
            self.assertFalse(app_id in listings, app_id)
        self.assertTrue("daily-bits" in listings)

    def test_the_repo_builds_with_daily_bits_in_both_indexes(self):
        with tempfile.TemporaryDirectory() as out:
            build.build(str(ROOT), out, generated=tb.GENERATED)
            for name in ("index2.json",):
                ids = [row["id"] for row in json.load(open(os.path.join(out, name), encoding="utf-8"))["apps"]]
                self.assertIn("daily-bits", ids)
                self.assertFalse(set(OLD) & set(ids))
            package = zipfile.ZipFile(os.path.join(out, "daily-bits-1.0.0.mooboard"))
            self.assertEqual(len(package.namelist()), 6)
            for name in package.namelist()[2:]:
                self.assertLessEqual(package.getinfo(name).file_size, 64 * 1024, name)

    def test_the_listing(self):
        names = sorted(os.listdir(APP / "listing"))
        self.assertEqual(names, ["clip.webp", "history.json", "icon-led.png", "shot-1.png", "shot-2.png",
                                 "shot-3.png"])
        history = json.loads((APP / "listing" / "history.json").read_text(encoding="utf-8"))
        self.assertEqual([row["version"] for row in history], ["1.0"])


class Icons(unittest.TestCase):
    def setUp(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("needs Pillow")
        self.Image = Image

    def frames(self):
        strip = self.Image.open(APP / "listing" / "icon-led.png").convert("RGB")
        self.assertEqual(strip.size[0], 12)
        return [list(strip.crop((0, f * 12, 12, f * 12 + 12)).getdata()) for f in range(strip.size[1] // 12)]

    def test_the_led_icon_gives_each_of_the_four_icons_eight_frames(self):
        frames = self.frames()
        self.assertEqual(len(frames), 32)
        self.assertLessEqual(os.path.getsize(APP / "listing" / "icon-led.png"), 4 * 1024)
        blocks = [frames[i:i + 8] for i in range(0, 32, 8)]
        for a in range(4):
            self.assertGreaterEqual(len(set(map(tuple, blocks[a]))), 2, a)   # each one moves
            for b in range(a + 1, 4):
                self.assertFalse(set(map(tuple, blocks[a])) & set(map(tuple, blocks[b])), (a, b))

    def test_the_still_icon_is_the_first_frame_at_twice_the_size(self):
        icon = self.Image.open(APP / "icon.png").convert("RGB")
        self.assertEqual(icon.size, (32, 32))
        first = self.frames()[0]
        for y in range(32):
            for x in range(32):
                inside = 4 <= x < 28 and 4 <= y < 28
                want = first[((y - 4) // 2) * 12 + (x - 4) // 2] if inside else (0, 0, 0)
                self.assertEqual(icon.getpixel((x, y)), want, (x, y))


if __name__ == "__main__":
    unittest.main()
