import base64
import hashlib
import io
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
import zipfile
import zlib

BUILDER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.dirname(BUILDER)
sys.path.insert(0, BUILDER)
import build  # noqa: E402

GENERATED = "2026-10-19T08:00:00Z"


def png(width=32, height=32):
    rows = b"".join(b"\x00" + b"\x10\x20\x30" * width for _ in range(height))

    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body) & 0xFFFFFFFF)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(rows, 9)) + chunk(b"IEND", b""))


def manifest(**changes):
    out = {"format": 2, "id": "prayer", "name": "Prayer", "version": "1.0.0", "by": "mooboard",
           "description": "Aarti words in time with the recording.", "category": "Lifestyle", "uses": "prayer",
           "minFirmware": "0.3.0"}
    out.update(changes)
    return {key: value for key, value in out.items() if value is not None}


def pack_files():
    files = {"aartis/om.json": b'{"slug":"om"}', "glyphs/om.bin": b"PWG1\x00\x00\x00\x00",
             "recordings/yt-AbC_12.json": b'{"aarti":"om"}'}
    index = {"format": 1, "files": {path: hashlib.sha256(body).hexdigest() for path, body in files.items()}}
    files["pack.json"] = json.dumps(index).encode()
    return files


class Tree:
    """a throwaway store repo with one app folder"""

    def __init__(self, test):
        self.root = tempfile.mkdtemp()
        test.addCleanup(shutil.rmtree, self.root)
        self.app("Lifestyle", "Prayer", manifest(), pack_files())

    def write(self, path, body):
        full = os.path.join(self.root, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "wb") as f:
            f.write(body if isinstance(body, bytes) else body.encode())

    def app(self, category, folder, man, data, icon=None):
        base = "%s/%s/" % (category, folder)
        self.write(base + "mooboard.json", json.dumps(man, indent=2) if isinstance(man, dict) else man)
        self.write(base + "icon.png", png() if icon is None else icon)
        self.write(base + "README.md", "# %s\n" % folder)
        for path, body in data.items():
            self.write(base + "data/" + path, body)

    def build(self, **options):
        out = os.path.join(self.root, "dist")
        build.build(self.root, out, generated=GENERATED, **options)
        return out


def read(path):
    with open(path, "rb") as f:
        return f.read()


class Reproducible(unittest.TestCase):
    def test_same_tree_same_bytes(self):
        tree = Tree(self)
        first = tree.build()
        a = {name: read(os.path.join(first, name)) for name in os.listdir(first)}
        # newer times on every file and a fresh output folder change nothing
        for folder, _, names in os.walk(os.path.join(tree.root, "Lifestyle")):
            for name in names:
                os.utime(os.path.join(folder, name), (2000000000, 2000000000))
        shutil.rmtree(first)
        second = tree.build()
        b = {name: read(os.path.join(second, name)) for name in os.listdir(second)}
        self.assertEqual(sorted(a), ["cores.json", "icons2.bin", "index.json", "index2.json", "prayer-1.0.0.mooboard"])
        self.assertEqual(a, b)

    def test_files_written_in_another_order_same_bytes(self):
        one, two = Tree(self), Tree(self)
        shutil.rmtree(os.path.join(two.root, "Lifestyle"))
        data = pack_files()
        two.app("Lifestyle", "Prayer", manifest(), dict(reversed(list(data.items()))))
        self.assertEqual(read(os.path.join(one.build(), "prayer-1.0.0.mooboard")),
                         read(os.path.join(two.build(), "prayer-1.0.0.mooboard")))


class Package(unittest.TestCase):
    def setUp(self):
        self.tree = Tree(self)
        self.out = self.tree.build()
        self.data = read(os.path.join(self.out, "prayer-1.0.0.mooboard"))

    def test_stored_entries_in_the_fixed_order_with_fixed_times(self):
        z = zipfile.ZipFile(io.BytesIO(self.data))
        self.assertIsNone(z.testzip())
        self.assertEqual([i.filename for i in z.infolist()],
                         ["mooboard.json", "icon.png", "data/aartis/om.json", "data/glyphs/om.bin", "data/pack.json",
                          "data/recordings/yt-AbC_12.json"])
        for info in z.infolist():
            self.assertEqual(info.compress_type, zipfile.ZIP_STORED)
            self.assertEqual(info.date_time, (1980, 1, 1, 0, 0, 0))
            self.assertEqual(info.external_attr, build.REGULAR << 16)
            self.assertEqual(info.extra, b"")
        for path, body in pack_files().items():
            self.assertEqual(z.read("data/" + path), body)

    def test_manifest_is_laid_out_one_way(self):
        body = zipfile.ZipFile(io.BytesIO(self.data)).read("mooboard.json")
        self.assertEqual(body, (json.dumps(manifest(boards=["s3", "p4"]), ensure_ascii=False, indent=2)
                                + "\n").encode())
        self.assertEqual(list(json.loads(body)), ["format", "id", "name", "version", "by", "description",
                                                  "category", "uses", "minFirmware", "boards"])

    def test_index_is_the_contract_shape(self):
        raw = read(os.path.join(self.out, "index.json"))
        index = json.loads(raw)
        self.assertEqual(list(index), ["format", "generated", "categories", "apps"])
        self.assertEqual((index["format"], index["generated"], index["categories"]),
                         (1, GENERATED, ["Lifestyle", "Ambiance", "Clock Faces", "Games", "Tools", "AI"]))   # ai u574
        row = index["apps"][0]
        self.assertEqual(list(row), ["id", "name", "category", "by", "description", "version", "uses", "minFirmware",
                                     "boards", "file", "size", "sha256", "icon"])
        self.assertEqual(row["boards"], ["s3", "p4"])
        self.assertEqual(row["file"], "prayer-1.0.0.mooboard")
        self.assertEqual(row["size"], len(self.data))
        self.assertEqual(row["sha256"], hashlib.sha256(self.data).hexdigest())
        self.assertEqual(base64.b64decode(row["icon"]), png())
        self.assertFalse(os.path.exists(os.path.join(self.out, "index.sig")))

    def test_a_rebuild_drops_old_packages_only(self):
        keep = os.path.join(self.out, "notes.txt")
        stale = os.path.join(self.out, "prayer-0.9.0.mooboard")
        for path in (keep, stale):
            with open(path, "w") as f:
                f.write("x")
        self.tree.build()
        self.assertTrue(os.path.exists(keep))
        self.assertFalse(os.path.exists(stale))


class Rules(unittest.TestCase):
    def refused(self, edit, words):
        tree = Tree(self)
        edit(tree)
        out = os.path.join(tree.root, "dist")
        with self.assertRaises(build.Refused) as caught:
            build.build(tree.root, out, generated=GENERATED)
        self.assertIn(words, str(caught.exception))
        for name in ("index.json", "index2.json", "icons2.bin", "cores.json"):
            self.assertFalse(os.path.exists(os.path.join(out, name)))

    def replace(self, tree, man=None, data=None, icon=None, folder="Prayer", category="Lifestyle"):
        shutil.rmtree(os.path.join(tree.root, "Lifestyle"))
        tree.app(category, folder, manifest() if man is None else man, pack_files() if data is None else data, icon)

    def test_folder_not_a_category(self):
        self.refused(lambda t: self.replace(t, category="Utilities"), "Utilities is not a category")

    def test_manifest_category_must_be_its_folder(self):
        self.refused(lambda t: self.replace(t, manifest(category="Games")), "category must be Lifestyle")

    def test_name_is_the_folder(self):
        self.refused(lambda t: self.replace(t, manifest(name="prayer")), "name must be the folder's name")

    def test_format(self):
        self.refused(lambda t: self.replace(t, manifest(format=1)), "format must be 2")

    def test_unknown_key(self):
        self.refused(lambda t: self.replace(t, manifest(author="x")), "unknown key author")

    def test_repeated_key(self):
        text = json.dumps(manifest(), indent=2)[:-2] + ',\n  "id": "other"\n}'
        self.refused(lambda t: self.replace(t, text), "not valid JSON")

    def test_id(self):
        self.refused(lambda t: self.replace(t, manifest(id="Prayer")), "id must be")

    def test_version(self):
        self.refused(lambda t: self.replace(t, manifest(version="1.0")), "version must be")

    def test_min_firmware(self):
        self.refused(lambda t: self.replace(t, manifest(minFirmware="0.3")), "minFirmware must be")

    def test_boards(self):
        self.refused(lambda t: self.replace(t, manifest(boards=["s3", "s3"])), "boards must be")
        self.refused(lambda t: self.replace(t, manifest(boards=["c6"])), "boards must be")

    def test_uses(self):
        self.refused(lambda t: self.replace(t, manifest(uses="quake")), "uses must be one of")

    def test_gif_apps_wait(self):
        self.refused(lambda t: self.replace(t, manifest(uses=None)), "GIF apps")

    def test_description(self):
        self.refused(lambda t: self.replace(t, manifest(description="")), "description must be")
        self.refused(lambda t: self.replace(t, manifest(description="a\nb")), "description must be")

    def test_icon(self):
        self.refused(lambda t: self.replace(t, icon=png(16, 16)), "icon.png must be a 32x32 PNG")
        self.refused(lambda t: self.replace(t, icon=b"GIF89a"), "icon.png must be a 32x32 PNG")

    def test_audio_is_refused(self):
        data = dict(pack_files(), **{"recordings/song.mp3": b"ID3"})
        self.refused(lambda t: self.replace(t, data=data), "data/recordings/song.mp3 is not an allowed name")

    def test_stray_file_in_the_app_folder(self):
        self.refused(lambda t: t.write("Lifestyle/Prayer/song.wav", b"RIFF"), "song.wav is not part of an app")

    def test_too_deep(self):
        data = dict(pack_files(), **{"a/b/c/d.json": b"{}"})
        self.refused(lambda t: self.replace(t, data=data), "data/a/b/c/d.json is not an allowed name")

    def test_entry_too_big(self):
        data = pack_files()
        data["glyphs/om.bin"] = b"\0" * (build.ENTRY_CAP + 1)
        self.refused(lambda t: self.replace(t, data=data), "data/glyphs/om.bin is over")

    def test_package_too_big_for_the_s3(self):
        files = {"glyphs/g%d.bin" % i: bytes([i]) * build.ENTRY_CAP for i in range(5)}
        files["pack.json"] = json.dumps({"files": {path: hashlib.sha256(body).hexdigest()
                                                   for path, body in files.items()}}).encode()
        self.refused(lambda t: self.replace(t, data=files), "over the s3's 2 MB")
        # a p4-only app may take 8 MB
        tree = Tree(self)
        self.replace(tree, manifest(boards=["p4"]), files)
        out = tree.build()
        self.assertGreater(os.path.getsize(os.path.join(out, "prayer-1.0.0.mooboard")), build.BOARD_CAP["s3"])

    def test_more_apps_than_a_board_reads(self):   # u570
        with unittest.mock.patch.object(build, "APPS_MAX", 0):
            self.refused(lambda t: None, "1 apps, over the 0 a board reads")

    def test_too_many_entries(self):
        data = {"g/%d.bin" % i: b"" for i in range(build.MAX_ENTRIES - 1)}
        self.refused(lambda t: self.replace(t, data=data), "more than 200 entries")

    def test_prayer_pack_sha256(self):
        data = pack_files()
        data["glyphs/om.bin"] = b"changed"
        self.refused(lambda t: self.replace(t, data=data), "glyphs/om.bin does not match pack.json")

    def test_prayer_pack_lists_every_file(self):
        data = dict(pack_files(), **{"aartis/extra.json": b"{}"})
        self.refused(lambda t: self.replace(t, data=data), "aartis/extra.json is not in pack.json")
        data = pack_files()
        del data["glyphs/om.bin"]
        self.refused(lambda t: self.replace(t, data=data), "glyphs/om.bin is missing")

    def test_settings_apps_carry_no_data(self):
        countdowns = manifest(id="countdowns", name="Countdowns", uses="countdown",
                              description="Days until the dates you care about.")
        self.refused(lambda t: self.replace(t, countdowns, {"items.json": b"[]"}, folder="Countdowns"),
                     "Lifestyle/Countdowns: a countdown app carries no data/")
        sketch = manifest(id="sketch", name="Sketch", uses="sketch", description="Draw on your phone.")
        self.refused(lambda t: self.replace(t, sketch, {"art/one.bin": b"x"}, folder="Sketch"),
                     "Lifestyle/Sketch: a sketch app carries no data/")

    def test_live_renders_carry_no_data(self):
        for uses, name in (("life", "Game of Life"), ("plasma", "Plasma"), ("starfield", "Starfield"),
                           ("fireplace", "Fireplace")):
            live = manifest(id=uses, name=name, uses=uses, description="A live render.")
            self.refused(lambda t: self.replace(t, live, {"seed.json": b"{}"}, folder=name),
                         "Lifestyle/%s: a %s app carries no data/" % (name, uses))

    def test_settings_apps_are_their_manifest_and_icon(self):
        tree = Tree(self)
        tree.app("Lifestyle", "Countdowns", manifest(id="countdowns", name="Countdowns", uses="countdown",
                                                     description="Days until the dates you care about."), {})
        out = tree.build()
        names = zipfile.ZipFile(os.path.join(out, "countdowns-1.0.0.mooboard")).namelist()
        self.assertEqual(names, ["mooboard.json", "icon.png"])
        index = json.loads(read(os.path.join(out, "index.json")))
        self.assertEqual([(a["id"], a["uses"]) for a in index["apps"]], [("countdowns", "countdown"), ("prayer", "prayer")])

    def test_two_apps_with_one_id(self):
        def edit(tree):
            tree.app("Games", "Prayer", manifest(category="Games"), pack_files())
        self.refused(edit, "two apps have the id prayer")


def scoreboard(**changes):
    """a catalog tool app with settings and controls u517 + written in an order the board does not keep"""
    out = manifest(id="scoreboard", name="Scoreboard", uses="scoreboard", category="Tools", minFirmware="0.3.1",
                   description="Two scores you keep from your phone.")
    out["settings"] = [{"type": "text", "key": "left", "label": "Left name", "max": 8, "default": "Home"},
                       {"key": "right", "type": "text", "label": "Right name", "default": "Guest", "max": 8},
                       {"key": "left_color", "type": "color", "label": "Left color", "default": "#3C9DFF"}]
    out["controls"] = [{"label": "{left}", "key": "left", "type": "stepper", "max": 999, "min": 0},
                       {"key": "right", "type": "stepper", "label": "{right}", "min": 0, "max": 999},
                       {"key": "reset", "type": "button", "label": "Reset"}]
    out.update(changes)
    return {key: value for key, value in out.items() if value is not None}


class Catalog(unittest.TestCase):
    """the catalog apps u517: settings and controls checked as the board reads them and held to the renderers' key
    table, laid out in the board's key order, and word and quotes' list c2910 c2911 c2914"""

    def tree(self, man, data=None, category="Tools", folder="Scoreboard"):
        tree = Tree(self)
        tree.app(category, folder, man, data or {})
        return tree

    def refused(self, man, words, data=None, category="Tools", folder="Scoreboard"):
        tree = self.tree(man, data, category, folder)
        with self.assertRaises(build.Refused) as caught:
            tree.build()
        self.assertIn(words, str(caught.exception))

    def test_a_tool_app_builds_in_the_boards_key_order(self):
        out = self.tree(scoreboard()).build()
        body = zipfile.ZipFile(os.path.join(out, "scoreboard-1.0.0.mooboard")).read("mooboard.json").decode()
        man = json.loads(body)
        self.assertEqual(list(man)[-2:], ["settings", "controls"])
        self.assertEqual(list(man["settings"][0]), ["key", "type", "label", "default", "max"])
        self.assertEqual(list(man["controls"][0]), ["key", "type", "label", "min", "max"])
        self.assertEqual(body, json.dumps(man, ensure_ascii=False, indent=2) + "\n")
        row = [a for a in json.loads(read(os.path.join(out, "index.json")))["apps"] if a["id"] == "scoreboard"][0]
        self.assertNotIn("settings", row)   # the index stays the catalog's rows
        self.assertEqual(row["uses"], "scoreboard")

    def test_every_catalog_renderer_is_known(self):
        # both waves u517 u532 and the ai apps u574 + a card takes its turn a hold holds the panel and ok to wake does both
        # e6
        self.assertEqual(len(build.CATALOG_USES), 55)   # + Daily Bits
        self.assertEqual(list(build.RENDERER_KEYS), list(build.CATALOG_USES))
        self.assertEqual(build.USES[7:], build.CATALOG_USES)
        kinds = {uses: row["kind"] for uses, row in build.RENDERER_KEYS.items()}
        self.assertEqual(sorted(u for u, k in kinds.items() if k == "hold"),
                         ["chessclock", "dice", "intervals", "pomodoro", "scoreboard", "tally", "timer", "wheel"])
        self.assertEqual([u for u, k in kinds.items() if k == "night"], ["oktowake"])
        self.assertEqual(set(kinds.values()), {"card", "hold", "night"})

    def test_keys_the_renderer_does_not_take(self):
        self.refused(scoreboard(controls=[{"key": "undo", "type": "button", "label": "Undo"}]),
                     "scoreboard takes no button control undo")
        self.refused(scoreboard(controls=[{"key": "reset", "type": "readout", "label": "Reset"}]),
                     "scoreboard takes no readout control reset")
        self.refused(scoreboard(settings=[{"key": "tint", "type": "color", "label": "Tint", "default": "#FFFFFF"}],
                                controls=[]), "scoreboard takes no color setting tint")
        self.refused(scoreboard(settings=[{"key": "left", "type": "text", "label": "Left", "default": "Home",
                                           "max": 9}], controls=[]), "setting left is 8 characters at most")
        pong = manifest(id="pong-clock", name="Pong Clock", uses="pong", category="Games",
                        minFirmware=build.DIFFICULTY_FIRMWARE,
                        description="Two paddles play, and the score is the time.",
                        settings=[{"key": "difficulty", "type": "choice", "label": "Difficulty", "default": "Easy",
                                   "options": ["Easy", "Hard"]}])
        self.refused(pong, "setting difficulty needs 3 options", category="Games", folder="Pong Clock")
        habits = manifest(id="habit-streaks", name="Habit Streaks", uses="habits", minFirmware="0.3.1",
                          description="Tap a habit on your phone and watch the streak grow.",
                          controls=[{"key": "habits", "type": "list", "label": "Habits", "max": 7, "chars": 12,
                                     "add": "Add habit"}])
        self.refused(habits, "list habits is 6 items at most", category="Lifestyle", folder="Habit Streaks")
        # a renderer from before the catalog takes none
        self.refused(manifest(id="countdowns", name="Countdowns", uses="countdown", description="Days.",
                              settings=[]), "a countdown app takes no settings or controls",
                     category="Lifestyle", folder="Countdowns")

    def test_controls_out_of_their_rules(self):
        presets = [{"key": "start", "type": "button", "label": "Go", "arg": i} for i in range(17)]
        timer = manifest(id="timer", name="Timer", uses="timer", minFirmware="0.3.1", category="Tools",
                         description="A countdown or a stopwatch you run from your phone.")
        self.refused(dict(timer, controls=presets), "controls must be a list of at most 16", folder="Timer")
        self.tree(dict(timer, controls=presets[:16]), folder="Timer").build()
        self.refused(scoreboard(controls=[{"key": "reset", "type": "button", "label": "R" * 25}]),
                     "label must be 1 to 24 characters")
        # a format character the board's label rule refuses
        self.refused(scoreboard(controls=[{"key": "reset", "type": "button", "label": "Re\u200bset"}]),
                     "label must be 1 to 24 characters")
        self.refused(scoreboard(controls=[{"key": "left", "type": "stepper", "label": "{left_color}", "min": 0,
                                           "max": 9}]), "a {word} in its label must be a text setting")
        self.refused(scoreboard(controls=[{"key": "left", "type": "stepper", "label": "Left", "min": 5, "max": 5}]),
                     "min and max must be whole numbers with min under max")
        self.refused(scoreboard(controls=[{"key": "reset", "type": "button", "label": "Reset", "min": 0}]),
                     "with only its own fields")
        self.refused(scoreboard(controls=[{"key": "reset", "type": "button", "label": "Reset"},
                                          {"key": "reset", "type": "button", "label": "Again"}]), "is there twice")
        self.refused(dict(timer, controls=[{"key": "start", "type": "button", "label": "Go", "arg": 86401}]),
                     "arg must be 0 to 86400", folder="Timer")

    def test_a_catalog_app_needs_the_firmware_that_reads_it(self):
        # the firmware with the renderers is 0.3.1 u534
        self.refused(scoreboard(minFirmware="0.3.0"), "a scoreboard app needs minFirmware 0.3.1 or later")
        self.refused(scoreboard(minFirmware=None), "needs minFirmware 0.3.1")
        self.tree(scoreboard(minFirmware="0.3.1")).build()

    def test_an_ai_app_needs_the_firmware_that_draws_it(self):   # u574 c3247
        face = manifest(id="ai-clock-builder", name="AI Clock Builder", uses="aiface", category="AI",
                        minFirmware="0.3.1", description="A clock face from your own words.")
        face["settings"] = [{"key": "describe", "type": "text", "label": "Describe your clock", "max": 32,
                             "default": "A calm starry night"}]
        self.refused(face, "aiface app needs minFirmware 0.3.2 or later", category="AI", folder="AI Clock Builder")
        face["minFirmware"] = "0.3.2"
        self.tree(face, category="AI", folder="AI Clock Builder").build()

    def test_the_christmas_ambiance_needs_the_firmware_that_draws_it(self):   # u805
        man = manifest(id="christmas-ambiance", name="Christmas", uses="christmas", category="Ambiance",
                       minFirmware="0.4.3", description="A snowy village and Santa's sleigh across the night sky.")
        man["settings"] = [{"key": "scene", "type": "choice", "label": "Scene", "default": "Village",
                            "options": ["Village", "Sleigh"]}]
        self.refused(man, "christmas app needs minFirmware 0.4.4 or later", category="Ambiance", folder="Christmas")
        man["minFirmware"] = "0.4.4"
        man["settings"][0]["options"] = ["Village", "Sleigh", "Pines"]
        self.refused(man, "setting scene needs 2 options", category="Ambiance", folder="Christmas")
        man["settings"][0]["options"] = ["Village", "Sleigh"]
        self.tree(man, category="Ambiance", folder="Christmas").build()
        self.assertEqual(build.USES_FIRMWARE["christmas"], (0, 4, 4))

    def test_settings_out_of_their_rules(self):
        self.refused(scoreboard(settings=[{"key": "left", "type": "text", "label": "Left", "default": "Home"}],
                                controls=[]), "max must be 1 to 32")
        self.refused(scoreboard(settings=[{"key": "left_color", "type": "color", "label": "Left",
                                           "default": "blue"}], controls=[]), "default must be a color")

    def test_word_and_quotes_carry_their_list(self):
        word = manifest(id="word-of-the-day", name="Word of the Day", uses="word", minFirmware="0.3.1",
                        description="A new word and what it means, every day.")
        good = {"list.json": json.dumps({"format": 1, "items": [["petrichor", "noun", "the smell of rain"]]}).encode()}
        out = self.tree(word, good, "Lifestyle", "Word of the Day").build()
        names = zipfile.ZipFile(os.path.join(out, "word-of-the-day-1.0.0.mooboard")).namelist()
        self.assertEqual(names, ["mooboard.json", "icon.png", "data/list.json"])
        self.refused(word, "its data/ is list.json alone", {"words.json": good["list.json"]}, "Lifestyle",
                     "Word of the Day")
        self.refused(word, "its data/ is list.json alone", {}, "Lifestyle", "Word of the Day")
        self.refused(word, "must be format 1", {"list.json": b'{"items": [["a"]]}'}, "Lifestyle", "Word of the Day")
        self.refused(word, "needs items", {"list.json": b'{"format": 1, "items": [[1]]}'}, "Lifestyle",
                     "Word of the Day")
        big = {"list.json": json.dumps({"format": 1, "items": [["x" * 100]] * 700}).encode()}
        self.refused(word, "over 64 KB", big, "Lifestyle", "Word of the Day")
        self.refused(scoreboard(), "a scoreboard app carries no data/", {"seed.json": b"{}"})

    def word_list(self, items):
        return {"list.json": json.dumps({"format": 1, "items": items}).encode()}

    def test_the_words_are_checked(self):
        # u517 c2948 + a word of 12 letters at most, one of four kinds, a meaning of 44 characters, each once
        word = manifest(id="word-of-the-day", name="Word of the Day", uses="word", minFirmware="0.3.1",
                        description="A new word and what it means, every day.")
        good = [["petrichor", "noun", "the smell of rain on dry ground"], ["jaunt", "noun", "a short trip for fun"]]
        self.tree(word, self.word_list(good), "Lifestyle", "Word of the Day").build()
        for items, words in (([["petrichor", "noun"]], "is word, kind, and meaning"),
                             ([["serendipitous", "adjective", "found by luck"]], "word is 1 to 12 characters"),
                             ([["jaunt", "pronoun", "a short trip"]], "kind is noun, verb, adjective, or adverb"),
                             ([["jaunt", "noun", "x" * 45]], "meaning is 1 to 44 characters"),
                             ([["jaunt", "noun", "a trip"], ["Jaunt", "noun", "a walk"]], "jaunt is in the list twice"),
                             ([["jaunt", "noun", "a short trip \u2014 for fun"]], "has an em dash"),
                             ([["jaunt", "noun", "a short\ttrip"]], "has a character the board cannot draw")):
            with self.subTest(words=words):
                self.refused(word, words, self.word_list(items), "Lifestyle", "Word of the Day")

    def test_the_quotes_are_checked_and_carry_text_and_who(self):
        # u517 c2948 + public domain by its year, text of 72 characters and who of 24, each once + the package keeps
        # the text and who the board shows and the repo keeps the work and year that show it is free to use
        quotes = manifest(id="quotes", name="Quotes", uses="quotes", minFirmware="0.3.1",
                          description="A new quote every hour.")
        good = [["Confine thyself to the present.", "Marcus Aurelius", "Meditations", 180],
                ["A friend in need is a friend indeed.", "Proverb", "Traditional", 0]]
        out = self.tree(quotes, self.word_list(good), "Lifestyle", "Quotes").build()
        body = zipfile.ZipFile(os.path.join(out, "quotes-1.0.0.mooboard")).read("data/list.json")
        self.assertEqual(json.loads(body), {"format": 1, "items": [["Confine thyself to the present.",
                                                                    "Marcus Aurelius"],
                                                                   ["A friend in need is a friend indeed.",
                                                                    "Proverb"]]})
        for items, words in (([["Know thyself.", "Proverb", "Traditional"]], "is text, who, work, and year"),
                             ([["x" * 73, "Proverb", "Traditional", 0]], "text is 1 to 72 characters"),
                             ([["Know thyself.", "x" * 25, "Traditional", 0]], "who is 1 to 24 characters"),
                             ([["Know thyself.", "Proverb", "", 0]], "work is 1 to 64 characters"),
                             ([["Know thyself.", "Proverb", "Traditional", "0"]], "year is a whole number"),
                             ([["Know thyself.", "Proverb", "Traditional", True]], "year is a whole number"),
                             ([["Know thyself.", "Someone", "A Book", 1931]], "published after 1930"),
                             ([["Know thyself.", "Proverb", "Traditional", 0], ["Know thyself.", "Thales", "Sayings",
                                                                             -600]], "is in the list twice"),
                             ([["Know \u2014 thyself.", "Proverb", "Traditional", 0]], "has an em dash")):
            with self.subTest(words=words):
                self.refused(quotes, words, self.word_list(items), "Lifestyle", "Quotes")

    def test_facts_and_jokes_carry_their_list_too(self):
        # u532 e7 + their own checks of the words are the second lifestyle batch's
        for app_id, name, uses, folder in (("fun-facts", "Fun Facts", "facts", "Fun Facts"),
                                           ("joke-of-the-day", "Joke of the Day", "jokes", "Joke of the Day")):
            with self.subTest(uses=uses):
                man = manifest(id=app_id, name=name, uses=uses, minFirmware="0.3.1", description="One a day.")
                good = {"list.json": json.dumps({"format": 1, "items": [["a", "b"]]}).encode()}
                out = self.tree(man, good, "Lifestyle", folder).build()
                names = zipfile.ZipFile(os.path.join(out, "%s-1.0.0.mooboard" % app_id)).namelist()
                self.assertEqual(names, ["mooboard.json", "icon.png", "data/list.json"])
                self.refused(man, "its data/ is list.json alone", {}, "Lifestyle", folder)

    def facts_man(self):
        return manifest(id="fun-facts", name="Fun Facts", uses="facts", minFirmware="0.3.1",
                        description="A new fun fact every hour.")

    def jokes_man(self):
        return manifest(id="joke-of-the-day", name="Joke of the Day", uses="jokes", minFirmware="0.3.1",
                        description="A new joke every day, punchline included.")

    @staticmethod
    def listed(items):
        return {"list.json": json.dumps({"format": 1, "items": items}).encode()}

    def test_a_facts_source_stays_in_the_repo(self):
        # u532 e7 c3135 + the board gets the fact alone
        items = [["An octopus has three hearts.", "https://en.wikipedia.org/wiki/Octopus"],
                 ["Zero is an even number.", "https://en.wikipedia.org/wiki/Parity_of_zero"]]
        out = self.tree(self.facts_man(), self.listed(items), "Lifestyle", "Fun Facts").build()
        package = zipfile.ZipFile(os.path.join(out, "fun-facts-1.0.0.mooboard"))
        body = package.read("data/list.json").decode()
        self.assertEqual(json.loads(body), {"format": 1, "items": [["An octopus has three hearts."],
                                                                    ["Zero is an even number."]]})
        self.assertNotIn("wikipedia", body)
        # the same folder builds the same bytes
        again = self.tree(self.facts_man(), self.listed(items), "Lifestyle", "Fun Facts").build()
        self.assertEqual(read(os.path.join(out, "fun-facts-1.0.0.mooboard")),
                         read(os.path.join(again, "fun-facts-1.0.0.mooboard")))

    def test_facts_out_of_their_rules(self):
        man, src = self.facts_man(), "https://example.org/a"
        bad = {"must be [fact, source]": [["A fact."]],
               "the fact must be 1 to 96 characters on one line": [["x" * 97, src]],
               "needs its source": [["A fact.", " "]],
               "repeats a fact": [["A fact.", src], ["A fact.", src + "b"]]}
        for words, items in bad.items():
            with self.subTest(words=words):
                self.refused(man, words, self.listed(items), "Lifestyle", "Fun Facts")
        self.refused(man, "the fact must be 1 to 96", self.listed([["Two\nlines.", src]]), "Lifestyle", "Fun Facts")
        self.tree(man, self.listed([["x" * 96, src]]), "Lifestyle", "Fun Facts").build()

    def test_jokes_out_of_their_rules(self):
        man = self.jokes_man()
        bad = {"must be [setup, punchline]": [["Why?", "Because.", "Extra."]],
               "the setup must be 1 to 60 characters on one line": [["x" * 61, "Because."]],
               "the punchline must be 1 to 60 characters on one line": [["Why?", ""]],
               "repeats a joke": [["Why?", "Because."], ["Why?", "Because."]]}
        for words, items in bad.items():
            with self.subTest(words=words):
                self.refused(man, words, self.listed(items), "Lifestyle", "Joke of the Day")
        out = self.tree(man, self.listed([["x" * 60, "y" * 60], ["Why?", "Because."]]), "Lifestyle",
                        "Joke of the Day").build()
        body = zipfile.ZipFile(os.path.join(out, "joke-of-the-day-1.0.0.mooboard")).read("data/list.json")
        self.assertEqual(json.loads(body)["items"][1], ["Why?", "Because."])

    def test_the_second_waves_keys(self):
        cycles = manifest(id="light-cycles", name="Light Cycles", uses="cycles", category="Games",
                          minFirmware="0.3.1", description="Light trails race to box each other in.",
                          settings=[{"key": "riders", "type": "choice", "label": "Riders", "default": "Four",
                                     "options": ["Two", "Three", "Four"]}])
        self.tree(cycles, category="Games", folder="Light Cycles").build()
        wake = manifest(id="ok-to-wake", name="OK to Wake", uses="oktowake", category="Lifestyle",
                        minFirmware="0.3.1", description="A sleep light.",
                        settings=[{"key": "clock", "type": "toggle", "label": "Show clock", "default": False}])
        self.tree(wake, category="Lifestyle", folder="OK to Wake").build()
        wheel = manifest(id="spin-the-wheel", name="Spin the Wheel", uses="wheel", category="Tools",
                         minFirmware="0.3.1", description="Can't decide? Spin the wheel.",
                         controls=[{"key": "items", "type": "list", "label": "Choices", "max": 9, "chars": 14,
                                    "add": "Add choice"}])
        self.refused(wheel, "max must be 1 to 8", category="Tools", folder="Spin the Wheel")
        wheel["controls"][0]["max"] = 8
        self.tree(wheel, category="Tools", folder="Spin the Wheel").build()
        chores = manifest(id="chore-chart", name="Chore Chart", uses="chores", category="Lifestyle",
                          minFirmware="0.3.1", description="Whose turn it is.",
                          settings=[{"key": "people", "type": "text", "label": "People", "default": "Ana, Ben",
                                     "max": 32}])
        self.tree(chores, category="Lifestyle", folder="Chore Chart").build()
        # the spec's hyphenated keys are not the board's c2911
        self.refused(dict(wake, uses="ok-to-wake"), "uses must be one of", category="Lifestyle", folder="OK to Wake")


def openssl(*args, data=None):
    return subprocess.run(["openssl"] + list(args), input=data, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          check=True).stdout


class Signature(unittest.TestCase):
    def setUp(self):
        self.tree = Tree(self)
        self.key = os.path.join(self.tree.root, "throwaway.pem")
        with open(self.key, "wb") as f:
            f.write(openssl("ecparam", "-name", "prime256v1", "-genkey", "-noout"))
        self.public = os.path.join(self.tree.root, "throwaway.pub")
        with open(self.public, "wb") as f:
            f.write(openssl("ec", "-in", self.key, "-pubout"))

    def verifies(self, index, sig):
        der = os.path.join(self.tree.root, "sig.der")
        with open(der, "wb") as f:
            f.write(sig)
        result = subprocess.run(["openssl", "dgst", "-sha256", "-verify", self.public, "-signature", der],
                                input=index, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        return result.returncode == 0

    def test_index_sig_is_base64_der_over_the_index_bytes(self):
        out = self.tree.build(key=self.key)
        index, text = read(os.path.join(out, "index.json")), read(os.path.join(out, "index.sig"))
        # strict base64 with no whitespace as pw_ota decodeBase64 takes it
        self.assertRegex(text.decode("ascii"), r"\A[A-Za-z0-9+/]+={0,2}\Z")
        sig = base64.b64decode(text, validate=True)
        self.assertEqual(sig[0], 0x30)
        self.assertTrue(self.verifies(index, sig))
        self.assertFalse(self.verifies(index[:-2] + bytes([index[-2] ^ 1]) + index[-1:], sig))

    def test_wrong_key_fails(self):
        out = self.tree.build(key=self.key)
        with open(self.public, "wb") as f:
            f.write(openssl("ec", "-pubout", data=openssl("ecparam", "-name", "prime256v1", "-genkey", "-noout")))
        sig = base64.b64decode(read(os.path.join(out, "index.sig")))
        self.assertFalse(self.verifies(read(os.path.join(out, "index.json")), sig))

    def test_not_a_p256_key_is_refused(self):
        other = os.path.join(self.tree.root, "other.pem")
        with open(other, "wb") as f:
            f.write(openssl("ecparam", "-name", "secp384r1", "-genkey", "-noout"))
        with self.assertRaises(build.Refused):
            self.tree.build(key=other)


def word_guess(**changes):
    # no settings, so the legacy index lists it
    out = dict(manifest(id="word-guess", name="Word Guess", uses="wordguess", category="Games", minFirmware="0.4.0",
                        description="Find the five-letter word."))
    out.update(changes)
    return {key: value for key, value in out.items() if value is not None}


def packed(word):
    value = 0
    for ch in word:
        value = value * 26 + ord(ch) - ord("a")
    return value.to_bytes(3, "big")


class Words(unittest.TestCase):
    """u644 c3587 + Word Guess's guess list is kept beside its package on the catalog's release and never in a package
    or the firmware + its row in the index names it with its size and sha256 + three bytes a word"""

    def tree(self, words, man=None):
        tree = Tree(self)
        tree.app("Games", "Word Guess", man or word_guess(), {})
        if words is not None:
            tree.write("Games/Word Guess/words.txt", words)
        return tree

    def refused(self, words, said, man=None):
        with self.assertRaises(build.Refused) as caught:
            self.tree(words, man).build()
        self.assertIn(said, str(caught.exception))

    def test_the_list_goes_beside_the_package_and_its_row_names_it(self):
        out = self.tree("cramp\ncrane\nzebra\n").build()
        body = read(os.path.join(out, "word-guess-1.0.0.words"))
        self.assertEqual(body, packed("cramp") + packed("crane") + packed("zebra"))
        row = [a for a in json.loads(read(os.path.join(out, "index.json")))["apps"] if a["id"] == "word-guess"][0]
        self.assertEqual(row["words"], {"file": "word-guess-1.0.0.words", "size": 9,
                                        "sha256": hashlib.sha256(body).hexdigest()})
        self.assertEqual(list(row)[-1], "words")
        # the package carries no list + the board fetches it
        names = zipfile.ZipFile(os.path.join(out, row["file"])).namelist()
        self.assertEqual(names, ["mooboard.json", "icon.png"])

    def test_an_app_without_a_list_has_no_words_and_an_old_list_goes(self):
        tree = self.tree("crane\n")
        out = tree.build()
        os.remove(os.path.join(tree.root, "Games/Word Guess/words.txt"))
        tree.build()
        self.assertFalse(os.path.exists(os.path.join(out, "word-guess-1.0.0.words")))
        row = [a for a in json.loads(read(os.path.join(out, "index.json")))["apps"] if a["id"] == "word-guess"][0]
        self.assertNotIn("words", row)

    def test_a_list_is_lowercase_five_letter_words_a_to_z_once_each(self):
        self.refused("", "words.txt holds no words")
        self.refused("crane", "words.txt line 1 does not end")
        self.refused("Crane\n", "words.txt line 1 is not five letters a to z")
        self.refused("cranes\n", "words.txt line 1 is not five letters a to z")
        self.refused("crane\r\n", "words.txt line 1 is not five letters a to z")
        self.refused("zebra\ncrane\n", "words.txt line 2 is not after the line before")
        self.refused("crane\ncrane\n", "words.txt line 2 is not after the line before")
        self.refused("".join("%s\n" % w for w in self.words(16385)), "more than 16384 words")
        self.tree("".join("%s\n" % w for w in self.words(16384))).build()

    def test_only_word_guess_takes_a_list(self):
        tree = Tree(self)
        tree.write("Lifestyle/Prayer/words.txt", "crane\n")
        with self.assertRaises(build.Refused) as caught:
            tree.build()
        self.assertIn("Lifestyle/Prayer/words.txt is not part of a prayer app", str(caught.exception))

    @staticmethod
    def words(count):
        out = []
        for n in range(count):
            word = ""
            for _ in range(5):
                word = chr(ord("a") + n % 26) + word
                n //= 26
            out.append(word)
        return out


class TheRepo(unittest.TestCase):
    def test_word_guess_takes_websters_1934_list(self):
        # u644 + the 8,506 five-letter words of Webster's Second International (public domain) as macOS ships them
        out = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, out)
        build.build(REPO, out, generated=GENERATED)
        # index2's rows + a game with lights leaves the legacy index u757
        rows = {a["id"]: a for a in json.loads(read(os.path.join(out, "index2.json")))["apps"]}
        row = rows["word-guess"]
        self.assertGreaterEqual(build.order(row["minFirmware"]), build.order("0.4.0"))
        body = read(os.path.join(out, row["words"]["file"]))
        self.assertEqual(len(body), 8506 * 3)
        self.assertEqual(row["words"]["size"], len(body))
        self.assertEqual(body[:3], packed("aalii"))
        self.assertIn(packed("cramp"), [body[i:i + 3] for i in range(0, len(body), 3)])
        for app_id in ("minesweeper", "missile-defense"):
            self.assertGreaterEqual(build.order(rows[app_id]["minFirmware"]), build.order("0.4.0"))

    def test_this_repo_builds_and_fits_the_s3(self):
        out = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, out)
        notes = []
        build.build(REPO, out, generated=GENERATED, say=notes.append)
        index = json.loads(read(os.path.join(out, "index.json")))
        # only DOOM skips, and only without its WAD chunks, which never go in git
        skipped = [n for n in notes if n.startswith("skipped ")]
        self.assertTrue(all(n.startswith("skipped Games/DOOM: ") for n in skipped), skipped)
        # every app folder in the repo in categories.txt's order and a to z by folder + read from the folders so a branch
        # that adds an app adds nothing here + index.json only what older boards run
        want, want2 = [], []
        for category in build.CATEGORIES:
            top = os.path.join(REPO, category)
            for folder in sorted(f for f in os.listdir(top) if not f.startswith(".")) if os.path.isdir(top) else []:
                path = os.path.join(top, folder, "mooboard.json")
                if os.path.isfile(path):
                    man = json.loads(read(path))
                    # a format 3 app runs its own Lua and the index calls that lua54 + a format 4 app is native1 code
                    man.setdefault("uses", "native1" if man.get("format") == 4 else "lua54")
                    if "part" in man:   # a native part of a built-in app is in index2's parts, never its apps
                        continue
                    if skipped and man["uses"] == "doom":
                        continue
                    want2.append((man["id"], man["name"], category, man["uses"]))
                    if build.in_legacy_index(man):
                        want.append(want2[-1])
        got = [(a["id"], a["name"], a["category"], a["uses"]) for a in index["apps"]]
        self.assertEqual(got, want)
        index2 = json.loads(read(os.path.join(out, "index2.json")))
        self.assertEqual([(a["id"], a["name"], a["category"], a["uses"]) for a in index2["apps"]], want2)
        self.assertTrue(all(a["size"] <= build.BOARD_CAP[b] for a in index2["apps"] for b in a["boards"]))
        # the store's own first apps stay in it
        for row in (("prayer", "Pooja", "Lifestyle", "prayer"), ("fireplace", "Fireplace", "Ambiance", "fireplace"),
                    ("plasma", "Plasma", "Ambiance", "plasma"), ("starfield", "Starfield", "Ambiance", "starfield"),
                    ("life", "Game of Life", "Games", "life"), ("countdowns", "Countdowns", "Tools", "countdown"),
                    ("sketch", "Pixel Sketch", "Tools", "sketch")):
            self.assertIn(row, got)
        self.assertTrue(all(a["size"] <= build.BOARD_CAP["s3"] for a in index["apps"]))
        prayer = [a for a in index["apps"] if a["id"] == "prayer"][0]
        names = zipfile.ZipFile(os.path.join(out, prayer["file"])).namelist()
        self.assertTrue(all(n.endswith((".json", ".bin", ".png")) for n in names))
        # the prayer calendar face reads these two + without them it shows only the time and date
        self.assertIn("data/calendar.json", names)
        self.assertIn("data/glyphs/calendar.bin", names)



class ApiLevel(unittest.TestCase):
    """u931 c8920 + an app names its app api level ("api") and the parts it can't work without ("requires"), and the
    builder writes its minFirmware, the bare first firmware of that level in levels.json, so boards from before the
    seam stop at the row + no api lands in a catalog until a public firmware carries the seam (--seam-public, 7e)"""

    def tree(self, **changes):
        tree = Tree(self)
        tree.app("Lifestyle", "Prayer", manifest(**changes), pack_files())
        return tree

    def apps(self, out, name):
        return {a["id"]: a for a in json.loads(read(os.path.join(out, name)))["apps"]}

    def test_the_levels_are_the_firmwares(self):
        self.assertEqual(build.LEVEL_FIRMWARE[8], "0.4.5")
        self.assertEqual(build.LEVEL_FIRMWARE[1], "0.3.0")
        self.assertEqual(build.CAPS, ("speaker", "card", "buttons", "wheel", "light-sensor", "gaming"))

    def test_a_level_writes_the_minimum_and_the_rows(self):
        out = self.tree(minFirmware=None, api=8, requires=["speaker"]).build(seam_public=True)
        row = self.apps(out, "index2.json")["prayer"]
        self.assertEqual((row["minFirmware"], row["api"], row["requires"]), ("0.4.5", 8, ["speaker"]))
        packaged = zipfile.ZipFile(os.path.join(out, row["file"])).read("mooboard.json").decode()
        self.assertEqual(json.loads(packaged)["api"], 8)
        # after minFirmware in the board's order (Manifest.cpp)
        self.assertLess(packaged.index('"minFirmware"'), packaged.index('"api"'))
        self.assertLess(packaged.index('"api"'), packaged.index('"requires"'))
        self.assertLess(packaged.index('"requires"'), packaged.index('"boards"'))
        self.assertNotIn("prayer", self.apps(out, "index.json"))

    def test_an_app_without_a_level_builds_the_same_bytes(self):
        out = self.tree().build()
        row = self.apps(out, "index2.json")["prayer"]
        self.assertNotIn("api", row)
        self.assertNotIn("requires", row)
        self.assertEqual(row["minFirmware"], "0.3.0")

    def test_no_level_reaches_a_catalog_before_the_seam_is_public(self):
        with self.assertRaises(build.Refused) as caught:
            self.tree(minFirmware=None, api=8).build()
        self.assertIn("--seam-public", str(caught.exception))

    def test_each_rule(self):
        for changes, word in (({"api": 8}, "leave minFirmware out"), ({"minFirmware": None, "api": 0}, "api must be"),
                              ({"minFirmware": None, "api": max(build.LEVEL_FIRMWARE) + 1}, "api must be"),
                              ({"minFirmware": None, "api": "8"}, "api must be"),
                              ({"minFirmware": None, "api": 8, "requires": []}, "requires must be"),
                              ({"minFirmware": None, "api": 8, "requires": ["gaming", "gaming"]}, "requires must be"),
                              ({"minFirmware": None, "api": 8, "requires": ["edge-light"]}, "requires must be"),
                              ({"requires": ["gaming"]}, "requires needs api")):
            with self.assertRaises(build.Refused, msg=str(changes)) as caught:
                self.tree(**changes).build(seam_public=True)
            self.assertIn(word, str(caught.exception), changes)


class Floor(unittest.TestCase):
    """--floor at a public release + an internal build's minimum under it asks for the release in the package and both
    indexes, so a store published with 0.4.0-alpha never asks for a .N build no one outside has (the owner, 2026-10-29)"""

    def tree(self, least):
        tree = Tree(self)
        tree.app("Lifestyle", "Prayer", manifest(minFirmware=least), pack_files())
        return tree

    def apps(self, out, name):
        return {a["id"]: a for a in json.loads(read(os.path.join(out, name)))["apps"]}

    def packaged(self, out, row):
        return json.loads(zipfile.ZipFile(os.path.join(out, row["file"])).read("mooboard.json"))

    def test_the_order_is_pw_otas(self):
        ranked = ["0.3.2", "0.4.0-alpha.1", "0.4.0-alpha.4", "0.4.0-alpha", "0.4.0-beta.2", "0.4.0-beta", "0.4.0",
                  "0.4.1-alpha.1"]
        self.assertEqual(sorted(ranked, key=build.order), ranked)

    def test_the_owners_examples(self):
        for least, want in (("0.4.0-alpha.4", "0.4.0-alpha"), ("0.4.0-alpha.3", "0.4.0-alpha"), ("0.3.2", "0.3.2"),
                            ("0.4.0", "0.4.0"), ("0.4.0-alpha", "0.4.0-alpha"), ("0.3.2-beta", "0.3.2-beta"),
                            ("0.4.0-beta.1", "0.4.0-beta.1"), ("0.4.1-alpha.1", "0.4.1-alpha.1")):
            self.assertEqual(build.raised(least, "0.4.0-alpha"), want, least)
        self.assertEqual(build.raised("0.4.0-beta.1", "0.4.0"), "0.4.0")
        self.assertEqual(build.raised("0.4.0-alpha.4", None), "0.4.0-alpha.4")

    def test_a_raised_app_carries_the_floor_in_its_package_and_rows(self):
        tree = self.tree("0.4.0-alpha.4")
        plain = tree.build()
        before = self.apps(plain, "index2.json")["prayer"]
        before_bytes = read(os.path.join(plain, before["file"]))
        notes = []
        out = tree.build(floor="0.4.0-alpha", say=notes.append)
        row = self.apps(out, "index2.json")["prayer"]
        self.assertEqual(row["minFirmware"], "0.4.0-alpha")
        self.assertEqual(self.packaged(out, row)["minFirmware"], "0.4.0-alpha")   # Package.cpp holds the two equal
        # the same version and file + new bytes, which a board with it installed never takes for an update
        self.assertEqual((row["version"], row["file"]), (before["version"], before["file"]))
        self.assertNotEqual(row["sha256"], before["sha256"])
        self.assertEqual(row["sha256"], hashlib.sha256(read(os.path.join(out, row["file"]))).hexdigest())
        self.assertNotEqual(before_bytes, read(os.path.join(out, row["file"])))
        self.assertIn("floor: Prayer 1.0.0 from 0.4.0-alpha.4 to 0.4.0-alpha", notes)
        # 0.4.0-alpha is a pre-release, so the legacy index still leaves it out
        self.assertNotIn("prayer", self.apps(out, "index.json"))
        # the manifest in git stays as it is
        self.assertEqual(json.loads(read(os.path.join(tree.root, "Lifestyle/Prayer/mooboard.json")))["minFirmware"],
                         "0.4.0-alpha.4")

    def test_other_minimums_build_the_same_bytes(self):
        for least in ("0.3.2", "0.4.0", "0.4.0-alpha", "0.4.1-alpha.1"):
            tree = self.tree(least)
            plain = tree.build()
            index2, index = read(os.path.join(plain, "index2.json")), read(os.path.join(plain, "index.json"))
            notes = []
            out = tree.build(floor="0.4.0-alpha", say=notes.append)
            self.assertEqual(read(os.path.join(out, "index2.json")), index2, least)
            self.assertEqual(read(os.path.join(out, "index.json")), index, least)
            self.assertFalse([n for n in notes if n.startswith("floor: ")], least)

    def test_a_bare_floor_follows_the_legacy_rule(self):
        out = self.tree("0.3.2-beta.1").build(floor="0.3.2")
        row = self.apps(out, "index.json")["prayer"]   # a bare 0.3.2 is a minimum older boards read
        self.assertEqual((row["minFirmware"], self.packaged(out, row)["minFirmware"]), ("0.3.2", "0.3.2"))
        out = self.tree("0.3.2-beta.1").build(floor="0.4.0-alpha")
        self.assertNotIn("prayer", self.apps(out, "index.json"))
        self.assertEqual(self.apps(out, "index2.json")["prayer"]["minFirmware"], "0.4.0-alpha")

    def test_a_lua_app_is_raised_too(self):
        tree = Tree(self)
        live = {"format": 3, "id": "custom-tool", "name": "Custom Tool", "version": "1.0.0", "by": "Developer",
                "description": "A generic custom tool.", "category": "Tools", "runtime": "lua54",
                "minFirmware": "0.4.0-alpha.3", "boards": ["s3", "p4"], "settings": [], "controls": [], "sources": []}
        tree.write("Tools/Custom Tool/mooboard.json", json.dumps(live))
        tree.write("Tools/Custom Tool/app.lua", "return {frame=function() screen.pixel(1,1,0xffffff) end}\n")
        out = tree.build(floor="0.4.0-alpha")
        row = self.apps(out, "index2.json")["custom-tool"]
        self.assertEqual((row["minFirmware"], self.packaged(out, row)["minFirmware"]), ("0.4.0-alpha", "0.4.0-alpha"))

    def test_the_floor_is_a_public_release(self):
        tree = self.tree("0.4.0-alpha.4")
        for floor in ("0.4.0-alpha.5", "0.4.0-beta.1", "0.4", "v0.4.0", "0.4.0-rc"):
            with self.assertRaises(build.Refused) as caught:
                tree.build(floor=floor)
            self.assertIn("--floor must be a public release", str(caught.exception))

    def test_the_command_line_takes_it(self):
        out = os.path.join(Tree(self).root, "dist")
        with unittest.mock.patch.object(build, "build") as called:
            self.assertEqual(build.main(["--out", out, "--generated", GENERATED, "--floor", "0.4.0-alpha"]), 0)
        self.assertEqual(called.call_args.kwargs["floor"], "0.4.0-alpha")
        with unittest.mock.patch.object(build, "build") as called:
            build.main(["--out", out, "--generated", GENERATED])
        self.assertIsNone(called.call_args.kwargs["floor"])

    def test_this_repo_raises_only_its_internal_minimums(self):
        notes = []
        out = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, out)
        build.build(REPO, out, generated=GENERATED, say=notes.append, floor="0.4.0-alpha")
        want, changed = {}, []
        for category in build.CATEGORIES:
            top = os.path.join(REPO, category)
            for folder in sorted(os.listdir(top)) if os.path.isdir(top) else []:
                path = os.path.join(top, folder, "mooboard.json")
                if os.path.isfile(path):
                    man = json.loads(read(path))
                    want[man["id"]] = build.raised(man.get("minFirmware", ""), "0.4.0-alpha") \
                        if "minFirmware" in man else None
                    if want[man["id"]] != man.get("minFirmware"):
                        changed.append("floor: %s %s from %s to 0.4.0-alpha" % (man["name"], man["version"],
                                                                                man["minFirmware"]))
        for row in json.loads(read(os.path.join(out, "index2.json")))["apps"]:
            if row["uses"] != "seasonal":
                self.assertEqual(row.get("minFirmware"), want[row["id"]], row["id"])
                self.assertFalse(build.internal(row.get("minFirmware", "0.0.0")) and
                                 build.order(row["minFirmware"]) < build.order("0.4.0-alpha"), row["id"])
        self.assertEqual(sorted(n for n in notes if n.startswith("floor: ")), sorted(changed))


class Doom(unittest.TestCase):
    """0.4.0-alpha.4's doom renderer c3870 + its package is the shareware WAD's four chunks, never in git, so a build
    without them or with any other WAD skips DOOM with a note and builds the rest c3874 + from 0.4.5 the engine's
    start-up tables ride beside them as data/tables.bin, which is in git and checked by its sha256 (firmware c8806)"""

    def setUp(self):
        import doom
        self.doom = doom
        # a stand-in WAD, incompressible so its envelope takes four chunks, and the checks' size and sha256 its own
        self.raw = __import__("random").Random(1).randbytes(3 * doom.CHUNK_MAX + 1000)
        for name, value in (("WAD_SIZE", len(self.raw)), ("WAD_SHA256", hashlib.sha256(self.raw).hexdigest())):
            patcher = unittest.mock.patch.object(doom, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.tables = read(os.path.join(REPO, "Games", "DOOM", "data", doom.TABLES))

    def data(self):
        """data/ as a build with the WAD has it: the four chunks and the committed tables"""
        return dict(self.doom.chunks(self.raw), **{self.doom.TABLES: self.tables})

    @staticmethod
    def man(**changes):
        return manifest(**dict(dict(id="doom", name="DOOM", category="Games", uses="doom", boards=["s3"],
                                    description="The real DOOM engine and its shareware episode.",
                                    minFirmware="0.4.0-alpha.4"), **changes))

    def tree(self, data):
        tree = Tree(self)
        tree.app("Games", "DOOM", self.man(), data)
        return tree

    def built(self, data):
        notes = []
        tree = self.tree(data)
        out = tree.build(say=notes.append)
        ids = [a["id"] for a in json.loads(read(os.path.join(out, "index2.json")))["apps"]]
        return out, ids, [n for n in notes if n.startswith("skipped ")]

    def test_the_script_checks_the_wad_and_cuts_four_chunks(self):
        parts = self.doom.chunks(self.raw)
        self.assertEqual(tuple(parts), self.doom.CHUNKS)
        self.assertTrue(all(0 < len(p) <= build.ENTRY_CAP for p in parts.values()))
        self.assertEqual(parts["wad-0.bin"][:4], b"MBW1")
        self.assertEqual(self.doom.unpack(dict(parts, **{"tables.bin": self.tables})), self.raw)
        for raw in (self.raw[:-1], self.raw[:-1] + b"x", b""):
            with self.assertRaisesRegex(ValueError, "not the DOOM v1.9 shareware"):
                self.doom.chunks(raw)
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder)
        wad, out = os.path.join(folder, "DOOM1.WAD"), os.path.join(folder, "data")
        with open(wad, "wb") as f:
            f.write(self.raw)
        os.makedirs(out)
        with open(os.path.join(out, "wad-7.bin"), "wb") as f:
            f.write(b"stale")
        with unittest.mock.patch("sys.stdout", io.StringIO()):
            self.assertEqual(self.doom.main([wad, "--out", out]), 0)
        self.assertEqual(sorted(os.listdir(out)), list(self.doom.CHUNKS))
        with open(wad, "ab") as f:
            f.write(b"x")
        with unittest.mock.patch("sys.stderr", io.StringIO()) as err:
            self.assertEqual(self.doom.main([wad, "--out", out]), 1)
        self.assertIn("not the DOOM v1.9 shareware", err.getvalue())

    def test_the_chunks_build_doom_into_index2_alone(self):
        out, ids, skipped = self.built(self.data())
        self.assertEqual((ids, skipped), (["prayer", "doom"], []))
        row = json.loads(read(os.path.join(out, "index2.json")))["apps"][1]
        self.assertEqual((row["uses"], row["minFirmware"], row["boards"]), ("doom", "0.4.0-alpha.4", ["s3"]))
        self.assertNotIn("runtime", row)
        self.assertEqual([a["id"] for a in json.loads(read(os.path.join(out, "index.json")))["apps"]], ["prayer"])
        package = zipfile.ZipFile(os.path.join(out, row["file"]))
        self.assertEqual(package.namelist(),
                         ["mooboard.json", "icon.png", "data/tables.bin"] + ["data/" + n for n in self.doom.CHUNKS])
        self.assertEqual(package.read("data/tables.bin"), self.tables)
        self.assertNotIn("settings", json.loads(package.read("mooboard.json")))
        self.assertEqual(row["size"], os.path.getsize(os.path.join(out, row["file"])))

    def test_without_chunks_doom_skips_with_a_note_and_the_rest_builds(self):
        for data in ({}, {"tables.bin": self.tables}):   # the public repo holds the tables alone
            with self.subTest(sorted(data)):
                out, ids, skipped = self.built(data)
                self.assertEqual(ids, ["prayer"])
                self.assertEqual(skipped, ["skipped Games/DOOM: data/ has no WAD chunks, " + self.doom.HOW])
                self.assertFalse([n for n in os.listdir(out) if n.startswith("doom-")])

    def test_wrong_chunks_skip_doom_never_half_a_package(self):
        good = self.data()
        body = b"".join(good[n] for n in self.doom.CHUNKS)
        cut = lambda b: dict(zip(self.doom.CHUNKS, (b[:build.ENTRY_CAP], b[build.ENTRY_CAP:2 * build.ENTRY_CAP],
                                                    b[2 * build.ENTRY_CAP:3 * build.ENTRY_CAP],
                                                    b[3 * build.ENTRY_CAP:])), **{"tables.bin": self.tables})
        raw_tables = zlib.decompress(self.tables[8:])
        other_tables = raw_tables[:100] + bytes([raw_tables[100] ^ 1]) + raw_tables[101:]
        other = __import__("random").Random(2).randbytes(len(self.raw))
        cases = {
            "three chunks": ({k: v for k, v in good.items() if k != "wad-3.bin"}, "wad-3.bin and tables.bin alone"),
            "an extra file": (dict(good, **{"wad-4.bin": b"x"}), "wad-3.bin and tables.bin alone"),
            "no tables": ({k: v for k, v in good.items() if k != "tables.bin"}, "wad-3.bin and tables.bin alone"),
            "tables not MBT1": (dict(good, **{"tables.bin": b"MBT2" + self.tables[4:]}), "does not open with MBT1"),
            "other tables": (dict(good, **{"tables.bin": b"MBT1" + self.tables[4:8] + zlib.compress(other_tables)}),
                             "not the engine's tables"),
            "tables cut short": (dict(good, **{"tables.bin": self.tables[:-6]}), "tables.bin"),
            "tables run on": (dict(good, **{"tables.bin": self.tables + b"x"}), "runs on past its tables"),
            "no envelope": (cut(b"MBW2" + body[4:]), "MBW1 envelope"),
            "another length": (cut(body[:4] + struct.pack("<I", len(self.raw) + 1) + body[8:]), "bytes, not"),
            "cut short": (cut(body[:-10]), "cut short"),
            "a wrong crc": (cut(body[:8] + b"\0\0\0\0" + body[12:]), "CRC-32"),
            "another wad": (cut(b"MBW1" + struct.pack("<II", len(other), zlib.crc32(other)) + zlib.compress(other)),
                            "not the DOOM v1.9 shareware"),
            "a big chunk": (dict(good, **{"wad-3.bin": bytes(build.ENTRY_CAP + 1)}), "over 512 KB"),
        }
        for case, (data, why) in cases.items():
            with self.subTest(case):
                out, ids, skipped = self.built(data)
                self.assertEqual(ids, ["prayer"])
                self.assertEqual(len(skipped), 1)
                self.assertTrue(skipped[0].startswith("skipped Games/DOOM"), skipped)
                self.assertIn(why, skipped[0])
                self.assertTrue(skipped[0].endswith(self.doom.HOW))
                self.assertFalse([n for n in os.listdir(out) if n.startswith("doom-")])

    def test_doom_needs_alpha4_and_takes_no_settings(self):
        data = self.data()
        for man, why in ((self.man(minFirmware="0.4.0-alpha.3"), "minFirmware 0.4.0-alpha.4"),
                         (self.man(settings=[{"key": "speed", "type": "choice", "label": "Speed", "default": "Normal",
                                              "options": ["Slow", "Normal", "Fast"]}]), "takes no choice setting")):
            tree = Tree(self)
            tree.app("Games", "DOOM", man, data)
            with self.subTest(why), self.assertRaisesRegex(build.Refused, why):
                tree.build()

    def test_the_repo_ignores_the_wad(self):
        for path in ("Games/DOOM/data/wad-0.bin", "Games/DOOM/DOOM1.WAD", "doom1.wad"):
            with self.subTest(path):
                self.assertEqual(subprocess.run(["git", "-C", REPO, "check-ignore", "-q", path]).returncode, 0)
        # the engine's tables are its own, from its GPL source, and in git
        tables = subprocess.run(["git", "-C", REPO, "check-ignore", "-q", "Games/DOOM/data/tables.bin"])
        self.assertEqual(tables.returncode, 1)

    def test_the_script_writes_the_tables_and_checks_them(self):
        raw = zlib.decompress(self.tables[8:])
        self.assertEqual(len(raw), self.doom.TABLES_SIZE)
        self.assertEqual(self.doom.unpack_tables(self.tables), raw)
        self.assertEqual(self.doom.tables_file(raw), self.tables)   # the committed file is the script's own
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder)
        source, out = os.path.join(folder, "doom-tables.raw"), os.path.join(folder, "data")
        with open(source, "wb") as f:
            f.write(raw)
        with unittest.mock.patch("sys.stdout", io.StringIO()):
            self.assertEqual(self.doom.main(["--tables", source, "--out", out]), 0)
        self.assertEqual(read(os.path.join(out, "tables.bin")), self.tables)
        with open(source, "ab") as f:
            f.write(b"x")
        with unittest.mock.patch("sys.stderr", io.StringIO()) as err:
            self.assertEqual(self.doom.main(["--tables", source, "--out", out]), 1)
        self.assertIn("not the engine's tables", err.getvalue())


class LedSlice(unittest.TestCase):
    """0.4.0-alpha.4 + a listing's icon-led.png rides in icons2.bin as index2's signed "led" slice + index.json and the
    package stay as they were"""

    def tree(self, strip=None):
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import listing
        import test_listing as kit
        tree = Tree(self)
        base = "Lifestyle/Prayer/listing/"
        tree.write(base + "clip.webp", kit.webp())
        tree.write(base + "shot-1.png", kit.png(kit.tile((1, 2, 3), 1024, 256)))
        tree.write(base + "shot-2.png", kit.png(kit.tile((4, 5, 6), 1024, 256)))
        tree.write(base + "history.json", json.dumps([{"version": "1.0", "date": "2026-10-29", "notes": "First."}]))
        if strip is not None:
            tree.write(base + "icon-led.png", strip)
        tree.write(listing.TOP, listing.top_bytes(build.listings_rows(tree.root)))
        return tree

    @staticmethod
    def strip(frames=2, width=12, height=12):
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import test_listing as kit
        rows = []
        for i in range(frames):
            rows += kit.tile((0, 0, 0) if i % 2 == 0 else (255, 184, 28), width, height)
        return kit.png(rows)

    def index2(self, out):
        return json.loads(read(os.path.join(out, "index2.json")))["apps"][0], read(os.path.join(out, "icons2.bin"))

    def test_the_strip_is_a_slice_after_the_icon(self):
        strip = self.strip(4)
        row, icons = self.index2(self.tree(strip).build())
        icon = row["icon"]
        self.assertEqual(row["led"], {"offset": icon["offset"] + icon["length"], "length": len(strip),
                                      "sha256": hashlib.sha256(strip).hexdigest()})
        self.assertEqual(icons[row["led"]["offset"]:row["led"]["offset"] + row["led"]["length"]], strip)
        self.assertEqual(len(icons), icon["length"] + len(strip))
        self.assertEqual(list(row), ["id", "name", "category", "by", "description", "version", "uses", "minFirmware",
                                     "boards", "file", "size", "sha256", "icon", "led", "draw"])   # firmware c9264

    def test_no_strip_no_field(self):
        for tree in (Tree(self), self.tree()):
            row, icons = self.index2(tree.build())
            self.assertNotIn("led", row)
            self.assertEqual(len(icons), row["icon"]["length"])

    def test_a_malformed_strip_is_refused(self):
        for strip in (self.strip(1), self.strip(33), self.strip(2, 13), self.strip(2, 12, 13), b"not a png"):
            tree = self.tree()
            tree.write("Lifestyle/Prayer/listing/icon-led.png", strip)
            with self.assertRaises(build.Refused) as caught:
                tree.build()
            self.assertIn("icon-led.png", str(caught.exception))

    def test_index_json_and_the_package_are_the_same_with_or_without_one(self):
        bare, led = self.tree().build(), self.tree(self.strip(3)).build()
        for name in ("index.json", "prayer-1.0.0.mooboard"):
            self.assertEqual(read(os.path.join(bare, name)), read(os.path.join(led, name)), name)
        self.assertNotEqual(read(os.path.join(bare, "index2.json")), read(os.path.join(led, "index2.json")))


if __name__ == "__main__":
    unittest.main()


class Generated(unittest.TestCase):
    """boards refuse an index older than the one they hold and never lower that floor (board review n1) + so the
    builder refuses a stamp that is not later than the live catalog's or is more than a day ahead"""

    NOW = 1792396800   # 2026-10-19T08:00:00Z

    def test_a_stamp_more_than_a_day_ahead_is_refused(self):
        build.check_generated("2026-10-20T08:00:00Z", now=self.NOW)   # a day ahead is still fine
        with self.assertRaises(build.Refused):
            build.check_generated("2026-10-20T08:00:01Z", now=self.NOW)
        with self.assertRaises(build.Refused):
            build.check_generated("2062-10-19T08:00:00Z", now=self.NOW)

    def test_a_stamp_not_later_than_the_live_one_is_refused(self):
        build.check_generated("2026-10-19T08:00:00Z", previous="2026-10-19T07:59:59Z", now=self.NOW)
        for previous in ("2026-10-19T08:00:00Z", "2026-10-19T08:00:01Z"):
            with self.assertRaises(build.Refused):
                build.check_generated("2026-10-19T08:00:00Z", previous=previous, now=self.NOW)

    def test_build_takes_the_floor_and_writes_nothing_when_refused(self):
        tree = Tree(self)
        out = os.path.join(tree.root, "dist")
        with self.assertRaises(build.Refused):
            build.build(tree.root, out, generated=GENERATED, previous=GENERATED)
        self.assertFalse(os.path.exists(os.path.join(out, "index.json")))
        build.build(tree.root, out, generated=GENERATED, previous="2026-10-18T08:00:00Z")
        self.assertEqual(build.previous_generated(os.path.join(out, "index.json")), GENERATED)

    def test_the_command_reads_the_floor_from_the_last_build_or_the_live_index(self):
        tree = Tree(self)
        out = os.path.join(tree.root, "dist")
        build.build(tree.root, out, generated=GENERATED)
        stderr = io.StringIO()
        with unittest.mock.patch.object(sys, "stderr", stderr), unittest.mock.patch.object(build, "build") as called:
            called.side_effect = build.Refused("x")
            self.assertEqual(build.main(["--out", out, "--generated", GENERATED]), 1)
        self.assertEqual(called.call_args.kwargs["previous"], GENERATED)
        live = os.path.join(tree.root, "live.json")
        with open(live, "w") as f:
            json.dump({"format": 1, "generated": "2026-10-19T09:00:00Z"}, f)
        with unittest.mock.patch.object(build, "build") as called:
            build.main(["--out", out, "--previous", live])
        self.assertEqual(called.call_args.kwargs["previous"], "2026-10-19T09:00:00Z")
        with open(live, "w") as f:
            f.write("not json")
        with unittest.mock.patch.object(sys, "stderr", io.StringIO()):
            self.assertEqual(build.main(["--out", out, "--previous", live]), 1)


def snake(**changes):
    """a native game with its light moments u757 c5365 + written in an order the board does not keep"""
    out = manifest(id="snake", name="Snake", uses="snake", category="Games", minFirmware="0.4.2-alpha.1",
                   description="Classic Snake.")
    out["lights"] = {"grow10": {"fade": 300, "look": "powerUp"}, "crash": {"look": "gameOver"}}
    out.update(changes)
    return {key: value for key, value in out.items() if value is not None}


class Lights(unittest.TestCase):
    """a game's light moments u757 c5365: each event one its renderer raises, a look the board knows, in range, laid
    out after controls in the board's key order, and only from 0.4.2-alpha.1"""

    def build(self, man, folder="Snake"):
        tree = Tree(self)
        tree.app("Games", folder, man, {})
        return tree.build()

    def refused(self, man, words, folder="Snake"):
        with self.assertRaises(build.Refused) as caught:
            self.build(man, folder)
        self.assertIn(words, str(caught.exception))

    def test_lights_build_after_controls_in_the_boards_key_order(self):
        out = self.build(snake(minFirmware=build.DIFFICULTY_FIRMWARE,
                               settings=[{"key": "difficulty", "type": "choice", "label": "Difficulty",
                                          "default": "Normal", "options": ["Easy", "Normal", "Hard"]}]))
        body = zipfile.ZipFile(os.path.join(out, "snake-1.0.0.mooboard")).read("mooboard.json").decode()
        man = json.loads(body)
        self.assertEqual(list(man)[-2:], ["settings", "lights"])
        self.assertEqual(list(man["lights"]), ["crash", "grow10"])   # the renderer's own order
        self.assertEqual(list(man["lights"]["grow10"]), ["look", "fade"])
        self.assertEqual(build.KEYS[-2:], ("controls", "lights"))
        # older boards refuse the key, so the legacy index never lists it and index2 keeps the floor
        self.assertNotIn("snake", [a["id"] for a in json.loads(read(os.path.join(out, "index.json")))["apps"]])
        row = [a for a in json.loads(read(os.path.join(out, "index2.json")))["apps"] if a["id"] == "snake"][0]
        self.assertEqual(row["minFirmware"], build.DIFFICULTY_FIRMWARE)
        self.assertNotIn("lights", row)

    def test_every_look_and_field_in_range_builds(self):
        lights = {"crash": {"look": "death", "color": "#FFc800", "pulses": 3, "on": 40, "off": 50, "fade": 2000},
                  "full": {"look": "explosion", "on": 600, "off": 500, "fade": 0},
                  "grow10": {"look": "hit", "pulses": 1, "off": 0}}
        self.build(snake(lights=lights))
        for look in build.LIGHT_LOOKS:
            self.build(snake(lights={"crash": {"look": look}}))

    def test_lights_need_0_4_2_alpha(self):
        # pw_ota's order + every 0.4.2 prototype and the release pass, and 0.4.1's never
        for floor in ("0.4.1", "0.4.1-alpha", "0.4.1-beta.2", "0.4.0-alpha.3"):
            self.refused(snake(minFirmware=floor), "an app with lights needs minFirmware 0.4.2-alpha.1")
        self.refused(snake(minFirmware=None), "needs minFirmware")
        for floor in ("0.4.2-alpha.1", "0.4.2-alpha.3", "0.4.2-alpha", "0.4.2-beta", "0.4.2"):
            self.build(snake(minFirmware=floor))

    def test_bad_lights_are_refused(self):
        many = {"e%d" % n: {"look": "hit"} for n in range(17)}
        for lights, words in (
                ([], "lights must map 1 to 16 events to looks"), ({}, "lights must map 1 to 16 events to looks"),
                (many, "lights must map 1 to 16 events to looks"),
                ({"a-b": {"look": "hit"}}, "is not 1 to 15 letters and digits"),
                ({"crashedIntoTheWall": {"look": "hit"}}, "is not 1 to 15 letters and digits"),
                ({"jump": {"look": "hit"}}, "snake raises no event jump (crash, full, grow10)"),
                ({"crash": "gameOver"}, "lights crash takes only look, color, pulses, on, off, fade"),
                ({"crash": {"look": "gameOver", "speed": 1}}, "lights crash takes only look, color, pulses"),
                ({"crash": {"color": "#ff0000"}}, "lights crash look must be one of hit, powerUp"),
                ({"crash": {"look": "flash"}}, "lights crash look must be one of"),
                ({"crash": {"look": "GameOver"}}, "lights crash look must be one of"),
                ({"crash": {"look": "hit", "color": "#fff"}}, "lights crash color must be #rrggbb"),
                ({"crash": {"look": "hit", "color": "red"}}, "lights crash color must be #rrggbb"),
                ({"crash": {"look": "hit", "pulses": 0}}, "lights crash pulses must be 1 to 3"),
                ({"crash": {"look": "hit", "pulses": 4}}, "lights crash pulses must be 1 to 3"),
                ({"crash": {"look": "hit", "pulses": True}}, "lights crash pulses must be 1 to 3"),
                ({"crash": {"look": "hit", "on": 39}}, "lights crash on must be 40 to 600"),
                ({"crash": {"look": "hit", "on": 100.0}}, "lights crash on must be 40 to 600"),
                ({"crash": {"look": "hit", "off": 501}}, "lights crash off must be 0 to 500"),
                ({"crash": {"look": "hit", "fade": -1}}, "lights crash fade must be 0 to 2000"),
                ({"crash": {"look": "hit", "pulses": 2}}, "lights crash off must be 50 or more between pulses"),
                ({"crash": {"look": "gameOver", "off": 20}}, "lights crash off must be 50 or more between pulses")):
            with self.subTest(lights=str(lights)[:60]):
                self.refused(snake(lights=lights), words)
        # a renderer that raises no events takes no lights
        self.refused(manifest(id="life", name="Game of Life", uses="life", category="Games",
                              minFirmware="0.4.2-alpha.1", lights={"crash": {"look": "hit"}}),
                     "a life app raises no light events", folder="Game of Life")

    def test_the_boards_events_and_looks(self):
        # pw_scenes store kEvents for each renderer and pw_model GameGlow kCueNames past flash
        import game
        self.assertEqual(build.LIGHT_LOOKS, game.LOOKS)
        self.assertEqual(build.LIGHT_LOOKS, ("hit", "powerUp", "explosion", "levelClear", "death", "gameOver"))
        self.assertTrue(set(build.LIGHT_EVENTS) <= set(build.CATALOG_USES))
        self.assertEqual(len(build.LIGHT_EVENTS), 17)
        self.assertEqual(build.LIGHT_EVENTS["microrogue"], ("hurt", "dead", "stairs", "chest"))
        self.assertEqual(build.LIGHT_EVENTS["doom"], ("died", "hurt", "powerUp", "exit", "blast"))
        self.assertTrue(all(1 <= len(e) <= 15 and e.isalnum() for v in build.LIGHT_EVENTS.values() for e in v))

    def test_the_repos_games_light_their_moments(self):
        # every first-party game but Game of Life names its moments + the vm games cue a loss in their programs
        import game
        for folder in sorted(os.listdir(os.path.join(REPO, "Games"))):
            path = os.path.join(REPO, "Games", folder, "mooboard.json")
            if not os.path.isfile(path):
                continue
            man = json.loads(read(path))
            with self.subTest(folder=folder):
                if man["uses"] == "life":
                    self.assertNotIn("lights", man)
                    continue
                # DOOM 1.2.1 keeps its wad in flash with a card in (0.4.8) + difficulty needs 0.4.7
                self.assertEqual(man["minFirmware"], "0.4.8" if man["uses"] == "doom" else "0.4.7-alpha.2")
                if man["uses"] == "game":
                    self.assertNotIn("lights", man)
                    src = json.loads(read(os.path.join(REPO, "Games", folder, "data", "game.json")))
                    looks = {line[1] for section in ("init", "step", "auto") for line in src.get(section, [])
                             if line[0] == "cue"}
                    self.assertTrue(looks & {"death", "gameOver"}, looks)
                    self.assertTrue(game.cues(game.compile_game(src)))
                else:
                    self.assertTrue(set(man["lights"]) <= set(build.LIGHT_EVENTS[man["uses"]]))
