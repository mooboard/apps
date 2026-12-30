"""Native apps u1228: format 4 rows, their code checked as a board checks it, the floor list, and the Sports package"""
import hashlib
import io
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
import zipfile

BUILDER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.dirname(BUILDER)
sys.path.insert(0, BUILDER)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402
import native  # noqa: E402
from test_build import Tree, png, read  # noqa: E402
from test_listing import png as sheet  # noqa: E402

FIRMWARE = os.environ.get("PW_FIRMWARE") or os.path.join(os.path.dirname(REPO), "v050-int")
SPORTS = os.path.join(REPO, "Lifestyle", "Sports screens")


def new_key(where):
    path = os.path.join(where, "key.pem")
    subprocess.run(["openssl", "ecparam", "-name", "prime256v1", "-genkey", "-noout", "-out", path], check=True,
                   stdout=subprocess.DEVNULL)
    return path


def code(key, app_id="native-demo", version="1.0.0", major=1, minor=1, stack=1024):
    """a two word package whose second text word points at data, as the firmware's test_native_store makes one"""
    text = struct.pack("<II", 0x11111111, 0)
    data = struct.pack("<I", 0x22222222)
    head = native.MAGIC + struct.pack("<HHHHIIIIIIII", 1, 48, major, minor, len(text), len(data), 0, 1, 0,
                                      native.app_tag(app_id), native.pack_version(version), stack) + bytes(4)
    return native.sign(head + text + data + struct.pack("<I", 4 | native.TARGET_DATA), key)


def floor_list(key, serial, rows):
    return native.make_floor(rows, serial, key)


def manifest(**changes):
    out = {"format": 4, "id": "native-demo", "name": "Native demo", "version": "1.0.0", "by": "mooboard",
           "description": "A native app.", "category": "Lifestyle", "runtime": "native1", "arch": "esp32s3",
           "minFirmware": "0.5.0-alpha.1", "boards": ["s3"]}
    out.update(changes)
    return {k: v for k, v in out.items() if v is not None}


class NativeCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.keys = tempfile.mkdtemp()
        cls.key = new_key(cls.keys)
        os.makedirs(os.path.join(cls.keys, "other"))
        cls.other = new_key(os.path.join(cls.keys, "other"))
        cls.xy = native.public_key(cls.key)
        cls.good = code(cls.key)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.keys)

    def tree(self, man=None, blob=None, record=None):
        tree = Tree(self)
        base = "Lifestyle/%s/" % (man or manifest())["name"]
        tree.app("Lifestyle", (man or manifest())["name"], man or manifest(), {})
        if blob is not False:
            tree.write(base + "app.mbnp", self.good if blob is None else blob)
        if record is not None:
            tree.write(base + "native.json", json.dumps(record))
        return tree

    def options(self, **more):
        return native.Options(trust=[self.xy], **more)

    def built(self, tree, **options):
        options.setdefault("native", self.options())
        return tree.build(**options)

    def refused(self, tree, words, **options):
        with self.assertRaises(build.Refused) as caught:
            self.built(tree, **options)
        self.assertIn(words, str(caught.exception))

    def board(self):
        return native.Board(trust=[self.xy])


class NativeTest(NativeCase):
    # ---- a good row ---------------------------------------------------------------------------------------------

    def test_a_native_app_is_a_native1_row_in_index2_alone(self):
        out = self.built(self.tree())
        rows = {r["id"]: r for r in json.loads(read(os.path.join(out, "index2.json")))["apps"]}
        row = rows["native-demo"]
        self.assertEqual(("native1", "native1", ["s3"], "0.5.0-alpha.1", "native-demo-1.0.0.mooboard"),
                         (row["uses"], row["runtime"], row["boards"], row["minFirmware"], row["file"]))
        self.assertNotIn("native", row)
        legacy = json.loads(read(os.path.join(out, "index.json")))
        self.assertEqual(["prayer"], [r["id"] for r in legacy["apps"]])
        self.assertNotIn("nativeFloor", legacy)
        pkg = read(os.path.join(out, row["file"]))
        self.assertEqual((len(pkg), hashlib.sha256(pkg).hexdigest()), (row["size"], row["sha256"]))
        with zipfile.ZipFile(io.BytesIO(pkg)) as z:
            self.assertEqual(["mooboard.json", "icon.png", "app.mbnp"], z.namelist())
            man = z.read("mooboard.json")
            self.assertEqual(self.good, z.read("app.mbnp"))
        self.assertEqual(native.manifest_bytes(json.loads(man)), man)
        parsed = json.loads(man)
        self.assertEqual(list(parsed), ["format", "id", "name", "version", "by", "description", "category", "runtime",
                                        "sdk", "arch", "code", "minFirmware", "boards"])
        self.assertEqual(("1.1", {"bytes": len(self.good), "sha256": hashlib.sha256(self.good).hexdigest()}),
                         (parsed["sdk"], parsed["code"]))
        self.assertEqual(1, len(native.board_check(out, self.board(), order=build.order)))
        self.assertEqual(8 * 1024 + 8 + 4, row["draw"]["ram"])   # a renderer's base plus its text, data, and bss

    def test_given_sdk_and_code_must_be_the_codes_and_floor_raises_its_minimum(self):
        code_field = {"bytes": len(self.good), "sha256": hashlib.sha256(self.good).hexdigest()}
        out = self.built(self.tree(manifest(sdk="1.1", code=code_field)), floor="0.5.0")
        row = [r for r in json.loads(read(os.path.join(out, "index2.json")))["apps"] if r["id"] == "native-demo"][0]
        self.assertEqual("0.5.0", row["minFirmware"])
        self.assertEqual(1, len(native.board_check(out, native.Board("0.5.0", trust=[self.xy]), order=build.order)))
        with self.assertRaises(native.Refused):   # a 0.4.10 board is not offered it
            native.board_check(out, native.Board("0.4.10", trust=[self.xy]), order=build.order)

    def test_a_source_without_its_code_needs_the_firmware_and_the_native_key(self):
        self.refused(self.tree(blob=False, record={"source": "native-apps/demo"}), "builder/native.py pack")
        self.refused(self.tree(blob=False), "needs app.mbnp")

    def test_a_native_app_takes_only_its_own_keys_and_a_new_enough_firmware(self):
        self.refused(self.tree(manifest(sounds=[])), "not a key a native app takes")
        self.refused(self.tree(manifest(settings=[])), "needs minFirmware 0.5.1")   # one that was never built in
        self.refused(self.tree(manifest(minFirmware="0.4.10")), "needs minFirmware 0.5.0-alpha.1")
        self.refused(self.tree(manifest(runtime="lua54")), "format 4 with runtime")
        self.refused(self.tree(manifest(version="256.0.0")), "255")

    # ---- wrong sdk ----------------------------------------------------------------------------------------------

    def test_wrong_sdk(self):
        self.refused(self.tree(blob=code(self.key, major=2)), "needs sdk 2.1")
        self.refused(self.tree(blob=code(self.key, minor=native.SDK_MINOR + 1)),
                     "needs sdk 1.%d" % (native.SDK_MINOR + 1))
        self.refused(self.tree(manifest(sdk="1.0")), "sdk 1.0 is not app.mbnp's 1.1")
        self.refused(self.tree(manifest(sdk="v1")), "sdk must be major.minor")
        self.built(self.tree(blob=code(self.key, minor=0)))   # an older minor runs

    # ---- wrong arch ---------------------------------------------------------------------------------------------

    def test_wrong_arch(self):
        self.refused(self.tree(manifest(arch="esp32p4")), "arch must be esp32s3")
        self.refused(self.tree(manifest(boards=["s3", "p4"])), 'boards ["s3"] alone')
        self.refused(self.tree(manifest(boards=["p4"])), 'boards ["s3"] alone')

    # ---- sha mismatch -------------------------------------------------------------------------------------------

    def test_sha_mismatch(self):
        wrong = {"bytes": len(self.good), "sha256": "0" * 64}
        self.refused(self.tree(manifest(code=wrong)), "code is not app.mbnp's")
        self.refused(self.tree(manifest(code={"bytes": 4, "sha256": hashlib.sha256(self.good).hexdigest()})),
                     "code is not app.mbnp's")
        self.refused(self.tree(record={"source": "native-apps/demo", "sha256": "1" * 64}), "not the package")
        self.built(self.tree(record={"source": "native-apps/demo", "firmware": "a" * 40,
                                     "sha256": hashlib.sha256(self.good).hexdigest()}))

    # ---- unsigned -----------------------------------------------------------------------------------------------

    def test_unsigned(self):
        self.refused(self.tree(blob=self.good[:-64] + bytes(64)), "not signed by the store's native key")
        self.refused(self.tree(blob=code(self.other)), "not signed by the store's native key")
        self.refused(self.tree(blob=self.good[:-64]), "not a native package (short)")
        self.refused(self.tree(blob=self.good + bytes(4)), "not a native package (sizes)")
        flipped = bytearray(self.good)
        flipped[50] ^= 1
        self.refused(self.tree(blob=bytes(flipped)), "not signed")
        # the store's own key is the default trust, which this test key is not
        self.refused(self.tree(), "401b874d)", native=native.Options())

    def test_the_code_must_name_this_app_and_version_with_a_stack_bound(self):
        self.refused(self.tree(blob=code(self.key, app_id="other")), "another app's or version's")
        self.refused(self.tree(blob=code(self.key, version="1.0.1")), "another app's or version's")
        self.refused(self.tree(blob=code(self.key, stack=0)), "no stack bound")
        self.refused(self.tree(blob=b"MBNX" + self.good[4:]), "(magic)")

    # ---- the board's check catches a dist changed after the build -----------------------------------------------

    def test_the_board_check_refuses_a_package_swapped_after_the_build(self):
        out = self.built(self.tree())
        index = json.loads(read(os.path.join(out, "index2.json")))
        row = [r for r in index["apps"] if r["id"] == "native-demo"][0]
        with zipfile.ZipFile(io.BytesIO(read(os.path.join(out, row["file"])))) as z:
            man = json.loads(z.read("mooboard.json"))
        other = code(self.other)
        man["code"] = {"bytes": len(other), "sha256": hashlib.sha256(other).hexdigest()}
        pkg = build.write_zip([("mooboard.json", native.manifest_bytes(man)), ("icon.png", png()), ("app.mbnp", other)])
        with open(os.path.join(out, row["file"]), "wb") as f:
            f.write(pkg)
        row.update(size=len(pkg), sha256=hashlib.sha256(pkg).hexdigest())
        with open(os.path.join(out, "index2.json"), "w") as f:
            json.dump(index, f)
        with self.assertRaises(native.Refused) as caught:
            native.board_check(out, self.board())
        self.assertIn("signature", str(caught.exception))

    # ---- a part of a built-in app ---------------------------------------------------------------------------------

    @unittest.mock.patch.dict(native.NATIVE_PARTS, {"native-demo": "demo"})
    def test_a_part_is_in_index2s_parts_and_no_stores_apps(self):
        out = self.built(self.tree(manifest(part="demo")))
        index2 = json.loads(read(os.path.join(out, "index2.json")))
        self.assertEqual(["prayer"], [r["id"] for r in index2["apps"]])
        self.assertEqual([("native-demo", "demo", "native1")], [(r["id"], r["part"], r["uses"]) for r in index2["parts"]])
        self.assertNotIn("parts", json.loads(read(os.path.join(out, "index.json"))))
        with zipfile.ZipFile(io.BytesIO(read(os.path.join(out, index2["parts"][0]["file"])))) as z:
            self.assertNotIn("part", json.loads(z.read("mooboard.json")))   # the board's format 4 has no such key
        self.assertEqual(1, len(native.board_check(out, self.board())))
        # moved into apps after the build, a store would list it
        index2["apps"].append(index2.pop("parts")[0])
        with open(os.path.join(out, "index2.json"), "w") as f:
            json.dump(index2, f)
        with self.assertRaises(native.Refused) as caught:
            native.board_check(out, self.board())
        self.assertIn("stores list it", str(caught.exception))

    @unittest.mock.patch.dict(native.NATIVE_PARTS, {"native-demo": "demo"})
    def test_a_part_names_the_built_in_the_firmware_pairs_it_with(self):
        self.refused(self.tree(manifest(part="sports")), "part must be the built-in app")
        self.refused(self.tree(manifest()), 'give "part": "demo"')
        tree = self.tree(manifest(part="demo"))
        tree.write("Lifestyle/Native demo/listing/history.json", "[]")
        self.refused(tree, "a part has no store listing")

    def test_an_app_the_firmware_pairs_with_no_built_in_is_no_part(self):
        self.refused(self.tree(manifest(part="demo")), "part must be the built-in app")

    # ---- the floor list -----------------------------------------------------------------------------------------

    def test_the_floor_list_rides_in_both_indexes(self):
        tree = self.tree()
        blob = floor_list(self.key, 3, [("native-demo", "1.0.0"), ("dice", None)])
        tree.write(native.FLOOR_FILE, blob)
        out = self.built(tree)
        for name in ("index.json", "index2.json"):
            self.assertEqual(blob.hex(), json.loads(read(os.path.join(out, name)))["nativeFloor"])
        self.assertEqual(1, len(native.board_check(out, self.board())))
        self.built(tree, previous_floor=blob.hex())   # the same list again
        self.built(tree, previous_floor=floor_list(self.key, 2, []).hex())   # a higher serial replaces it
        newer = floor_list(self.key, 4, [])
        self.refused(tree, "serial 3; the live index's is 4", previous_floor=newer.hex())
        same_serial = floor_list(self.key, 3, [])
        self.refused(tree, "serial 3; the live index's is 3", previous_floor=same_serial.hex())

    def test_a_floor_list_must_be_signed_and_keep_what_the_catalog_lists(self):
        tree = self.tree()
        tree.write(native.FLOOR_FILE, floor_list(self.other, 1, []))
        self.refused(tree, "native-floor.bin is not signed")
        tree.write(native.FLOOR_FILE, floor_list(self.key, 1, [("native-demo", "1.0.1")]))
        self.refused(tree, "withdraws native-demo 1.0.0")
        tree.write(native.FLOOR_FILE, floor_list(self.key, 1, [("native-demo", None)]))
        self.refused(tree, "withdraws native-demo 1.0.0")
        tree.write(native.FLOOR_FILE, b"MBNF" + bytes(8))
        self.refused(tree, "not a floor list")
        os.remove(os.path.join(tree.root, native.FLOOR_FILE))
        self.refused(tree, "has no native-floor.bin", previous_floor=floor_list(self.key, 1, []).hex())

    def test_a_floor_list_is_the_firmwares_layout(self):
        blob = floor_list(self.key, 7, [("sports-screens", "1.0.2"), ("dice", None)])
        self.assertEqual(12 + 16 + 64, len(blob))
        self.assertEqual((7, [(native.app_tag("sports-screens"), 0x01000002), (native.app_tag("dice"), 0xFFFFFFFF)]),
                         native.parse_floor(blob))
        self.assertTrue(native.verify(blob[:-64], blob[-64:], self.xy))
        with self.assertRaises(native.Refused):
            native.make_floor([("dice", "1.0")], 1, self.key)

    # ---- signatures -------------------------------------------------------------------------------------------

    def test_der_and_raw_signatures_round_trip(self):
        for r, s in ((b"\x80" + bytes(31), b"\x01" * 32), (bytes(31) + b"\x05", b"\x7f" * 32)):
            self.assertEqual(r + s, native.der_to_raw(native.raw_to_der(r + s)))
        self.assertEqual(native.STORE_KEY_FINGERPRINT, native.fingerprint(native.STORE_KEY))


LOOKS = os.path.join(REPO, build.THEMES)
LOOK = {"id": "neon-glow", "name": "Neon glow", "category": build.THEMES, "minFirmware": "0.5.0"}


def look_png(columns=8, rows=15):
    """a sheet of 128 x 32 frames as the simulator's --export-themes writes one"""
    return sheet([[(0, 0, 0)] * (128 * columns)] * (32 * rows))


class ThemeTest(NativeCase):
    """the music looks: native apps in index2's own "themes" list, which 0.4.10 boards and older apps never read"""

    def theme(self, man=None, blob=None, listing=True, record=None, **changes):
        man = man or manifest(**dict(LOOK, **changes))
        tree = Tree(self)
        base = "%s/%s/" % (build.THEMES, man["name"])
        tree.app(build.THEMES, man["name"], man, {})
        if blob is not False:
            tree.write(base + "app.mbnp", code(self.key, app_id=man["id"], minor=3) if blob is None else blob)
        if record:
            tree.write(base + "native.json", json.dumps(record))
        if listing:
            tree.write(base + "listing/look.png", look_png())
            tree.write(base + "listing/history.json",
                       json.dumps([{"version": "1.0", "date": "2026-12-22", "notes": "First release."}]))
            self.listings(tree)
        return tree

    def listings(self, tree):
        with unittest.mock.patch.object(native, "STORE_KEY", self.xy):
            tree.write("listings.json", build.listing.top_bytes(build.listings_rows(tree.root)))

    def index2(self, out):
        return json.loads(read(os.path.join(out, "index2.json")))

    def test_a_look_is_in_themes_and_nothing_older_reads_moves(self):
        before = Tree(self).build()
        out = self.built(self.theme())
        index2, old = self.index2(out), self.index2(before)
        self.assertEqual(["neon-glow"], [r["id"] for r in index2["themes"]])
        self.assertEqual((build.THEMES, "native1", "native1", "0.5.0"),
                         tuple(index2["themes"][0][k] for k in ("category", "uses", "runtime", "minFirmware")))
        self.assertNotIn(build.THEMES, index2["categories"])
        # but for "themes", index2 and index.json are the bytes they were, and the icons come after every older one
        del index2["themes"]
        self.assertEqual(json.dumps(old), json.dumps(index2))
        self.assertEqual(read(os.path.join(before, "index.json")), read(os.path.join(out, "index.json")))
        was, now = read(os.path.join(before, "icons2.bin")), read(os.path.join(out, "icons2.bin"))
        self.assertEqual(was, now[:len(was)])
        self.assertGreater(len(now), len(was))
        self.assertEqual(1, len(native.board_check(out, self.board(), order=build.order)))

    def test_no_looks_no_themes_key(self):
        self.assertNotIn("themes", self.index2(Tree(self).build()))

    def test_the_board_check_wants_a_look_in_themes_alone(self):
        out = self.built(self.theme())
        index2 = self.index2(out)
        row = index2["themes"][0]

        def told(change):
            changed = json.loads(json.dumps(index2))
            change(changed)
            with open(os.path.join(out, "index2.json"), "w") as f:
                json.dump(changed, f)
            with self.assertRaises(native.Refused) as caught:
                native.board_check(out, self.board())
            return str(caught.exception)
        self.assertIn("older boards list it", told(lambda i: i["apps"].append(i.pop("themes")[0])))
        self.assertIn("older boards show it", told(lambda i: i["categories"].append(build.THEMES)))
        self.assertIn("not a look", told(lambda i: i["themes"][0].update(category="Tools")))
        self.assertIn("twice", told(lambda i: i["themes"].append(row)))

    def test_only_a_native_app_is_a_look_and_a_look_fits_the_draw_stack(self):
        tree = Tree(self)
        tree.app(build.THEMES, "Plain", {"format": 2, "id": "plain", "name": "Plain", "version": "1.0.0",
                                         "by": "mooboard", "description": "Not one.", "category": build.THEMES,
                                         "uses": "plasma"}, {})
        with self.assertRaises(build.Refused):
            tree.build()
        out = self.built(self.theme(blob=code(self.key, app_id="neon-glow", minor=3, stack=native.Board().stack_free)))
        with self.assertRaises(native.Refused) as caught:
            native.board_check(out, self.board())
        self.assertIn("stack", str(caught.exception))

    def test_a_fonts_license_goes_in_the_package(self):
        tree = self.theme()
        tree.write("%s/Neon glow/data/Pacifico-OFL.txt" % build.THEMES, "OFL")
        out = self.built(tree)
        with zipfile.ZipFile(os.path.join(out, "neon-glow-1.0.0.mooboard")) as z:
            self.assertEqual(["mooboard.json", "icon.png", "app.mbnp", "data/Pacifico-OFL.txt"], z.namelist())
        self.assertEqual(1, len(native.board_check(out, self.board())))
        tree.write("%s/Neon glow/data/notes.txt" % build.THEMES, "no")
        self.refused(tree, "not an allowed name")

    def test_a_held_look_is_left_out_and_never_signed_past(self):
        tree = self.theme(blob=False, record={"source": "native-apps/neon-glow", "held": True})
        notes = []
        out = self.built(tree, say=notes.append)
        self.assertNotIn("themes", self.index2(out))
        self.assertEqual(1, len([n for n in notes if n.startswith("held: Music Themes/Neon glow")]))
        self.refused(tree, "is held", key=self.key)

    def test_a_looks_listing_is_its_picture_and_its_history(self):
        tree = self.theme()
        with unittest.mock.patch.object(native, "STORE_KEY", self.xy):
            row = build.listings_rows(tree.root)["neon-glow"]
        self.assertEqual({"path", "look", "history"}, set(row))
        self.assertEqual(("Music Themes/Neon glow/listing/", 120), (row["path"], row["look"]))
        # 0.4.10's page lists a listing whose path has one plain word first (portal/app.js LISTING_PATH), never this
        self.assertIsNone(re.fullmatch(r"[A-Za-z0-9_-]+/[A-Za-z0-9_][A-Za-z0-9 _-]*/listing/", row["path"]))
        folder = "%s/Neon glow/listing/" % build.THEMES
        for body, why in ((sheet([[(0, 0, 0)] * 100] * 32), "128 x 32"), (look_png(9, 1), "8 columns"),
                          (look_png(8, 38), "300"), (look_png() + bytes(128 * 1024), "128 KB")):
            tree.write(folder + "look.png", body)
            self.refused(tree, why)
        # Liquid Glass over the painted cow is 122 KB
        tree.write(folder + "look.png", look_png() + bytes(122 * 1024))
        with unittest.mock.patch.object(native, "STORE_KEY", self.xy):
            self.assertEqual(120, build.listings_rows(tree.root)["neon-glow"]["look"])


@unittest.skipUnless(os.path.isdir(LOOKS), "no looks in this checkout")
class LooksTest(unittest.TestCase):
    """the eight looks in this repo, by the firmware's package.json when its checkout has them"""

    IDS = {"big-word", "word-pictures", "flip-board", "neon-sign", "ride-the-wave", "bouncing-ball", "mixtape", "night-drive"}

    def test_the_eight_are_here_with_plain_words(self):
        seen = set()
        for folder in sorted(os.listdir(LOOKS)):
            if folder.startswith("."):
                continue
            man = json.loads(read(os.path.join(LOOKS, folder, "mooboard.json")))
            seen.add(man["id"])
            self.assertEqual("0.5.0", man["minFirmware"])
            notes = json.loads(read(os.path.join(LOOKS, folder, "listing", "history.json")))[0]["notes"]
            for words in (man["name"], man["description"], notes):
                self.assertIsNone(re.search("[-\u2013\u2014;:]", words), words)
            record = json.loads(read(os.path.join(LOOKS, folder, "native.json")))
            self.assertEqual("native-apps/" + man["id"], record["source"])
            source = os.path.join(FIRMWARE, record["source"])
            if os.path.isfile(os.path.join(source, "package.json")):
                spec = json.loads(read(os.path.join(source, "package.json")))
                if spec["version"] != man["version"]:
                    continue   # that checkout has another version of it
                self.assertEqual({k: spec[k] for k in ("id", "name", "by", "description", "category")},
                                 {k: man[k] for k in ("id", "name", "by", "description", "category")})
                self.assertEqual(read(os.path.join(source, "icon.png")),
                                 read(os.path.join(LOOKS, folder, "icon.png")))
        self.assertTrue(self.IDS <= seen, self.IDS - seen)


@unittest.skipUnless(os.path.isfile(os.path.join(SPORTS, "app.mbnp")), "no Sports package in this checkout")
class SportsPackageTest(unittest.TestCase):
    """the repo's Sports screens row, built and checked as a board on 0.5.0 installs it, with the firmware repo's
    own native key, sdk, and Sports stack when it is beside this one"""

    def test_the_sports_package_is_the_firmwares_and_passes_the_boards_check(self):
        record = json.loads(read(os.path.join(SPORTS, "native.json")))
        blob = read(os.path.join(SPORTS, "app.mbnp"))
        self.assertEqual("native-apps/sports", record["source"])
        self.assertRegex(record["firmware"], "^[0-9a-f]{40}$")
        self.assertEqual(record["sha256"], hashlib.sha256(blob).hexdigest())
        # kSportsPackageId, the id the firmware's Sports slot installs and loads
        self.assertEqual(native.app_tag("sports-screens"), native.parse(blob)["tag"])
        tree = Tree(self)
        shutil.copytree(SPORTS, os.path.join(tree.root, "Lifestyle", "Sports screens"))
        out = tree.build(floor="0.5.0")
        firmware = os.path.isfile(os.path.join(FIRMWARE, "lib/pw_native/src/pw_native/NativeKey.h"))
        board = native.firmware_board(FIRMWARE) if firmware else native.Board()
        if firmware:
            with open(os.path.join(FIRMWARE, "lib/pw_scenes/src/pw_scenes/sports/NativeSports.h")) as f:
                self.assertIn('kSportsPackageId = "sports-screens"', f.read())
            self.assertEqual([native.STORE_KEY], board.trust)
        index2 = json.loads(read(os.path.join(out, "index2.json")))
        self.assertNotIn("sports-screens", [r["id"] for r in index2["apps"]])
        self.assertEqual([("sports-screens", "sports")], [(r["id"], r["part"]) for r in index2["parts"]])
        if firmware:   # the firmware's own pairing of the built-in and its package
            with open(os.path.join(FIRMWARE, "lib/pw_apps/src/pw_apps/Package.h")) as f:
                self.assertIn('{"sports", "sports-screens"', f.read())
        passed = native.board_check(out, board, order=build.order)
        self.assertEqual(1, len(passed))
        self.assertTrue(passed[0].startswith("sports-screens 1.0.0 (sdk 1.1"))


if __name__ == "__main__":
    unittest.main()
