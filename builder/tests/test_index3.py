"""index3.json: 0.5.0 boards' own index, where an app that left the firmware is its native package under the same id"""
import hashlib
import io
import json
import os
import re
import struct
import subprocess
import sys
import unittest
import unittest.mock as mock
import zipfile

BUILDER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.dirname(BUILDER)
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BUILDER)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402
import native  # noqa: E402
from test_build import Tree, manifest as plain, openssl, read  # noqa: E402
from test_listing import png as sheet  # noqa: E402
from test_native import FIRMWARE, NativeCase, code, floor_list  # noqa: E402

SPEED = [{"key": "speed", "type": "choice", "label": "Speed", "default": "Normal", "options": ["Slow", "Normal", "Fast"]}]


def snake(**changes):
    out = plain(id="snake", name="Snake", version="1.2.0", category="Games", uses="snake", minFirmware="0.4.7",
                description="Eat, grow, and mind your tail.",
                settings=[{"key": "difficulty", "type": "choice", "label": "Difficulty", "default": "Normal",
                           "options": ["Easy", "Normal", "Hard"]},
                          {"key": "colors", "type": "choice", "label": "Colors", "default": "Green", "options": ["Green", "Mono"]}])
    out.update(changes)
    return {k: v for k, v in out.items() if v is not None}


def moved(**changes):
    out = {k: v for k, v in snake().items() if k not in ("uses", "format", "boards", "minFirmware", "version")}
    out.update(format=4, version="2.0.0", runtime="native1", arch="esp32s3", minFirmware="0.5.0", boards=["s3"])
    out.update(changes)
    return {k: v for k, v in out.items() if v is not None}


class Index3Test(NativeCase):
    BASE = "Games/Snake/"

    def options(self, sdk_minor=4, **more):
        return native.Options(trust=[self.xy], sdk_minor=sdk_minor, **more)

    def board(self):
        return native.Board(trust=[self.xy], sdk=(1, 4))

    def tree(self, man=None, blob=None, files=None, record=None, app=None):
        tree = Tree(self)
        tree.app("Games", "Snake", app or snake(), {})
        man = moved() if man is None else man
        if man:
            tree.write(self.BASE + "native/mooboard.json", json.dumps(man))
            if blob is not False:
                tree.write(self.BASE + "native/app.mbnp", blob or code(self.key, app_id="snake", version=man["version"], minor=4))
            for name, body in (files or {}).items():
                tree.write(self.BASE + "native/data/" + name, body)
            if record:
                tree.write(self.BASE + "native/native.json", json.dumps(record))
        return tree

    def index(self, out, n=3):
        return json.loads(read(os.path.join(out, "index%d.json" % n)))

    def row(self, out, app_id="snake"):
        return [r for r in self.index(out)["apps"] if r["id"] == app_id][0]

    # ---- a moved app ----------------------------------------------------------------------------------------------

    def test_a_moved_app_keeps_its_id_and_comes_as_its_package(self):
        out = self.built(self.tree())
        row = self.row(out)
        self.assertEqual(["id", "name", "category", "by", "description", "version", "uses", "runtime", "moved",
                          "minFirmware", "boards", "file", "size", "use", "sha256", "icon", "draw"], list(row))
        self.assertEqual(("native1", "native1", "0.5.0", ["s3"], "snake-2.0.0.mooboard", "snake"),
                         tuple(row[k] for k in ("uses", "runtime", "minFirmware", "boards", "file", "moved")))
        pkg = read(os.path.join(out, row["file"]))
        self.assertEqual((len(pkg), hashlib.sha256(pkg).hexdigest()), (row["size"], row["sha256"]))
        with zipfile.ZipFile(io.BytesIO(pkg)) as z:
            self.assertEqual(["mooboard.json", "icon.png", "app.mbnp"], z.namelist())
            self.assertEqual(sum(i.file_size for i in z.infolist()), row["use"])   # what the board writes
            man = json.loads(z.read("mooboard.json"))
            self.assertEqual(read(os.path.join(out, "..", self.BASE, "icon.png")), z.read("icon.png"))
        keys = list(man)
        self.assertEqual(("moved", "snake"), (keys[keys.index("code") + 1], man["moved"]))
        self.assertEqual(snake()["settings"], man["settings"])   # so its saved settings still fit
        # the renderer's package stays for older boards
        self.assertTrue(os.path.isfile(os.path.join(out, "snake-1.2.0.mooboard")))

    def test_the_older_indexes_are_the_bytes_they_were(self):
        with_, without = self.built(self.tree()), self.built(self.tree(man={}))
        for name in ("index.json", "index2.json", "icons2.bin", "cores.json", "snake-1.2.0.mooboard"):
            self.assertEqual(read(os.path.join(without, name)), read(os.path.join(with_, name)), name)
        self.assertFalse(os.path.exists(os.path.join(without, "snake-2.0.0.mooboard")))

    def test_an_app_that_has_not_moved_has_index2s_row(self):
        out = self.built(self.tree())
        two = [r for r in self.index(out, 2)["apps"] if r["id"] == "prayer"][0]
        three = self.row(out, "prayer")
        for row in (two, three):
            row.pop("icon")
        self.assertEqual(two, three)
        index2, index3 = self.index(out, 2), self.index(out)
        self.assertEqual((3, index2["stamp"], index2["categories"], [r["id"] for r in index2["apps"]]),
                         (index3["format"], index3["stamp"], index3["categories"], [r["id"] for r in index3["apps"]]))

    def test_every_icon_is_a_slice_of_icons3(self):
        tree = self.tree()
        own = sheet([[(9, 200, 9)] * 32] * 32)
        tree.write(self.BASE + "native/icon.png", own)
        out = self.built(tree)
        icons = read(os.path.join(out, "icons3.bin"))
        for row in self.index(out)["apps"]:
            at = row["icon"]
            piece = icons[at["offset"]:at["offset"] + at["length"]]
            self.assertEqual(at["sha256"], hashlib.sha256(piece).hexdigest())
        self.assertEqual(own, piece)

    def test_its_files_are_named_with_their_hashes(self):
        body = b"abc" * 1000
        out = self.built(self.tree(files={"words.bin": body, "Fredoka-OFL.txt": "OFL"}))
        want = [{"name": "words.bin", "bytes": len(body), "sha256": hashlib.sha256(body).hexdigest()}]
        self.assertNotIn("files", self.row(out))   # the package's sha256 covers them
        with zipfile.ZipFile(os.path.join(out, "snake-2.0.0.mooboard")) as z:
            self.assertEqual(want, json.loads(z.read("mooboard.json"))["files"])   # a license is no file of the app's
            self.assertEqual(body, z.read("data/words.bin"))
        self.assertEqual(1, len(native.board_check3(out, self.board())))
        for name in ("words.txt", "a_b.json", "x" * 31):
            self.built(self.tree(files={name: b"x"}))
        for name in ("Words.txt", "x" * 32, "deep/words.txt"):
            self.refused(self.tree(files={name: b"x"}), "not an allowed name")
        self.refused(self.tree(files={"%d.bin" % i: b"x" for i in range(5)}), "over 4 files")
        self.refused(self.tree(files={"a.bin": bytes(300 * 1024), "b.bin": bytes(300 * 1024)}), "over 512 KB")
        self.refused(self.tree(files={"a.bin": b"x"}, blob=code(self.key, app_id="snake", version="2.0.0", minor=3)),
                     "files need sdk 1.4")

    # ---- what is refused --------------------------------------------------------------------------------------------

    def test_an_sdk_above_the_newest_firmwares_is_refused(self):
        above = code(self.key, app_id="snake", version="2.0.0", minor=5)
        self.refused(self.tree(blob=above), "needs sdk 1.5; boards run 1.0 to 1.4")
        self.refused(self.tree(), "needs sdk 1.4", native=self.options(sdk_minor=3))
        self.assertEqual((7, 7), (native.SDK_MINOR, native.Options().sdk_minor))

    def test_the_package_is_the_same_app(self):
        for change in (dict(id="snakes"), dict(name="Snakes"), dict(by="someone"), dict(description="Another one."),
                       dict(settings=None), dict(settings=SPEED)):
            with self.subTest(change):
                self.refused(self.tree(man=moved(**change)), "Games/Snake/native")
        for version in ("1.2.0", "1.9.9"):   # a 0.4 board never calls it an update
            self.refused(self.tree(man=moved(version=version)), "2.0.0 or later")
        self.refused(self.tree(app=snake(version="2.1.0")), "above 2.1.0")   # both files sit in one release
        self.refused(self.tree(man=moved(minFirmware="0.4.10")), "minFirmware")

    def test_pack_signs_a_moved_app_in_its_folder(self):
        tree = self.tree(blob=False, record={"source": "native-apps/snake", "held": True})
        good = code(self.key, app_id="snake", version="2.0.0", minor=4)
        with mock.patch.object(native, "__file__", os.path.join(tree.root, "builder", "native.py")), \
                mock.patch.object(native, "firmware_sdk", return_value=(1, 4)), \
                mock.patch.object(native, "STORE_KEY", self.xy), \
                mock.patch.object(native, "build_source", return_value=(good, "a" * 40, {"Fredoka-OFL.txt": b"OFL"})):
            native.pack("Games/Snake/native", "firmware", self.key)
        self.assertEqual({"source": "native-apps/snake", "firmware": "a" * 40, "sha256": hashlib.sha256(good).hexdigest()},
                         json.loads(read(os.path.join(tree.root, self.BASE, "native", "native.json"))))
        self.assertEqual("snake", self.row(self.built(tree))["moved"])

    def test_moved_names_the_renderer_the_app_had(self):
        self.assertEqual("snake", self.row(self.built(self.tree(man=moved(moved="snake"))))["moved"])
        for key in ("snaek", "tally", "native1", "doom", "aiface", True):
            with self.subTest(key):
                self.refused(self.tree(man=moved(moved=key)), 'snake was "snake", not')

    def test_only_an_app_that_was_built_in_moves(self):
        tree = self.tree(man={})
        tree.app("Games", "Snake two", snake(id="snake-two", name="Snake two"), {})
        tree.write("Games/Snake two/native/mooboard.json", json.dumps(moved(id="snake-two", name="Snake two")))
        self.refused(tree, 'snake-two was never built in, so it has no "moved"')

    def test_the_list_of_built_in_apps(self):
        """builder/moved_from.json is the firmware's tools/moved_from.json, each app once and each renderer once"""
        self.assertEqual(49, len(native.MOVED_FROM))
        self.assertEqual(49, len(set(native.MOVED_FROM.values())))
        self.assertTrue(set(native.MOVED_FROM.values()) <= set(build.USES) - set(build.RETIRED_USES))
        apps = {}
        for category, folder in build.find_apps(REPO):
            man = json.loads(read(os.path.join(REPO, category, folder, "mooboard.json")))
            apps[man["id"]] = man.get("uses")
        self.assertEqual(native.MOVED_FROM, {k: apps.get(k) for k in native.MOVED_FROM})
        theirs = os.path.join(FIRMWARE, "tools", "moved_from.json")
        if os.path.isfile(theirs):
            self.assertEqual(json.loads(read(theirs)), native.MOVED_FROM)

    def test_the_docs_manifest_is_the_builders(self):
        """builder/tests/fixtures/moved-word-guess.json is the mooboard.json in the firmware's docs/app-packages.md 3.1"""
        text = read(os.path.join(HERE, "fixtures", "moved-word-guess.json"))
        want = json.loads(text)
        self.assertEqual(text, native.manifest_bytes(want))   # the key order and the layout
        words = b"x" * want["files"][0]["bytes"]
        tree = Tree(self)
        app = {k: want[k] for k in ("id", "name", "by", "description", "category")}
        tree.app("Games", "Word Guess", dict(app, format=2, version="1.3.0", uses="wordguess", minFirmware="0.4.7",
                                             settings=snake()["settings"][:1]), {})
        base = "Games/Word Guess/native/"
        # the builder writes sdk, code, moved, and files itself
        given = {k: v for k, v in want.items() if k not in ("sdk", "code", "moved", "files")}
        tree.write(base + "mooboard.json", json.dumps(dict(given, settings=snake()["settings"][:1])))
        tree.write(base + "app.mbnp", code(self.key, app_id="word-guess", version="2.0.0", minor=4))
        tree.write(base + "data/words.txt", words)
        out = self.built(tree)
        with zipfile.ZipFile(os.path.join(out, "word-guess-2.0.0.mooboard")) as z:
            got = json.loads(z.read("mooboard.json"))
            self.assertEqual(words, z.read("data/words.txt"))
        self.assertEqual(list(want), list(got))
        got["files"][0]["sha256"] = want["files"][0]["sha256"]
        self.assertEqual({k: v for k, v in want.items() if k not in ("code", "settings")},
                         {k: v for k, v in got.items() if k not in ("code", "settings")})
        self.assertFalse({"sdk", "arch", "files", "input"} & set(self.row(out, "word-guess")))
        self.assertEqual(1, len(native.board_check3(out, self.board(), order=build.order)))

    def test_the_docs_row_is_the_builders(self):
        """builder/tests/fixtures/index3-tally.json is the row in the firmware's docs/app-packages.md 3.1, as written"""
        want = json.loads(read(os.path.join(HERE, "fixtures", "index3-tally.json")))
        tree = Tree(self)
        own = os.path.join(REPO, "Tools", "Tally Counter")
        app = json.loads(read(os.path.join(own, "mooboard.json")))
        tree.app("Tools", "Tally Counter", app, {}, icon=read(os.path.join(own, "icon.png")))
        man = {k: v for k, v in app.items() if k not in ("uses", "minFirmware")}
        man.update(format=4, version=want["version"], runtime=want["runtime"], arch="esp32s3", boards=want["boards"],
                   minFirmware=want["minFirmware"])
        tree.write("Tools/Tally Counter/native/mooboard.json", json.dumps(man))
        tree.write("Tools/Tally Counter/native/app.mbnp", code(self.key, app_id=want["id"], version=want["version"], minor=4))
        out = self.built(tree)
        got = self.row(out, want["id"])
        self.assertEqual(list(want), [k for k in got if k != "draw"])
        apart = ("size", "use", "sha256", "icon", "draw")   # each build's own
        self.assertEqual({k: v for k, v in want.items() if k not in apart}, {k: v for k, v in got.items() if k not in apart})
        self.assertEqual(list(want["icon"]), list(got["icon"]))
        self.assertEqual(1, len(native.board_check3(out, self.board(), order=build.order)))

    def test_a_held_one_keeps_the_older_row_and_never_goes_out_signed(self):
        tree = self.tree(blob=False, record={"source": "native-apps/snake", "held": True})
        notes = []
        row = self.row(self.built(tree, say=notes.append))
        self.assertEqual(("snake", "1.2.0"), (row["uses"], row["version"]))
        self.assertNotIn("moved", row)
        self.assertTrue([n for n in notes if n.startswith("held: Games/Snake/native")])
        self.refused(tree, "is held", key=self.key)

    def test_the_floor_list_never_withdraws_a_moved_app_it_lists(self):
        tree = self.tree()
        tree.write(native.FLOOR_FILE, floor_list(self.key, 1, [("snake", "2.0.1")]))
        self.refused(tree, "withdraws snake 2.0.0")

    # ---- the Customization group -----------------------------------------------------------------------------------

    def test_a_theme_says_what_a_row_dresses(self):
        tree = self.tree()
        tree.app("Ambiance", "Plasma", plain(id="plasma", name="Plasma", category="Ambiance", uses="plasma"), {})
        tree.app(build.THEMES, "Neon glow", {"format": 4, "id": "neon-glow", "name": "Neon glow", "version": "1.0.0",
                                             "by": "mooboard", "description": "A look.", "category": build.THEMES,
                                             "runtime": "native1", "arch": "esp32s3", "minFirmware": "0.5.0",
                                             "boards": ["s3"]}, {})
        tree.write("Music Themes/Neon glow/app.mbnp", code(self.key, app_id="neon-glow", minor=3))
        out = self.built(tree)
        index3 = self.index(out)
        self.assertEqual({"prayer": None, "snake": None, "plasma": "ambiance", "neon-glow": "music"},
                         {r["id"]: r.get("theme") for r in index3["apps"]})
        self.assertEqual("clock", build.theme_of("clock-cat", "Clock Faces"))
        self.assertEqual("clock", build.theme_of("pong-clock", "Games"))   # boards and the app file it there
        # no older board reads index3, so a look is an app like any other, in its own group
        self.assertNotIn("themes", index3)
        self.assertIn(build.THEMES, index3["categories"])
        look = self.row(out, "neon-glow")
        self.assertEqual(("native1", None, None), (look["uses"], look.get("sdk"), look.get("moved")))
        self.assertNotIn("theme", json.dumps(self.index(out, 2)["apps"]))
        self.assertEqual(2, len(native.board_check3(out, self.board(), order=build.order)))

    def test_a_look_for_later_boards_is_in_index3_alone(self):
        def look(least):
            tree = self.tree(man={})
            tree.app(build.THEMES, "Neon glow", {
                "format": 4, "id": "neon-glow", "name": "Neon glow", "version": "1.0.0", "by": "mooboard", "description": "A look.",
                "category": build.THEMES, "runtime": "native1", "arch": "esp32s3", "minFirmware": least, "boards": ["s3"]}, {})
            tree.write("Music Themes/Neon glow/app.mbnp", code(self.key, app_id="neon-glow", minor=3))
            return self.built(tree)
        without = self.built(self.tree(man={}))
        out = look("0.5.0-alpha.2")
        for name in ("index.json", "index2.json", "icons2.bin"):
            self.assertEqual(read(os.path.join(without, name)), read(os.path.join(out, name)), name)
        self.assertEqual(("native1", "native1", "music"), tuple(self.row(out, "neon-glow")[k] for k in ("uses", "runtime", "theme")))
        self.assertEqual(1, len(native.board_check3(out, self.board())))
        self.assertEqual(["neon-glow"], [t["id"] for t in self.index(look("0.5.0"), 2)["themes"]])

    def test_the_three_whose_old_settings_come_back_need_a_board_that_does_not(self):
        plasma = plain(id="plasma", name="Plasma", category="Ambiance", uses="plasma")
        sheet = {k: json.loads(read(os.path.join(REPO, "Ambiance", "Plasma", "native", "mooboard.json"))).get(k)
                 for k in ("settings", "controls", "input")}

        def tree(version, least):
            tree = Tree(self)
            tree.app("Ambiance", "Plasma", plasma, {})
            man = dict({k: v for k, v in plasma.items() if k not in ("uses", "format", "boards", "minFirmware", "version")},
                       format=4, version=version, runtime="native1", arch="esp32s3", minFirmware=least, boards=["s3"],
                       **{k: v for k, v in sheet.items() if v is not None})
            tree.write("Ambiance/Plasma/native/mooboard.json", json.dumps(man))
            tree.write("Ambiance/Plasma/native/app.mbnp", code(self.key, app_id="plasma", version=version, minor=4))
            return tree
        self.built(tree("2.0.0", "0.5.0"))
        self.refused(tree("2.0.1", "0.5.0"), "an update of plasma needs minFirmware 0.5.0-alpha.3")
        self.refused(tree("2.0.1", "0.5.0-alpha.2"), "an update of plasma needs minFirmware 0.5.0-alpha.3")
        self.built(tree("2.0.1", "0.5.0-alpha.3"))

    # ---- a part's newer version ------------------------------------------------------------------------------------

    def part(self, blob=None, record=None, **changes):
        """a part at 1.0.0 with 1.0.1 for 0.5.0-alpha.2 boards"""
        def man(**more):
            return dict({"format": 4, "id": "native-demo", "name": "Native demo", "version": "1.0.0", "by": "mooboard",
                         "description": "A native app.", "category": "Lifestyle", "runtime": "native1", "arch": "esp32s3",
                         "minFirmware": "0.5.0-alpha.1", "boards": ["s3"], "part": "demo"}, **more)
        tree = self.tree(man={})
        tree.app("Lifestyle", "Native demo", man(), {})
        tree.write("Lifestyle/Native demo/app.mbnp", self.good)
        if changes.pop("newer", True):
            new = man(**dict({"version": "1.0.1", "minFirmware": "0.5.0-alpha.2"}, **changes))
            tree.write("Lifestyle/Native demo/native/mooboard.json", json.dumps({k: v for k, v in new.items() if v is not None}))
            if record:
                tree.write("Lifestyle/Native demo/native/native.json", json.dumps(record))
            else:
                tree.write("Lifestyle/Native demo/native/app.mbnp", blob or code(self.key, version=new["version"]))
        return tree

    @mock.patch.dict(native.NATIVE_PARTS, {"native-demo": "demo"})
    def test_a_parts_newer_version_is_in_index3_alone(self):
        without, out = self.built(self.part(newer=False)), self.built(self.part())
        for name in ("index.json", "index2.json", "icons2.bin"):   # so 0.5.0-alpha.1 boards go on with 1.0.0
            self.assertEqual(read(os.path.join(without, name)), read(os.path.join(out, name)), name)
        rows = [self.index(out, n)["parts"] for n in (2, 3)]
        self.assertEqual([("1.0.0", "0.5.0-alpha.1"), ("1.0.1", "0.5.0-alpha.2")], [(r[0]["version"], r[0]["minFirmware"]) for r in rows])
        self.assertEqual(("native-demo", "demo", "native1", "native1"), tuple(rows[1][0][k] for k in ("id", "part", "uses", "runtime")))
        self.assertNotIn("moved", rows[1][0])
        self.assertNotIn("native-demo", [r["id"] for r in self.index(out)["apps"]])
        board = native.Board("0.5.0-alpha.2", trust=[self.xy])
        self.assertEqual(1, len(native.board_check(out, board, order=build.order)))
        self.assertIn("native-demo 1.0.1", native.board_check3(out, board, order=build.order)[0])
        with self.assertRaisesRegex(native.Refused, "needs firmware 0.5.0-alpha.2"):
            native.board_check3(out, native.Board("0.5.0-alpha.1", trust=[self.xy]), order=build.order)
        # a public release's floor never opens it to 0.5.0-alpha.1
        self.assertEqual("0.5.0-alpha.2", self.index(self.built(self.part(), floor="0.5.0"))["parts"][0]["minFirmware"])

    @mock.patch.dict(native.NATIVE_PARTS, {"native-demo": "demo"})
    def test_a_parts_newer_version_is_that_part_and_newer(self):
        self.refused(self.part(version="1.0.0"), "version must be above 1.0.0")
        self.refused(self.part(minFirmware="0.5.0-alpha.1"), "minFirmware must be above 0.5.0-alpha.1")
        self.refused(self.part(minFirmware="0.5.0"), "minFirmware must be above 0.5.0-alpha.1")
        self.refused(self.part(description="Another."), "description must be the part's own")
        self.refused(self.part(part=None), "part must be the part's own")
        self.refused(self.part(blob=code(self.other, version="1.0.1")), "not signed by the store's native key")
        look = self.calendar()
        look.write("Calendar Themes/High water/native/mooboard.json", "{}")
        self.refused(look, "only a part has a newer version", native=self.options(sdk_minor=5))
        held = self.part(record={"source": "native-apps/demo", "firmware": "a" * 40, "held": True})
        self.assertEqual("1.0.0", self.index(self.built(held))["parts"][0]["version"])
        self.refused(held, "is held", key=self.key)
        out = self.built(self.part())
        index = self.index(out)
        index["parts"][0]["minFirmware"] = "0.5.0"
        with open(os.path.join(out, "index3.json"), "w") as f:
            json.dump(index, f)
        with self.assertRaisesRegex(native.Refused, "newer version for index3.json's boards"):
            native.board_check3(out, self.board(), order=build.order)

    def calendar(self, minor=5, stack=1024, **changes):
        tree = self.tree(man={})
        man = {"format": 4, "id": "high-water", "name": "High water", "version": "1.0.0", "by": "mooboard", "description": "A look.",
               "category": build.CALENDARS, "runtime": "native1", "arch": "esp32s3", "minFirmware": "0.5.0", "boards": ["s3"]}
        man.update(changes)
        tree.app(build.CALENDARS, "High water", man, {})
        tree.write("Calendar Themes/High water/app.mbnp", code(self.key, app_id="high-water", minor=minor, stack=stack))
        return tree

    def test_a_calendar_theme_is_in_index3_alone(self):
        new = self.options(sdk_minor=5)
        without, out = self.built(self.tree(man={})), self.built(self.calendar(), native=new)
        for name in ("index.json", "index2.json", "icons2.bin"):
            self.assertEqual(read(os.path.join(without, name)), read(os.path.join(out, name)), name)
        index3, row = self.index(out), self.row(out, "high-water")
        self.assertNotIn("themes", index3)
        self.assertEqual(build.CALENDARS, index3["categories"][-1])
        self.assertEqual("high-water", index3["apps"][-1]["id"])
        self.assertEqual((build.CALENDARS, "native1", "native1", "calendar", "0.5.0"),
                         tuple(row[k] for k in ("category", "uses", "runtime", "theme", "minFirmware")))
        board = native.Board(trust=[self.xy], sdk=(1, 5))
        self.assertEqual(1, len(native.board_check3(out, board, order=build.order)))
        self.assertEqual([], native.board_check(out, board, order=build.order))
        with self.assertRaisesRegex(native.Refused, "sdk 1.5 is not one"):
            native.board_check3(out, self.board())
        self.refused(self.calendar(), "needs sdk 1.5", native=self.options())

    def test_a_calendar_theme_is_checked_as_a_look(self):
        new, board = self.options(sdk_minor=5), native.Board(trust=[self.xy], sdk=(1, 5))
        out = self.built(self.calendar(stack=board.stack_free), native=new)
        with self.assertRaisesRegex(native.Refused, "stack"):
            native.board_check3(out, board)
        plain_one = self.tree(man={})
        plain_one.app(build.CALENDARS, "Plain", plain(id="plain", name="Plain", category=build.CALENDARS, uses="plasma"), {})
        self.refused(plain_one, "a look is a native app")

        def told(name, change):
            out = self.built(self.calendar(), native=new)
            index = self.index(out, name)
            change(index, self.row(out, "high-water"))
            with open(os.path.join(out, "index%d.json" % name), "w") as f:
                json.dump(index, f)
            with self.assertRaises(native.Refused) as caught:
                (native.board_check if name == 2 else native.board_check3)(out, board)
            return str(caught.exception)
        self.assertIn("older boards list it", told(2, lambda i, row: i["apps"].append(row)))
        self.assertIn("not a look", told(2, lambda i, row: i.update(themes=[row])))
        self.assertIn("older boards show it", told(2, lambda i, row: i["categories"].append(build.CALENDARS)))
        self.assertIn("category is not the index's", told(3, lambda i, row: i["categories"].remove(build.CALENDARS)))
        self.assertIn("9 categories", told(3, lambda i, row: i["categories"].extend(["One more", "Two more"])))

    def test_no_index_has_more_categories_than_a_board_reads(self):
        self.assertLessEqual(len(build.CATEGORIES + build.LOOKS), build.CATEGORIES_MAX)
        with mock.patch.object(build, "CATEGORIES", build.CATEGORIES + ("One more", "Two more")):
            self.refused(self.calendar(), "9 categories", native=self.options(sdk_minor=5))

    def test_a_sheet_must_be_the_boards_key_table(self):
        level, colors = snake()["settings"]
        for settings, why in ((None, "settings has no colors, difficulty"), ([level], "settings has no colors"),
                              ([level, colors, dict(SPEED[0])], "settings has an unknown speed"),
                              ([dict(level, options=["Easy", "Hard"], default="Easy"), colors], "difficulty has 2 options"),
                              ([{"key": "difficulty", "type": "toggle", "label": "Difficulty", "default": True}, colors],
                               "difficulty is a toggle")):
            with self.subTest(why):
                man = {k: v for k, v in dict(moved(moved="snake"), settings=settings).items() if v is not None}
                self.assertIn(why, native.sheet_problem(man, build))
        self.assertIsNone(native.sheet_problem(moved(moved="snake"), build))
        # the fault found on a board: a live render's package made from the Store's own listing, which has none
        for app, uses in (("plasma", "plasma"), ("starfield", "starfield"), ("life", "life")):
            self.assertIn("settings has no", native.sheet_problem({"moved": uses}, build), app)
        self.assertIsNone(native.sheet_problem({"moved": "nightcity"}, build))   # it has none to bring

    def test_the_sheet_is_in_the_tables_order_with_its_counts(self):
        level, colors = snake()["settings"]
        self.refused(self.tree(man=moved(settings=[colors, level])), "settings are in the order colors, difficulty")
        rows = lambda chars: [{"key": "label", "type": "text", "label": "Label", "default": "Count", "max": chars}]
        controls = [{"key": k, "type": "button", "label": k} for k in ("add", "reset", "done")]
        count = {"key": "count", "type": "stepper", "label": "Count", "min": 0, "max": 9}
        tally = {"moved": "tally", "settings": rows(12), "controls": [count] + controls}
        self.assertIsNone(native.sheet_problem(tally, build))
        self.assertIn("label takes 8", native.sheet_problem(dict(tally, settings=rows(8)), build))
        self.assertIn("controls are in the order add", native.sheet_problem(dict(tally, controls=controls + [count]), build))
        items = {"moved": "wheel", "controls": [{"key": "items", "type": "list", "max": 6}, {"key": "spin", "type": "button"}]}
        self.assertIn("items takes 6", native.sheet_problem(items, build))

    def test_the_packages_sheet_counts_and_never_the_old_listings(self):
        """0.4 boards go on with the listing, whatever it has"""
        for listed in (None, snake()["settings"][:1]):
            out = self.built(self.tree(app=snake(settings=listed)))
            with zipfile.ZipFile(os.path.join(out, "snake-2.0.0.mooboard")) as z:
                self.assertEqual(snake()["settings"], json.loads(z.read("mooboard.json"))["settings"])
            with zipfile.ZipFile(os.path.join(out, "snake-1.2.0.mooboard")) as z:
                self.assertEqual(listed, json.loads(z.read("mooboard.json")).get("settings"))

    def test_a_moved_apps_sheet_is_checked_as_any_apps(self):
        level, colors = snake()["settings"]
        self.refused(self.tree(man=moved(settings=[dict(level, label="Start again when it settles"), colors])), "24 characters")
        self.refused(self.tree(man=moved(settings=[dict(level, default="Nope"), colors])), "Games/Snake/native")
        self.refused(self.tree(man=moved(controls=[{"key": "x"}])), "Games/Snake/native")

    def test_the_finished_package_is_read_once_more(self):
        whole = native.manifest_bytes
        bare = lambda man: whole({k: v for k, v in man.items() if k != "settings"})
        with mock.patch.object(native, "manifest_bytes", bare):
            self.refused(self.tree(), "snake-2.0.0.mooboard: settings has no colors, difficulty")

    def test_a_build_and_the_board_check_refuse_a_sheet_that_differs(self):
        self.refused(self.tree(app=snake(settings=None), man=moved(settings=None)), "settings has no colors, difficulty")
        out = self.built(self.tree())   # changed after the build, as a Store built another way would have it
        with mock.patch.object(native, "sheet_problem", return_value="settings has no colors"), \
                self.assertRaises(native.Refused) as caught:
            native.board_check3(out, self.board())
        self.assertIn("snake: settings has no colors", str(caught.exception))

    def test_pack_takes_the_sheet_of_the_native_package(self):
        firmware = os.path.join(self.tree().root, "firmware")
        os.makedirs(firmware)
        man = moved(moved="snake")
        for spec, why in (({k: v for k, v in man.items() if k != "settings"}, "settings is not the one in"),
                          (dict(man, controls=[]), "controls is not the one in")):
            with mock.patch.object(native, "firmware_sha", return_value=("a" * 40, spec)), \
                    self.assertRaises(native.Refused) as caught:
                native.build_source(man, {"source": "native-apps/snake"}, "Games/Snake/native",
                                    native.Options(trust=[self.xy], firmware=firmware, key=self.key, sdk_minor=4))
            self.assertIn(why, str(caught.exception))

    def test_the_key_table_is_the_firmwares(self):
        path = os.path.join(FIRMWARE, "lib/pw_model/src/pw_model/store/Keys.h")
        text = read(path).decode() if os.path.isfile(path) else ""
        if "kEarlyKeys" not in text:
            self.skipTest("no firmware with kEarlyKeys here")
        arrays = {name: {key: (kind.lower(), int(n)) for key, kind, n in re.findall(r'\{"(\w+)", KeyType::(\w+), (\d+)\}', body)}
                  for name, body in re.findall(r"inline constexpr Key (k\w+)\[\] = \{(.*?)\};", text, re.S)}
        for table, name in ((build.RENDERER_KEYS, "kRendererKeys"), (build.EARLY_KEYS, "kEarlyKeys")):
            rows = re.search(name + r"\[\] = \{(.*?)\n\};", text, re.S).group(1)
            theirs = {uses: (arrays[s], arrays[c]) for uses, s, c in re.findall(
                r'\{"(\w+)",[^{}]*?keys::(\w+),\s*\d+,\s*keys::(\w+),\s*\d+\}', rows)}
            self.assertEqual(theirs, {uses: (row["settings"], row["controls"]) for uses, row in table.items()})

    def test_an_app_whose_settings_were_the_boards_brings_them(self):
        tree = Tree(self)
        sheet_of = SPEED + [{"key": "palette", "type": "choice", "label": "Colors", "default": "Sunset",
                             "options": ["Sunset", "Ocean", "Neon", "Aurora"]}]
        plasma = plain(id="plasma", name="Plasma", category="Ambiance", uses="plasma", description="Soft waves of color.")
        tree.app("Ambiance", "Plasma", plasma, {})
        man = {k: v for k, v in moved(id="plasma", name="Plasma", category="Ambiance", description="Soft waves of color.",
                                      settings=sheet_of).items()}
        tree.write("Ambiance/Plasma/native/mooboard.json", json.dumps(man))
        tree.write("Ambiance/Plasma/native/app.mbnp", code(self.key, app_id="plasma", version="2.0.0", minor=4))
        out = self.built(tree)
        with zipfile.ZipFile(os.path.join(out, "plasma-2.0.0.mooboard")) as z:
            self.assertEqual(sheet_of, json.loads(z.read("mooboard.json"))["settings"])
        tree.write("Ambiance/Plasma/native/mooboard.json", json.dumps(dict(man, settings=[{"key": "speed"}])))
        self.refused(tree, "Ambiance/Plasma/native")

    # ---- the Store's own line ------------------------------------------------------------------------------------------

    def test_a_new_line_is_in_index3_and_no_package_changes(self):
        tree = self.tree()
        out = self.built(tree)
        before = {name: read(os.path.join(out, name)) for name in os.listdir(out)}
        tree.write("words.json", json.dumps({"snake": "A snake hunts apples.", "prayer": "Aarti words, on time."}))
        self.built(tree)
        for name, body in before.items():
            if name != "index3.json":
                self.assertEqual(body, read(os.path.join(out, name)), name)
        was, now = json.loads(before["index3.json"]), self.index(out)
        self.assertEqual({"snake": "A snake hunts apples.", "prayer": "Aarti words, on time."}, {r["id"]: r.pop("about") for r in now["apps"]})
        self.assertEqual(was, now)   # "description" too, which boards hold to the package's
        self.assertEqual(1, len(native.board_check3(out, self.board())))

    def test_a_line_may_wait_with_a_held_look(self):
        tree = self.tree(man={})
        tree.app(build.THEMES, "Neon glow", {
            "format": 4, "id": "neon-glow", "name": "Neon glow", "version": "1.0.0", "by": "mooboard", "description": "A look.",
            "category": build.THEMES, "runtime": "native1", "arch": "esp32s3", "minFirmware": "0.5.0", "boards": ["s3"]}, {})
        tree.write("Music Themes/Neon glow/native.json", '{"source": "native-apps/neon-glow", "held": true}')
        tree.write("words.json", json.dumps({"neon-glow": "Words in neon."}))
        self.assertNotIn("neon-glow", [r["id"] for r in self.index(self.built(tree))["apps"]])

    def test_the_lines_are_short_and_for_apps_that_are_here(self):
        for words, why in (({"nope": "A line."}, "nope is no app here"), ({"snake": "x" * 81}, "1 to 80"), ({"snake": ""}, "1 to 80"),
                           ([], "no app here")):
            tree = self.tree()
            tree.write("words.json", json.dumps(words))
            self.refused(tree, why)
        tree = self.tree()
        tree.write("words.json", json.dumps({"snake": snake()["description"]}))
        self.assertNotIn("about", self.row(self.built(tree)))   # the same line is not said twice

    # ---- signed, and checked as a board reads it ---------------------------------------------------------------------

    def test_index3_is_signed_by_the_catalog_key(self):
        out = self.built(self.tree(), key=self.key)
        public, der = os.path.join(out, "public.pem"), os.path.join(out, "index3.der")
        openssl("ec", "-in", self.key, "-pubout", "-out", public)
        openssl("base64", "-d", "-A", "-in", os.path.join(out, "index3.sig"), "-out", der)
        check = subprocess.run(["openssl", "dgst", "-sha256", "-verify", public, "-signature", der,
                                os.path.join(out, "index3.json")], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.assertEqual(0, check.returncode)

    def test_bundle3_is_the_signed_files_in_their_order(self):
        out = self.built(self.tree(), key=self.key)
        body = read(os.path.join(out, "bundle3.bin"))
        self.assertTrue(body.startswith(b"MBCAT3\n"))
        at = 7
        for name in ("index3.json", "index3.sig", "icons3.bin", "cores.json", "cores.sig"):
            want = read(os.path.join(out, name))
            head = b"%s %d\n" % (name.encode(), len(want))
            self.assertEqual(head + want, body[at:at + len(head) + len(want)], name)
            at += len(head) + len(want)
        self.assertEqual(at, len(body))   # nothing after the last one
        # an unsigned build has none, and takes an older one away
        self.assertFalse(os.path.exists(os.path.join(self.built(self.tree()), "bundle3.bin")))
        tree = self.tree()
        tree.build(native=self.options(), key=self.key)
        self.assertFalse(os.path.exists(os.path.join(tree.build(native=self.options()), "bundle3.bin")))

    def test_the_board_check_finds_what_changed_after_the_build(self):
        tree = self.tree(files={"words.bin": b"abc"})
        for change, words in ((lambda r: r.update(uses="snake"), "uses"),
                              (lambda r: r.pop("moved"), "moved"),
                              (lambda r: r.update(moved=True), "moved"),
                              (lambda r: r.update(moved="tally"), "moved"),
                              (lambda r: r.update(sdk="1.4"), "sdk"),
                              (lambda r: r.update(arch="esp32s3"), "arch"),
                              (lambda r: r.update(files=[]), "files"),
                              (lambda r: r.update(boards=["s3", "p4"]), "boards"),
                              (lambda r: r.pop("use"), "use"),
                              (lambda r: r.update(version="1.2.0"), "file")):
            out = self.built(tree)
            index3 = self.index(out)
            change([r for r in index3["apps"] if r["id"] == "snake"][0])
            with open(os.path.join(out, "index3.json"), "w") as f:
                json.dump(index3, f)
            with self.subTest(words), self.assertRaises(native.Refused) as caught:
                native.board_check3(out, self.board())
            self.assertIn(words, str(caught.exception))
        out = self.built(tree)
        index3 = self.index(out)
        index3["apps"] = [r for r in index3["apps"] if r["id"] != "prayer"]
        with open(os.path.join(out, "index3.json"), "w") as f:
            json.dump(index3, f)
        with self.assertRaises(native.Refused) as caught:
            native.board_check3(out, self.board())
        self.assertIn("not the apps index2.json has", str(caught.exception))


class NewAppTest(NativeCase):
    """an app or a scene that was never built in, for boards from 0.5.1 on"""
    BASE = "Ambiance/Koi Pond/"
    FISH = {"key": "fish", "type": "choice", "label": "Fish", "default": "Some", "options": ["A few", "Some", "Many"]}
    PLAY = {"key": "play", "type": "send", "label": "Play"}

    def scene(self, minor=4, **changes):
        man = dict({"format": 4, "id": "koi-pond", "name": "Koi Pond", "version": "1.0.0", "by": "mooboard",
                    "description": "Big koi.", "category": "Ambiance", "runtime": "native1", "arch": "esp32s3",
                    "minFirmware": "0.5.1", "boards": ["s3"], "settings": [self.FISH]}, **changes)
        man = {k: v for k, v in man.items() if v is not None}
        tree = Tree(self)
        tree.app(man["category"], man["name"], man, {})
        tree.write("%s/%s/app.mbnp" % (man["category"], man["name"]), code(self.key, app_id=man["id"], minor=minor))
        return tree

    def radio(self, **changes):
        return self.scene(**dict(dict(id="radio", name="Radio", category="Lifestyle", minor=7, requires=["speaker"],
                                      input=["keys"], controls=[self.PLAY]), **changes))

    def lists(self, out):
        return [json.loads(read(os.path.join(out, "index%s.json" % n))) for n in ("", "2", "3")]

    def test_index3_alone_lists_it(self):
        for tree, app_id, sdk in ((self.scene(), "koi-pond", "1.4"), (self.scene(minor=6), "koi-pond", "1.6"),
                                  (self.radio(), "radio", "1.7")):
            out = self.built(tree)
            one, two, three = self.lists(out)
            self.assertFalse([r for r in one["apps"] + two["apps"] if r["id"] == app_id])
            self.assertFalse([r for r in three["apps"] if r["id"] == app_id])   # or 0.5.0's Store dims it
            row = next(r for r in three["newer"] if r["id"] == app_id)
            self.assertEqual(("native1", "native1", "0.5.1", None), (row["uses"], row["runtime"], row["minFirmware"], row.get("moved")))
            self.assertEqual(["speaker"] if app_id == "radio" else None, row.get("requires"))
            with zipfile.ZipFile(os.path.join(out, row["file"])) as z:
                man = json.loads(z.read("mooboard.json"))
            self.assertEqual((sdk, [self.FISH]), (man["sdk"], man["settings"]))
            passed = native.board_check3(out, native.Board("0.5.1", trust=[self.xy]), order=build.order)
            self.assertIn("%s 1.0.0" % app_id, " ".join(passed))
            passed = native.board_check3(out, native.Board("0.5.0", trust=[self.xy]), order=build.order)
            self.assertNotIn("%s 1.0.0" % app_id, " ".join(passed))

    def test_the_older_lists_are_the_same_without_it(self):
        with_it, without = self.built(self.scene()), self.built(Tree(self))
        for name in ("index.json", "index2.json", "icons2.bin"):
            self.assertEqual(read(os.path.join(without, name)), read(os.path.join(with_it, name)), name)

    def test_what_is_refused(self):
        for tree, words in ((self.scene(minor=8), "needs sdk 1.8"), (self.scene(minFirmware="0.5.0"), "needs minFirmware 0.5.1"),
                            (self.scene(id="dune"), "was built in"), (self.scene(controls=[self.PLAY]), "settings alone"),
                            (self.scene(requires=["speaker"]), "settings alone"),
                            (self.radio(requires=["horn"]), "requires must be"), (self.radio(input=["wheel"]), "input must be"),
                            (self.radio(controls=[dict(self.PLAY, arg=1)]), "only its own fields"),
                            (self.scene(minor=6, settings=None, minFirmware="0.5.0", category="Lifestyle"), "sdk 1.6 needs minFirmware 0.5.1")):
            self.refused(tree, words)

    def test_an_app_built_in_once_has_no_send(self):
        with self.assertRaisesRegex(build.Refused, "button, stepper, readout or list"):
            build.check_controls([self.PLAY], [], "here")


class NewerLuaTest(NativeCase):
    """a Lua app's version for newer boards, beside the one 0.5.0 runs"""
    MAN = {"format": 3, "id": "planes", "name": "Planes", "version": "2.0.0", "by": "mooboard", "description": "Planes.",
           "category": "Tools", "runtime": "lua54", "minFirmware": "0.5.0", "boards": ["s3", "p4"]}
    LUA = "return {frame=function(ctx) screen.clear(0) end}"

    def tree(self, inner=True, **changes):
        tree = Tree(self)
        for folder, man in (("Tools/Planes/", self.MAN), ("Tools/Planes/newer/", dict(self.MAN, **dict({"version": "2.1.0", "minFirmware": "0.5.1"}, **changes)))):
            if inner or "newer" not in folder:
                tree.write(folder + "mooboard.json", json.dumps(man))
                tree.write(folder + "app.lua", self.LUA)
        return tree

    def test_each_board_has_the_one_it_can_run(self):
        out, before = self.built(self.tree()), self.built(self.tree(inner=False))
        for name in ("index.json", "index2.json", "icons2.bin"):
            self.assertEqual(read(os.path.join(before, name)), read(os.path.join(out, name)), name)
        three, was = (json.loads(read(os.path.join(d, "index3.json"))) for d in (out, before))
        own, [new] = next(r for r in three["apps"] if r["id"] == "planes"), three["newer"]
        self.assertEqual([r["version"] for r in was["apps"] if r["id"] == "planes"], ["2.0.0"])
        self.assertEqual([(r["version"], r["minFirmware"], r["runtime"]) for r in (own, new)],
                         [("2.0.0", "0.5.0", "lua"), ("2.1.0", "0.5.1", "lua")])
        for row in (own, new):
            self.assertEqual(hashlib.sha256(read(os.path.join(out, row["file"]))).hexdigest(), row["sha256"])
        native.board_check3(out, self.board(), order=build.order)

    def test_an_app_that_needs_more_than_everyone_has_is_hidden(self):
        """0.5.0's Store would dim it, so it is in "newer" alone, and the older boards' lists are as without it"""
        tree, bare = Tree(self), Tree(self)
        for t in (tree, bare):
            t.write("Tools/Planes/mooboard.json", json.dumps(self.MAN)); t.write("Tools/Planes/app.lua", self.LUA)
        tree.write("Tools/Boats/mooboard.json", json.dumps(dict(self.MAN, id="boats", name="Boats", version="1.0.0", minFirmware="0.5.1")))
        tree.write("Tools/Boats/app.lua", self.LUA)
        out, before = self.built(tree), self.built(bare)
        for name in ("index.json", "index2.json"):
            rows = [json.loads(read(os.path.join(d, name)))["apps"] for d in (before, out)]
            self.assertEqual(rows[0], rows[1], name)
        three = json.loads(read(os.path.join(out, "index3.json")))
        self.assertNotIn("boats", [r["id"] for r in three["apps"]])
        self.assertEqual([("boats", "1.0.0", "0.5.1")], [(r["id"], r["version"], r["minFirmware"]) for r in three["newer"]])
        self.assertTrue(os.path.isfile(os.path.join(out, "boats-1.0.0.mooboard")))
        native.board_check3(out, self.board(), order=build.order)

    def test_a_pre_release_minimum_everyone_has_stays_listed(self):
        """0.5.0 is past 0.5.0-alpha.3, as Mercury's and Night Train's ask"""
        self.assertFalse(build.waits_for_newer("0.5.0-alpha.3")); self.assertFalse(build.waits_for_newer("0.5.0"))
        self.assertTrue(build.waits_for_newer("0.5.1")); self.assertTrue(build.waits_for_newer("0.5.1-alpha.1"))

    def test_what_is_refused(self):
        for changes, words in ((dict(id="plane"), "id must be the app's own"), (dict(version="2.0.0"), "version must be above 2.0.0"),
                               (dict(minFirmware="0.5.0"), "minFirmware must be above"), (dict(boards=["s3"]), "boards must be the app's own")):
            self.refused(self.tree(**changes), words)


if __name__ == "__main__":
    unittest.main()
