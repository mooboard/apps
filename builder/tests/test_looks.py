"""looks.py: a look's update prepared from a firmware commit, picked alone or with others, taken back, and compared with
the live Store + a made-up firmware repo whose packer signs two words, so nothing here needs a toolchain"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import types
import unittest
import unittest.mock as mock

BUILDER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BUILDER)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402
import looks  # noqa: E402
import native  # noqa: E402
from test_build import Tree, png, read  # noqa: E402
from test_native import NativeCase, look_png  # noqa: E402

PACKER = '''
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import native_stack
class Refused(Exception):
    pass
def font_licenses(spec):
    return [("data/Test-OFL.txt", b"OFL")] if spec.get("font") else []
def build_folder(folder, key):
    from test_native import code
    with open(os.path.join(folder, "package.json")) as f:
        spec = json.load(f)
    return code(key, app_id=spec["id"], version=spec["version"], minor=3, stack=native_stack.bound()), 1024
'''
STACK = "import os\ndef bound():\n    return %d if os.path.exists(__file__) else 1\n"   # a helper beside it, as the firmware's


def git(repo, *args):
    return subprocess.run(["git", "-C", repo, "-c", "user.name=t", "-c", "user.email=t@localhost"] + list(args), check=True,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout.decode().strip()


class LooksToolTest(NativeCase):
    def setUp(self):
        trust = mock.patch.object(native, "STORE_KEY", self.xy)   # this test's key in the store's place
        trust.start()
        self.addCleanup(trust.stop)
        self.firmware = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.firmware)
        git(self.firmware, "init", "-q")
        self.fw("tools/native_pkg.py", PACKER)
        self.fw("tools/native_stack.py", STACK % 1024)
        self.first = self.release(glow=("Neon glow", "1.0.0"), wave=("Wave ride", "1.0.0"))
        self.picture = os.path.join(self.firmware, "look.png")
        with open(self.picture, "wb") as f:
            f.write(look_png())
        self.tree = Tree(self)
        self.root = self.tree.root
        git(self.root, "init", "-q")
        for app_id in ("glow", "wave"):
            self.prep(app_id, self.first, date="2026-12-22")
        self.pack("Neon glow", "Wave ride")
        self.live = self.commit("live")

    def fw(self, path, body):
        full = os.path.join(self.firmware, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "wb") as f:
            f.write(body if isinstance(body, bytes) else body.encode())

    def release(self, category=build.THEMES, sdk="1.3", **versions):
        for app_id, (name, version) in versions.items():
            self.fw("native-apps/%s/package.json" % app_id, json.dumps({
                "id": app_id, "name": name, "version": version, "by": "mooboard", "description": "Words of %s." % name,
                "category": category, "minFirmware": "0.5.0", "sdk": sdk, "sources": []}))
            self.fw("native-apps/%s/icon.png" % app_id, png())
        self.fw("native-apps/kit/kit.h", "")
        self.fw("lib/pw_native/src/pw_native/Sdk.h", "#define PW_SDK_MAJOR 1\n#define PW_SDK_MINOR 3\n")
        git(self.firmware, "add", "-A")
        git(self.firmware, "commit", "-q", "--allow-empty", "-m", "x")
        return git(self.firmware, "rev-parse", "HEAD")

    def prep(self, app_id, commit, **more):
        return looks.prep(self.root, app_id, self.firmware, commit, self.picture, **more)

    def pack(self, *names):
        with mock.patch.object(native, "__file__", os.path.join(self.root, "builder", "native.py")):
            for name in names:
                native.pack("%s/%s" % (build.THEMES, name), self.firmware, self.key)

    def commit(self, words):
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", words)
        return git(self.root, "rev-parse", "HEAD")

    def dist(self, name, **options):
        out = os.path.join(self.firmware, "dist-" + name)
        build.build(self.root, out, generated="2026-10-19T08:00:00Z", native=self.options(), **options)
        return out

    def man(self, folder):
        return json.loads(read(os.path.join(self.root, build.THEMES, folder, "mooboard.json")))

    def record(self, folder):
        return json.loads(read(os.path.join(self.root, build.THEMES, folder, "native.json")))

    def refused(self, words, call, *args, **more):
        with self.assertRaises((build.Refused, native.Refused)) as caught:
            call(*args, **more)
        self.assertIn(words, str(caught.exception))

    def updates(self):
        """glow 1.0.1 under a new name and wave 1.1.0, prepared on a branch, and back on the live commit"""
        self.second = self.release(glow=("Neon Glow", "1.0.1"), wave=("Wave ride", "1.1.0"))
        git(self.root, "checkout", "-q", "-b", "next")
        self.prep("glow", self.second)
        self.commit("glow")
        self.prep("wave", self.second, date="2026-12-24", notes="Twice the waves.")
        self.commit("wave")
        git(self.root, "checkout", "-q", "--detach", self.live)

    def test_prep_takes_the_name_the_version_and_the_commit(self):
        later = self.release(glow=("Neon Glow", "1.0.1"))
        self.release(glow=("Neon Glow", "1.0.2"))   # a newer one it must not take
        self.prep("glow", later)
        self.assertEqual(["Neon Glow", "Wave ride"], sorted(os.listdir(os.path.join(self.root, build.THEMES))))
        self.assertEqual(("Neon Glow", "1.0.1", "Words of Neon Glow."),
                         tuple(self.man("Neon Glow")[k] for k in ("name", "version", "description")))
        self.assertEqual({"source": "native-apps/glow", "firmware": later, "held": True}, self.record("Neon Glow"))
        self.assertFalse(os.path.exists(os.path.join(self.root, build.THEMES, "Neon Glow", "app.mbnp")))
        self.pack("Neon Glow")   # from the commit it names, though the repo is past it
        self.assertEqual(later, self.record("Neon Glow")["firmware"])
        row = [t for t in json.loads(read(os.path.join(self.dist("a"), "index2.json")))["themes"] if t["id"] == "glow"][0]
        self.assertEqual(("Neon Glow", "1.0.1"), (row["name"], row["version"]))
        self.refused("not above", self.prep, "glow", later)

    def test_a_new_entry_in_whats_new_only_for_a_new_second_number(self):
        self.updates()
        looks.pick(self.root, ["glow", "wave"], "next")
        whats = lambda folder: [h["version"] for h in json.loads(
            read(os.path.join(self.root, build.THEMES, folder, "listing", "history.json")))]
        self.assertEqual((["1.0"], ["1.1", "1.0"]), (whats("Neon Glow"), whats("Wave ride")))
        self.refused("give --date and --notes", self.prep, "wave", self.release(wave=("Wave ride", "1.2.0")))

    def test_each_goes_out_alone_or_with_the_others(self):
        live = self.dist("live")
        self.updates()
        for ids, folders in ((["glow"], ["Neon Glow"]), (["wave"], ["Wave ride"]), (["glow", "wave"], ["Neon Glow", "Wave ride"])):
            with self.subTest(ids):
                git(self.root, "checkout", "-q", "--force", "--detach", self.live)
                git(self.root, "clean", "-qfd", "--", build.THEMES)
                looks.settle(self.root)   # as the command does first
                looks.pick(self.root, ids, "next")
                self.refused("is held", self.dist, "held", key=self.key)
                self.pack(*folders)
                out = self.dist("-".join(ids))
                said = looks.same(out, live, ids)
                self.assertEqual("%d other rows and packages are the live Store's" % (3 - len(ids)), said[-2])
                for other in {"glow", "wave"} - set(ids):
                    self.refused("%s is 1.0.0, and the live Store has 1.0.0" % other, looks.same, out, live, ids + [other])
                for app_id in ids:   # one that changed is never passed over
                    self.refused(app_id + " changed", looks.same, out, live, [i for i in ids if i != app_id])
        self.refused("has no nope", looks.pick, self.root, ["nope"], "next")

    def test_same_sees_a_change_in_any_other_app(self):
        live = self.dist("live")
        man = json.loads(read(os.path.join(self.root, "Lifestyle", "Prayer", "mooboard.json")))
        self.tree.write("Lifestyle/Prayer/mooboard.json", json.dumps(dict(man, description="Other words.")))
        self.refused("index2.json: apps is not the live Store's", looks.same, self.dist("b"), live, [])

    def test_taking_one_back_is_a_higher_version_of_the_old_code(self):
        self.updates()
        looks.pick(self.root, ["glow"], "next")
        self.pack("Neon Glow")
        updated = self.dist("up")
        self.commit("out")
        looks.back(self.root, "glow", self.live)
        self.assertEqual({"source": "native-apps/glow", "firmware": self.first, "was": "1.0.0", "held": True},
                         self.record("Neon glow"))
        self.assertEqual(["Neon glow", "Wave ride"], sorted(os.listdir(os.path.join(self.root, build.THEMES))))
        self.pack("Neon glow")
        looks.same(self.dist("back"), updated, ["glow"])   # above 1.0.1, so a board that has it takes it
        blob = read(os.path.join(self.root, build.THEMES, "Neon glow", "app.mbnp"))
        self.assertEqual(native.pack_version("1.0.2"), native.parse(blob)["version"])
        self.assertEqual("1.0.2", self.man("Neon glow")["version"])

    def test_a_new_case_in_the_name_is_committed(self):
        """git on a Mac takes Neon glow and Neon Glow for one folder, and would commit the old name"""
        self.updates()
        names = git(self.root, "ls-tree", "--name-only", "next", "--", build.THEMES + "/").split("\n")
        self.assertEqual(["Music Themes/Neon Glow", "Music Themes/Wave ride"], names)
        self.assertEqual(["Neon glow", "Wave ride"], sorted(os.listdir(os.path.join(self.root, build.THEMES))))   # live again
        looks.pick(self.root, ["glow"], "next")
        self.commit("picked")
        self.assertIn("Music Themes/Neon Glow", git(self.root, "ls-tree", "--name-only", "HEAD", "--", build.THEMES + "/"))

    def test_two_looks_from_two_commits_each_use_their_own_tools(self):
        one = self.release(glow=("Neon glow", "1.0.1"))
        self.fw("tools/native_stack.py", STACK % 2048)
        two = self.release(wave=("Wave ride", "1.0.1"))
        self.prep("glow", one)
        self.prep("wave", two)
        self.pack("Neon glow", "Wave ride")
        stacks = [native.parse(read(os.path.join(self.root, build.THEMES, f, "app.mbnp")))["stack"] for f in ("Neon glow", "Wave ride")]
        self.assertEqual([1024, 2048], stacks)
        self.assertFalse([p for p in sys.path if p.endswith("firmware/tools")])

    def test_a_tool_of_another_checkout_is_set_aside(self):
        other = types.ModuleType("native_stack")   # as the face kit leaves one
        other.bound = lambda: 9999
        self.prep("glow", self.release(glow=("Neon glow", "1.0.1")))
        with mock.patch.dict(sys.modules, native_stack=other):
            self.pack("Neon glow")
            self.assertIs(other, sys.modules["native_stack"])
        self.assertEqual(1024, native.parse(read(os.path.join(self.root, build.THEMES, "Neon glow", "app.mbnp")))["stack"])

    def test_a_calendar_theme_has_its_own_folder(self):
        spring = self.release(category=build.CALENDARS, spring=("Spring tide", "1.0.0"))
        git(self.root, "checkout", "-q", "-b", "calendar")
        self.assertIn("Spring tide 1.0.0", self.prep("spring", spring, date="2026-12-24"))
        base = os.path.join(self.root, build.CALENDARS, "Spring tide")
        man = json.loads(read(os.path.join(base, "mooboard.json")))
        self.assertEqual((build.CALENDARS, "0.5.0"), (man["category"], man["minFirmware"]))
        self.assertIn("A calendar theme. Pick it in the mooboard app, on Calendar.", read(os.path.join(base, "README.md")).decode())
        self.assertIn("A music theme. Pick it in the mooboard app, on Media.",
                      read(os.path.join(self.root, build.THEMES, "Neon glow", "README.md")).decode())
        self.commit("spring")
        git(self.root, "checkout", "-q", "--detach", self.live)
        looks.pick(self.root, ["spring"], "calendar")
        self.assertEqual({"glow": "Music Themes/Neon glow", "wave": "Music Themes/Wave ride", "spring": "Calendar Themes/Spring tide"},
                         looks.looks(self.root))
        with mock.patch.object(native, "__file__", os.path.join(self.root, "builder", "native.py")):
            native.pack(build.CALENDARS + "/Spring tide", self.firmware, self.key)
        out = self.dist("calendar")
        three = json.loads(read(os.path.join(out, "index3.json")))
        self.assertEqual(["calendar"], [r["theme"] for r in three["apps"] if r["id"] == "spring"])
        self.assertNotIn(b"spring", read(os.path.join(out, "index2.json")))

    def test_same_keeps_every_app_a_board_of_today_can_take(self):
        live, new = self.dist("live"), self.dist("new")
        said = looks.same(new, live, [])
        self.assertRegex(said[-1], r"^index3.json: \d+ other rows are the live Store's$")
        path, whole = os.path.join(new, "index3.json"), read(os.path.join(new, "index3.json"))

        def told(change):
            index = json.loads(whole)
            change(index, {r["id"]: r for r in index["apps"]})
            with open(path, "w") as f:
                json.dump(index, f)
        told(lambda i, rows: rows["glow"].update(version="1.1.0", minFirmware="0.5.0-alpha.3"))
        self.refused("glow now needs 0.5.0-alpha.3, so a board of today can't take it", looks.same, new, live, [])
        told(lambda i, rows: i["apps"].remove(rows["glow"]))
        self.refused("glow is gone", looks.same, new, live, [])
        told(lambda i, rows: rows["glow"].update(size=1))
        self.refused("index3.json: glow changed", looks.same, new, live, [])
        told(lambda i, rows: i.update(newer=[dict(rows["glow"], version="1.1.0", minFirmware="0.5.0-alpha.3")]))
        self.assertIn("index3.json: for newer boards alone, glow 1.1.0", looks.same(new, live, []))
        for folder, size in ((live, 1), (new, 2)):   # a version for newer boards that is out keeps its bytes
            index = json.loads(read(os.path.join(folder, "index3.json")))
            index["newer"] = [dict(index["apps"][0], version="9.0.0", size=size)]
            with open(os.path.join(folder, "index3.json"), "w") as f:
                json.dump(index, f)
        self.refused("9.0.0 changed under the same version", looks.same, new, live, [])
        told(lambda i, rows: i["categories"].pop())
        self.refused("its categories", looks.same, new, live, [])

    def test_a_commit_the_firmware_does_not_have_is_refused(self):
        self.prep("glow", self.release(glow=("Neon glow", "1.0.1")))
        self.tree.write("Music Themes/Neon glow/native.json", json.dumps(dict(self.record("Neon glow"), firmware="a" * 40)))
        self.refused("has no commit aaaaaaaaa", self.pack, "Neon glow")


if __name__ == "__main__":
    unittest.main()
