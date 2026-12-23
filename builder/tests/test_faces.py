"""Clock faces as data (the firmware's docs/face-packages.md): packed by the firmware's own kit, in index3.json alone"""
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
# the first eight on the owner's page, the only ones offered
OFFERED = {"candle": "Candle", "night-train": "Night Train", "clay": "Clay", "long-shadow": "Long Shadow",
           "ribbon": "Ribbon", "mercury": "Mercury", "stained-glass": "Stained Glass", "night-windows": "Night Windows"}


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
        self.refused(self.tree(settings=[]), "settings")
        for field, value, why in (("api", 1, "api"), ("cores", {"font-nunito": "^1.0.0"}, "cores"), ("lights", {}, "light"),
                                  ("controls", [], "controls")):
            self.refused(self.tree(**{field: value}), why)
        self.refused(self.tree(minFirmware="0.4.10"), "minFirmware 0.5.0")
        tree = Tree(self)
        tree.app("Tools", "Star Clock", man(category="Tools"), {"face.bin": data()})
        self.refused(tree, "a face is a Clock Faces app")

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
import pathlib
class Face:
    def __init__(self, body): self.body = body
    def bytes(self): return self.body
def names(): return ["star-clock"]
def face(app_id): return Face(pathlib.Path(__file__ + ".bin").read_bytes())
def icon(app_id, body): return pathlib.Path(__file__ + ".png").read_bytes()
"""

    def make(self, repo, body, icon):
        """a firmware repo whose kit makes this face"""
        os.makedirs(os.path.join(repo, "tools", "faces"), exist_ok=True)
        for name, text in (("build.py", self.KIT.encode()), ("build.py.bin", body), ("build.py.png", icon)):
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

    # ---- the ones that wait -----------------------------------------------------------------------------------------

    def test_a_waiting_face_is_checked_and_left_out(self):
        out = self.tree(waiting="# not yet\nstar-clock\n").build()
        self.assertNotIn("star-clock", [r["id"] for r in self.index(out)["apps"]])
        self.assertFalse([n for n in os.listdir(out) if n.startswith("star-clock")])
        self.refused(self.tree(waiting="star-clock\n", record=False), "face.json is missing")
        self.refused(self.tree(waiting="star-clcok\n"), "waiting.txt: star-clcok is no face here")
        self.refused(self.tree(waiting="prayer\n"), "waiting.txt: prayer is no face here")
        self.refused(self.tree(waiting="star-clock\nstar-clock\n"), "twice")


class RepoFacesTest(unittest.TestCase):
    """the faces in this repo"""

    def setUp(self):
        self.faces = {}
        top = os.path.join(REPO, "Clock Faces")
        for folder in sorted(os.listdir(top)):
            if not folder.startswith("."):
                got = json.loads(read(os.path.join(top, folder, "mooboard.json")))
                self.faces[got["id"]] = (os.path.join(top, folder), got)

    def test_only_the_first_eight_are_offered(self):
        waiting = faces.waiting(REPO)
        offered = {k: m["name"] for k, (_, m) in self.faces.items() if k not in waiting}
        self.assertEqual(OFFERED, offered)
        self.assertEqual(set(self.faces) - set(OFFERED), set(waiting))
        listed = json.loads(read(os.path.join(REPO, "listings.json")))["apps"]
        self.assertEqual(set(OFFERED), set(self.faces) & set(listed))

    def test_the_words_are_one_short_plain_sentence(self):
        for app_id, (folder, got) in self.faces.items():
            words = got["description"]
            with self.subTest(app_id):
                self.assertRegex(words, r"^[A-Z][^.;:]*\.$")
                self.assertIsNone(re.search("[-\u2013\u2014]", words))
                self.assertEqual("0.5.0", got["minFirmware"])

    @unittest.skipUnless(KIT, "needs the firmware's face kit, numpy, and pillow")
    def test_every_one_is_what_the_pinned_firmware_makes(self):
        try:
            faces.at_pin(FIRMWARE, build, REPO)
        except build.Refused as elsewhere:
            self.skipTest(str(elsewhere))
        self.assertEqual(len(self.faces), faces.verify(REPO, FIRMWARE, build))

    @unittest.skipUnless(KIT, "needs the firmware's face kit, numpy, and pillow")
    def test_the_firmwares_player_opens_and_plays_every_one(self):
        kit = faces.kit(FIRMWARE)
        self.assertEqual((kit.play.fk.W, kit.play.fk.H), (128, 32))
        for app_id, (folder, got) in self.faces.items():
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
