"""Clock faces as data (the firmware's docs/face-packages.md): packed by the firmware's own kit, in index3.json alone"""
import contextlib
import hashlib
import importlib.util
import io
import json
import os
import re
import shutil
import struct
import sys
import tempfile
import types
import unittest
import unittest.mock as mock
import zipfile
import zlib

BUILDER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.dirname(BUILDER)
sys.path.insert(0, BUILDER)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402
import faces  # noqa: E402
import native  # noqa: E402
from test_build import Tree, manifest, read  # noqa: E402
from test_looks import git  # noqa: E402
from test_native import new_key  # noqa: E402

FIRMWARE = os.environ.get("PW_FACE_FIRMWARE") or os.environ.get("PW_FIRMWARE") or \
    os.path.join(os.path.dirname(REPO), "v050-face-packages")
KIT = os.path.isfile(os.path.join(FIRMWARE, "tools", "faces", "build.py")) and \
    all(importlib.util.find_spec(n) for n in ("numpy", "PIL"))
# the first eight on the owner's page, the fourteen of 0.5.0-alpha.3, and Make a Face, the only ones offered
SPOTTED = {"mercury": 2, "ribbon": 2, "clay": 2, "night-train": 1}   # how many spots 1.1.0 has
# what 0.5.1's boards get: the version, how many settings, and what it takes
BOTH = ["seconds", "color"]
ASKED = {"candle": ("1.1.0", 2, BOTH[:1]), "night-train": ("1.2.0", 2, BOTH[:1]), "overprint": ("1.1.0", 2, BOTH[:1]), "mercury": ("1.2.0", 2, BOTH),
         **{k: ("1.1.0", 2, BOTH) for k in ("card", "citrus", "cross-stitch", "high-tide", "night-windows", "poster")}}
OFFERED = {"bloom": "Bloom", "high-tide": "High Tide", "cut-out": "Cut Out", "wet-paint": "Wet Paint", "citrus": "Citrus",
           "brush-ink": "Ink", "cross-stitch": "Cross Stitch", "sun-print": "Sun Print", "overprint": "Overprint",
           "poster": "Poster", "paper-stack": "Paper Stack", "prism": "Prism", "loupe": "Loupe", "card": "Card",
           "candle": "Candle", "night-train": "Night Train", "clay": "Clay", "long-shadow": "Long Shadow",
           "made": "Make a Face", "ribbon": "Ribbon", "mercury": "Mercury", "stained-glass": "Stained Glass", "night-windows": "Night Windows"}


def data(body=b"lines", unpacked=None, packed=None, magic=b"MBFC", fmt=1, level=1):
    """a face file's header over a stream + the board's own checker is not asked here"""
    stream = zlib.compress(body)
    return magic + struct.pack("<HHII", fmt, level, len(body) if unpacked is None else unpacked,
                               len(stream) if packed is None else packed) + stream


def man(**changes):
    return manifest(**dict(dict(id="star-clock", name="Star Clock", category="Clock Faces", uses="face",
                                description="The time in stars.", minFirmware="0.5.0"), **changes))


class FacesTest(unittest.TestCase):
    BASE = "Clock Faces/Star Clock/"

    def tree(self, body=None, record=True, files=None, waiting="", **changes):
        body = data() if body is None else body
        tree = Tree(self)
        tree.write("faces-firmware.txt", "a" * 40 + "\n")
        tree.app("Clock Faces", "Star Clock", man(**changes), dict({"face.bin": body}, **(files or {})))
        if record:
            tree.write(self.BASE + "face.json", json.dumps(record if isinstance(record, dict) else {
                "source": "clock-faces/star-clock", "firmware": "a" * 40, "sha256": hashlib.sha256(body).hexdigest()}))
        if waiting:
            tree.write("waiting.txt", waiting)
        return tree

    def refused(self, tree, words):
        with self.assertRaises(build.Refused) as caught:
            tree.build()
        self.assertIn(words, str(caught.exception))

    def index(self, out, n=3):
        return json.loads(read(os.path.join(out, "index%s.json" % n)))

    # ---- where it stands ------------------------------------------------------------------------------------------

    def test_a_face_is_in_index3_alone(self):
        out, before = self.tree().build(), Tree(self).build()
        row = {r["id"]: r for r in self.index(out)["apps"]}["star-clock"]
        self.assertEqual(("face", "clock", "Clock Faces", "0.5.0"),
                         tuple(row[k] for k in ("uses", "theme", "category", "minFirmware")))
        self.assertFalse({"runtime", "moved", "use", "settings"} & set(row))
        for name in ("index.json", "index2.json", "icons2.bin", "cores.json"):   # all an older board or app reads
            self.assertEqual(read(os.path.join(before, name)), read(os.path.join(out, name)), name)
        self.assertEqual([], native.board_check3(out))

    def test_its_package_is_three_files_and_no_code(self):
        out = self.tree().build()
        with zipfile.ZipFile(os.path.join(out, "star-clock-1.0.0.mooboard")) as z:
            self.assertEqual(["mooboard.json", "icon.png", "data/face.bin"], z.namelist())
            self.assertEqual(data(), z.read("data/face.bin"))
            self.assertEqual("face", json.loads(z.read("mooboard.json"))["uses"])
        for path in ("app.mbnp", "app.lua", "native/app.mbnp", "native.json"):
            tree = self.tree()
            tree.write(self.BASE + path, "x")
            self.refused(tree, "is not part of")
        for name in ("more.bin", "list.json"):
            self.refused(self.tree(files={name: b"{}"}), "data/face.bin alone")

    def test_it_takes_plain_fields_alone(self):
        self.refused(self.tree(settings=[]), "settings are one to four choices")
        for field, value, why in (("api", 1, "api"), ("cores", {"font-nunito": "^1.0.0"}, "cores"), ("lights", {}, "light"),
                                  ("controls", [], "controls")):
            self.refused(self.tree(**{field: value}), why)
        self.refused(self.tree(minFirmware="0.4.10"), "minFirmware 0.5.0")
        tree = Tree(self)
        tree.app("Tools", "Star Clock", man(category="Tools"), {"face.bin": data()})
        self.refused(tree, "a face is a Clock Faces app")

    PAPER = {"key": "paper", "type": "choice", "label": "Paper", "default": "Cream", "options": ["Cream", "Mint"]}

    def test_settings_and_takes_are_the_boards(self):
        """what 0.5.1 reads: one to four choices, and the seconds, the color, or both, on a level 3 file"""
        body, good = data(level=3), dict(minFirmware="0.5.1", settings=[self.PAPER], takes=["seconds", "color"])
        row = next(r for r in self.index(self.tree(body, **good).build())["newer"] if r["id"] == "star-clock")   # a new one for 0.5.1
        self.assertEqual("0.5.1", row["minFirmware"])
        self.assertFalse({"settings", "takes"} & set(row))   # in the package alone, as spots are
        self.tree(body, minFirmware="0.5.1", takes=["seconds"]).build()
        for changes, why in ((dict(minFirmware="0.5.0"), "need minFirmware 0.5.1"),
                             (dict(takes=["color", "seconds"]), "takes is"), (dict(takes=[]), "takes is"), (dict(takes=["sound"]), "takes is"),
                             (dict(settings=[{"key": "a", "type": "toggle", "label": "A", "default": True}]), "one to four choices"),
                             (dict(settings=[dict(self.PAPER, key="k%d" % n) for n in range(5)]), "one to four choices"),
                             (dict(settings=[dict(self.PAPER, default="Plaid")]), "hold the default"),
                             (dict(settings=[dict(self.PAPER, default="1", options=list("123456789"))]), "2 to 8 words"),   # as the board refuses
                             (dict(settings=[dict(self.PAPER, options=["Cream", ""])]), "1 to 16 characters"),
                             (dict(settings=[dict(self.PAPER, options=["Cream", "x" * 17])]), "1 to 16 characters"),
                             (dict(settings=[dict(self.PAPER, key="k" * 17)]), "16 at most"),
                             (dict(settings=[self.PAPER, self.PAPER]), "twice")):
            self.refused(self.tree(body, **dict(good, **changes)), why)
        self.refused(self.tree(**good), "is level 3, and this one is 1")
        self.refused(self.tree(body, minFirmware="0.5.1"), "is level 3, and this one is 3")

    # ---- the file ---------------------------------------------------------------------------------------------------

    def test_the_limits(self):
        big = data(os.urandom(256 * 1024))
        self.refused(self.tree(big), "over 256 KB")
        self.refused(self.tree(data(unpacked=1024 * 1024 + 1)), "over 1 MB unpacked")
        self.refused(self.tree(data(magic=b"MBNP")), "not a clock face")
        self.refused(self.tree(data(packed=3)), "not a clock face")
        self.refused(self.tree(data(level=faces.LEVEL + 1)), "a newer player")
        self.refused(self.tree(b"MBFC"), "not a clock face")

    def test_only_a_file_the_firmwares_checker_passed(self):
        """face.json is written by pack, once the firmware's own player has opened and played this very file"""
        self.refused(self.tree(record=False), "face.json is missing")
        self.refused(self.tree(record={"source": "clock-faces/star-clock", "firmware": "a" * 40, "sha256": "0" * 64}),
                     "not the file the firmware's checker passed")
        self.refused(self.tree(record={"source": "x"}), "face.json is")

    # ---- the firmware it is built from -------------------------------------------------------------------------------

    KIT = """
import json, pathlib
def spec(app_id): return json.loads(pathlib.Path(__file__ + ".json").read_text())
class Face:
    def __init__(self, body): self.body = body
    def bytes(self): return self.body
def names(): return ["star-clock"]
def face(app_id): return Face(pathlib.Path(__file__ + ".bin").read_bytes())
def icon(app_id, body): return pathlib.Path(__file__ + ".png").read_bytes()
"""

    def make(self, repo, body, icon, **spec):
        """a firmware repo whose kit makes this face"""
        spec = json.dumps(dict({"id": "star-clock", "name": "Star Clock", "version": "1.0.0"}, **spec)).encode()
        os.makedirs(os.path.join(repo, "tools", "faces"), exist_ok=True)
        for name, text in (("build.py", self.KIT.encode()), ("build.py.bin", body), ("build.py.png", icon), ("build.py.json", spec)):
            with open(os.path.join(repo, "tools", "faces", name), "wb") as f:
                f.write(text)

    def commit(self, repo):
        git(repo, "add", "-A")
        git(repo, "commit", "-qm", "x")
        return git(repo, "rev-parse", "HEAD")

    def test_a_face_packed_at_another_commit_stops_every_build(self):
        tree = self.tree()
        tree.write("faces-firmware.txt", "b" * 40)
        self.refused(tree, "Clock Faces/Star Clock is built at aaaaaaaaa, and faces-firmware.txt names bbbbbbbbb")
        tree.write("faces-firmware.txt", "b" * 9)
        self.refused(tree, "one whole commit")
        os.remove(os.path.join(tree.root, "faces-firmware.txt"))
        self.refused(tree, "faces-firmware.txt is missing")
        # an earlier release's stays only beside a newer one
        tree.write("faces-firmware.txt", "b" * 40 + "\n" + "a" * 40 + "\n")
        self.refused(tree, "Clock Faces/Star Clock is built at aaaaaaaaa")
        both = self.newer()
        both.write("faces-firmware.txt", "b" * 40 + "\n" + "a" * 40 + "\n")
        self.refused(both, "Clock Faces/Star Clock/newer is built at aaaaaaaaa")
        record = json.loads(read(os.path.join(both.root, self.BASE, "newer", "face.json")))
        both.write(self.BASE + "newer/face.json", json.dumps(dict(record, firmware="b" * 40)))
        both.build()

    def test_a_signed_build_makes_every_face_again(self):
        body, repo, keys = data(), tempfile.mkdtemp(), tempfile.mkdtemp()
        for folder in (repo, keys):
            self.addCleanup(shutil.rmtree, folder)
        icon, key = read(os.path.join(self.tree(body).root, self.BASE, "icon.png")), new_key(keys)
        git(repo, "init", "-q")
        with open(os.path.join(repo, ".gitignore"), "w") as f:
            f.write("__pycache__/\n")   # as the firmware's
        self.make(repo, body, icon)
        sha = self.commit(repo)

        def tree(sha=sha, waiting=""):
            out = self.tree(body, record={"source": "clock-faces/star-clock", "firmware": sha,
                                          "sha256": hashlib.sha256(body).hexdigest()}, waiting=waiting)
            out.write("faces-firmware.txt", sha)
            return out

        def signed(tree, firmware=repo):
            with mock.patch.dict(os.environ, {"PW_FIRMWARE": firmware}):
                return tree.build(key=key)

        def refused(words, *args):
            with self.assertRaises(build.Refused) as caught:
                signed(*args)
            self.assertIn(words, str(caught.exception))
        self.assertIn("star-clock", [r["id"] for r in self.index(signed(tree()))["apps"]])
        tree().build()   # an unsigned one needs no firmware
        refused("give --firmware or PW_FIRMWARE", tree(), "")
        # faster drawing lands: the checkout has moved on from the pin, and a face that only had its record moved on is
        # caught by its bytes, offered or not
        self.make(repo, data(b"faster lines"), icon)
        refused("changes in the faces or their kit", tree())
        later = self.commit(repo)
        refused("the firmware repo is at %s, and faces-firmware.txt names %s" % (later[:9], sha[:9]), tree())
        refused("Star Clock/data/face.bin is not the one the pinned firmware makes", tree(later))
        refused("Star Clock/data/face.bin is not the one the pinned firmware makes", tree(later, waiting="star-clock"))
        self.make(repo, body, icon + b"x")
        refused("Star Clock/icon.png is not the one", tree(self.commit(repo)))
        # the firmware's face moved on to spots, and this one has none
        self.make(repo, body, icon, version="1.1.0", **self.SPOTS)
        later = self.commit(repo)
        refused('Star Clock: version is "1.1.0" in the pinned firmware, not "1.0.0"', tree(later))
        both = self.newer(body)
        for name in ("", "newer/"):
            both.write(self.BASE + name + "face.json", json.dumps({"source": "clock-faces/star-clock", "firmware": later,
                                                                   "sha256": hashlib.sha256(body).hexdigest()}))
        both.write("faces-firmware.txt", later)
        self.assertEqual("1.1.0", self.index(signed(both))["newer"][0]["version"])
        old = dict(man(version="1.1.0", minFirmware="0.5.0-alpha.3"), spots=[{"key": "topRight", "box": [104, 0, 24, 9]}], slide=9)
        both.write(self.BASE + "newer/mooboard.json", json.dumps(old))
        refused("Star Clock/newer: spots is", both)
        # packing it again takes where they are from the firmware, and nothing else of its words
        made = types.SimpleNamespace(stats={"body": 1})
        kit = faces.kit(repo)
        kit.walk, face = lambda body: (1.0, 0, 1.0), kit.face
        kit.face = lambda app_id: types.SimpleNamespace(bytes=face(app_id).bytes, stats=made.stats)
        with mock.patch.object(faces, "kit", lambda firmware: kit):
            faces.pack(self.BASE + "newer", repo, build, both.root)
        self.assertEqual(dict(old, **self.SPOTS), json.loads(read(os.path.join(both.root, self.BASE, "newer", "mooboard.json"))))
        signed(both)

    # ---- a version for newer boards ----------------------------------------------------------------------------------

    SPOTS = {"spots": [{"key": "topRight", "box": [101, 2, 26, 9]}, {"key": "bottomRight", "box": [101, 21, 26, 9], "dark": True}],
             "slide": 10}

    def newer(self, body=None, **changes):
        """a face at 1.0.0 with 1.1.0 beside it"""
        body, own = data(b"newer lines") if body is None else body, data()
        tree = self.tree(own)
        new = dict(man(version="1.1.0", minFirmware="0.5.0-alpha.3"), **dict(self.SPOTS, **changes))
        tree.write(self.BASE + "newer/mooboard.json", json.dumps({k: v for k, v in new.items() if v is not None}))
        tree.write(self.BASE + "newer/icon.png", read(os.path.join(tree.root, self.BASE, "icon.png")))
        tree.write(self.BASE + "newer/data/face.bin", body)
        tree.write(self.BASE + "newer/face.json", json.dumps({"source": "clock-faces/star-clock", "firmware": "a" * 40,
                                                              "sha256": hashlib.sha256(body).hexdigest()}))
        return tree

    def test_older_boards_keep_the_version_they_can_run(self):
        out, before = self.newer().build(), self.tree(data()).build()
        three, was = self.index(out), self.index(before)
        self.assertEqual(was["apps"], three["apps"])   # what 0.5.0-alpha.2 reads, row for row
        self.assertEqual(read(os.path.join(before, "star-clock-1.0.0.mooboard")), read(os.path.join(out, "star-clock-1.0.0.mooboard")))
        row, = three["newer"]
        self.assertEqual(("star-clock", "1.1.0", "0.5.0-alpha.3", "face", "clock", "star-clock-1.1.0.mooboard"),
                         tuple(row[k] for k in ("id", "version", "minFirmware", "uses", "theme", "file")))
        self.assertFalse({"spots", "slide"} & set(row))   # a box would be the sixth level, the last a board reads
        self.assertEqual([r for r in was if r != "apps"], [r for r in three if r not in ("apps", "newer")])
        self.assertNotIn("newer", self.index(before))
        with zipfile.ZipFile(os.path.join(out, row["file"])) as z:
            packed = json.loads(z.read("mooboard.json"))
        self.assertEqual(self.SPOTS, {k: packed[k] for k in ("spots", "slide")})
        self.assertEqual(["spots", "slide"], list(packed)[-2:])
        native.board_check3(out, native.Board(), order=build.order)
        # a release's floor never lets 0.5.0-alpha.2 in
        self.assertEqual("0.5.0-alpha.3", json.loads(read(os.path.join(self.newer().build(floor="0.5.0"), "index3.json")))["newer"][0]["minFirmware"])

    def test_a_new_line_is_on_both_versions(self):
        tree = self.newer()
        tree.write("words.json", json.dumps({"star-clock": "Stars tell the time."}))
        out = tree.build()
        three = self.index(out)
        self.assertEqual(["Stars tell the time."] * 2, [r["about"] for r in three["apps"] + three["newer"] if r["id"] == "star-clock"])
        native.board_check3(out, native.Board(), order=build.order)

    def test_a_newer_version_is_that_face_newer_and_for_later_boards(self):
        self.refused(self.newer(version="1.0.0"), "version must be above 1.0.0")
        self.refused(self.newer(minFirmware="0.5.0", spots=None, slide=None), "minFirmware must be 0.5.0-alpha.3 or later")
        self.refused(self.newer(minFirmware="0.5.0-alpha.2"), "spots need minFirmware 0.5.0-alpha.3")
        self.refused(self.newer(id="other-clock"), "face.json is")
        tree = self.newer()
        tree.write(self.BASE + "newer/listing/history.json", "[]")
        self.refused(tree, "newer/listing is not part of a clock face")
        out = self.newer().build()
        three = self.index(out)
        for change, why in ((lambda r: r.update(minFirmware="0.5.0"), "manifest's minFirmware"),
                            (lambda r: r.update(three["apps"][[a["id"] for a in three["apps"]].index("star-clock")]), "not a newer version")):
            index = json.loads(json.dumps(three))
            change(index["newer"][0])
            with open(os.path.join(out, "index3.json"), "w") as f:
                json.dump(index, f)
            with self.assertRaisesRegex(native.Refused, why):
                native.board_check3(out, native.Board(), order=build.order)

    # ---- what would make every board refuse the whole list ----------------------------------------------------------

    def rewritten(self, change):
        """a good dist whose index3.json was changed after the build, as native.py boardcheck finds it before a publish"""
        out = self.newer().build()
        index = self.index(out)
        change(index)
        with open(os.path.join(out, "index3.json"), "w") as f:
            json.dump(index, f)
        return out

    def refused_twice(self, words, tree=None, change=None, **patches):
        """at the build, and again in the finished files"""
        with mock.patch.multiple(build, **patches) if patches else contextlib.nullcontext():
            if tree is not None:
                self.refused(tree, words)
        out = self.newer().build() if change is None else self.rewritten(change)
        with mock.patch.multiple(build, **patches) if patches else contextlib.nullcontext():
            for check in (native.board_check, native.board_check3):
                with self.assertRaises((build.Refused, native.Refused)) as caught:
                    check(out, native.Board(), order=build.order)
                self.assertIn(words, str(caught.exception))

    def test_a_list_over_what_a_board_reads_is_refused_with_both_lists_in_it(self):
        out = self.newer().build()
        whole, icons = (os.path.getsize(os.path.join(out, name)) for name in ("index3.json", "icons3.bin"))
        with_one = os.path.getsize(os.path.join(self.tree(data()).build(), "index3.json"))
        self.assertLess(with_one, whole)
        with mock.patch.object(build, "INDEX3_CAP", whole):   # the last size a board takes
            self.newer().build()
        self.refused_twice("index3.json is %d bytes, over" % whole, self.newer(), INDEX3_CAP=whole - 1)   # its own rows alone fit
        self.refused_twice("icons3.bin is %d bytes, over" % icons, self.newer(), ICONS_CAP=icons - 1)
        self.assertEqual((192 * 1024, 192 * 1024, 150 * 1024, 6, 64), (build.INDEX2_CAP, build.INDEX3_CAP, build.INDEX_WARN, build.INDEX_LEVELS, build.NEWER_MAX))

    def test_a_list_near_the_limit_says_so_in_every_build(self):
        for warn, count in ((build.INDEX_WARN, 0), (100, 2)):
            notes, printed = [], io.StringIO()
            with mock.patch.object(build, "INDEX_WARN", warn):
                out = self.newer().build(say=notes.append)
                with contextlib.redirect_stdout(printed):
                    native.board_check(out, native.Board(), order=build.order)
            warned = [n for n in notes if n.startswith("warning: ")]
            self.assertEqual([count, count], [len(warned), printed.getvalue().count("warning: ")])
        self.assertRegex(warned[1], r"^warning: index3.json is \d+ KB, and boards refuse one over 192 KB$")

    def test_nothing_goes_past_the_levels_a_board_reads(self):
        self.assertEqual([0, 1, 1, 2, 6], [build.levels(v) for v in (1, {}, [], [[]], {"a": [{"s": [{"b": [1]}]}]})])
        box = {"spots": [{"key": "topRight", "box": [101, 2, 26, 9]}]}
        out = self.rewritten(lambda i: i["newer"][0].update(box))   # the sixth, which a board still reads
        native.board_check3(out, native.Board(), order=build.order)
        deep = {"spots": [{"key": "topRight", "box": [[101], 2, 26, 9]}]}
        self.refused_twice("index3.json: star-clock in newer goes past the 6 levels", change=lambda i: i["newer"][0].update(deep))
        self.refused_twice("index3.json: prayer in apps goes past the 6 levels", change=lambda i: i["apps"][0].update(deep))
        self.refused_twice("index3.json: a row in odd goes past the 6 levels", change=lambda i: i.update(odd={"a": [[[[[1]]]]]}))
        # and at the build, were a row ever to carry its spots
        row = build.index3_row
        with mock.patch.object(build, "index3_row", lambda *a: dict(row(*a), **deep)):
            self.refused(self.newer(), "goes past the 6 levels a board reads")

    def test_newer_is_for_apps_in_the_list_and_64_of_them(self):
        def more(count):
            def change(index):
                index["newer"] = [dict(index["newer"][0], version="1.1.%d" % n) for n in range(count)]
            return change
        self.refused_twice("star-moon is in newer and not in apps", change=lambda i: i["newer"][0].update(id="star-moon"))
        self.refused_twice("65 rows in newer, over the 64 a board reads", change=more(65))
        self.refused_twice("a version is in newer twice", change=lambda i: i["newer"].append(i["newer"][0]))
        self.refused_twice("newer, which is for clock faces and Lua apps alone so far", change=lambda i: i["newer"][0].update(id="prayer"))
        self.refused_twice("1 rows in newer, over the 0 a board reads", self.newer(), NEWER_MAX=0)

    def test_the_spots_are_the_boards(self):
        def spot(**changes):
            return {"spots": [{k: v for k, v in dict({"key": "topRight", "box": [101, 2, 26, 9]}, **changes).items() if v is not None}]}
        for bad in (spot(key="middle"), spot(box=[110, 2, 26, 9]), spot(box=[101, 2, 26, 6]), spot(box=[101, 26, 26, 9]),
                    spot(box=[101, 2, 26]), spot(box="1"), spot(dark="yes"), spot(pick="rain"), {"spots": []}, {"spots": None, "slide": 3},
                    {"spots": self.SPOTS["spots"][:1] * 2}, {"slide": 33}, {"slide": "3"}, {"slide": True}):
            with self.subTest(bad):
                with self.assertRaises(build.Refused):
                    self.newer(**bad).build()
        plain_app = Tree(self)
        plain_app.app("Ambiance", "Glow", manifest(id="glow", name="Glow", category="Ambiance", uses="plasma", slide=3), {})
        self.refused(plain_app, "slide is for a clock face")

    # ---- the ones that wait -----------------------------------------------------------------------------------------

    def test_a_waiting_face_is_checked_and_left_out(self):
        out = self.tree(waiting="# not yet\nstar-clock\n").build()
        self.assertNotIn("star-clock", [r["id"] for r in self.index(out)["apps"]])
        self.assertFalse([n for n in os.listdir(out) if n.startswith("star-clock")])
        self.refused(self.tree(waiting="star-clock\n", record=False), "face.json is missing")
        self.refused(self.tree(waiting="star-clcok\n"), "waiting.txt: star-clcok is no face here")
        self.refused(self.tree(waiting="prayer\n"), "waiting.txt: prayer is no face here")
        self.refused(self.tree(waiting="star-clock\nstar-clock\n"), "twice")


    def test_a_held_face_is_left_out_and_never_signed_past(self):
        def held(record=None, extra=()):
            tree = Tree(self)
            tree.write("faces-firmware.txt", "a" * 40 + "\n")
            tree.app("Clock Faces", "Star Clock", man(), {})
            os.remove(os.path.join(tree.root, self.BASE, "icon.png"))
            tree.write(self.BASE + "face.json", json.dumps(record or {"source": "clock-faces/star-clock", "held": True}))
            for name in extra:
                tree.write(self.BASE + name, b"x")
            return tree
        notes, keys = [], tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, keys)
        out = held().build(say=notes.append)
        self.assertNotIn("star-clock", [r["id"] for r in self.index(out)["apps"]])
        self.assertFalse([n for n in os.listdir(out) if n.startswith("star-clock")])
        self.assertEqual(1, len([n for n in notes if n.startswith("held: Clock Faces/Star Clock")]))
        with self.assertRaisesRegex(build.Refused, "is held"):
            held().build(key=new_key(keys))
        self.refused(held(extra=["data/face.bin"]), "is held and has data/face.bin")
        self.refused(held({"source": "clock-faces/other", "held": True}), "face.json is")
        self.refused(held({"source": "clock-faces/star-clock", "held": False}), "face.json is")
        with self.assertRaisesRegex(build.Refused, "is held"):
            faces.verify(held().root, FIRMWARE, build)


class RepoFacesTest(unittest.TestCase):
    """the faces in this repo"""

    def setUp(self):
        self.faces = {}
        top = os.path.join(REPO, "Clock Faces")
        for folder in sorted(os.listdir(top)):
            if not folder.startswith("."):
                got = json.loads(read(os.path.join(top, folder, "mooboard.json")))
                self.faces[got["id"]] = (os.path.join(top, folder), got)

    def test_only_the_approved_ones_are_offered(self):
        waiting = faces.waiting(REPO)
        offered = {k: m["name"] for k, (_, m) in self.faces.items() if k not in waiting}
        self.assertEqual(OFFERED, offered)
        self.assertEqual(set(self.faces) - set(OFFERED), set(waiting))
        listed = json.loads(read(os.path.join(REPO, "listings.json")))["apps"]
        self.assertEqual(set(OFFERED), set(self.faces) & set(listed))

    def test_the_ones_with_spots_keep_the_version_older_boards_run(self):
        self.assertEqual(set(SPOTTED) | set(ASKED), {k for k, (folder, _) in self.faces.items() if os.path.isdir(os.path.join(folder, "newer"))})
        for app_id, spots in SPOTTED.items():
            if app_id in ASKED:   # 0.5.0's boards run 1.1.0, with its spots
                own = self.faces[app_id][1]
                self.assertEqual(("1.1.0", "0.5.0-alpha.3", spots), (own["version"], own["minFirmware"], len(own["spots"])))
                continue
            folder, own = self.faces[app_id]
            new = json.loads(read(os.path.join(folder, "newer", "mooboard.json")))
            self.assertEqual(("1.0.0", "0.5.0", "1.1.0", "0.5.0-alpha.3"), (own["version"], own["minFirmware"], new["version"], new["minFirmware"]))
            self.assertEqual(spots, len(new["spots"]))
            self.assertFalse({"spots", "slide"} & set(own))

    def test_the_ones_with_settings_leave_0_5_0_its_own(self):
        for app_id, (version, settings, takes) in ASKED.items():
            folder, own = self.faces[app_id]
            new = json.loads(read(os.path.join(folder, "newer", "mooboard.json")))
            with self.subTest(app_id):
                self.assertEqual((version, "0.5.1", settings, takes), (new["version"], new["minFirmware"], len(new["settings"]), new["takes"]))
                self.assertFalse({"settings", "takes"} & set(own))
                self.assertLess(build.firmware_floor(own["minFirmware"]), build.firmware_floor("0.5.1"))
                self.assertLess(read(os.path.join(folder, "data", "face.bin"))[6], 3)
                self.assertEqual(own.get("spots"), new.get("spots"))
                self.assertEqual(new["description"], own["description"])

    def test_the_words_are_one_short_plain_sentence(self):
        for app_id, (folder, got) in self.faces.items():
            words = got["description"]
            with self.subTest(app_id):
                self.assertRegex(words, r"^[A-Z][^.;:]*\.$")
                self.assertIsNone(re.search("[-\u2013\u2014]", words))
                self.assertEqual("0.5.1" if app_id == "made" else "0.5.0-alpha.3" if app_id in SPOTTED and app_id in ASKED else "0.5.0", got["minFirmware"])

    @unittest.skipUnless(KIT, "needs the firmware's face kit, numpy, and pillow")
    def test_every_one_is_what_the_pinned_firmware_makes(self):
        try:
            faces.at_pin(FIRMWARE, build, REPO)
        except build.Refused as elsewhere:
            self.skipTest(str(elsewhere))
        self.assertEqual(len(self.faces) + len(set(SPOTTED) | set(ASKED)), faces.verify(REPO, FIRMWARE, build))

    @unittest.skipUnless(KIT, "needs the firmware's face kit, numpy, and pillow")
    def test_the_firmwares_player_opens_and_plays_every_one(self):
        kit = faces.kit(FIRMWARE)
        self.assertEqual((kit.play.fk.W, kit.play.fk.H), (128, 32))
        for app_id, (folder, got) in self.faces.items():
            if faces.held(folder, app_id, folder, build):   # nothing to play before its pack
                continue
            with self.subTest(app_id):
                faces.play_once(kit, read(os.path.join(folder, "data", "face.bin")))
        with self.assertRaises(ValueError):
            faces.play_once(kit, data(b"\x00" * 64))   # a good header over lines no player takes

    @unittest.skipUnless(os.path.isfile(os.path.join(FIRMWARE, "lib/pw_faces/src/pw_faces/Pack.h")), "no firmware here")
    def test_the_limits_are_the_boards(self):
        with open(os.path.join(FIRMWARE, "lib/pw_faces/src/pw_faces/Pack.h"), encoding="utf-8") as f:
            text = f.read()

        def value(name):
            return eval(re.search(r"%s = ([0-9* ]+);" % name, text).group(1))   # digits and * alone
        self.assertEqual((value("kFileMax"), value("kBodyMax"), value("kFormat"), value("kLevel"), value("kHeadBytes")),
                         (faces.FILE_CAP, faces.BODY_CAP, faces.FORMAT, faces.LEVEL, faces.HEADER))


if __name__ == "__main__":
    unittest.main()
