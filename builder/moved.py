#!/usr/bin/env python3
"""An app that left the firmware gets its package's folder, <Category>/<App>/native/ (native.py), from a firmware commit.

  moved.py prep rain dice ... --firmware-git REPO --commit SHA      or --all, for each package there with a "moved"

It writes native/mooboard.json with the app's own name and words, and the version, settings, controls, and lights of the
firmware's native-apps/<id>/package.json, and native/native.json with the commit and "held". native.py pack then builds and
signs that commit, and checks the sheet against package.json again. Settings and controls must be exactly the board's key
table's (native.py sheet_problem). The Store's listing for older boards is never read for them.
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402
import looks  # noqa: E402
import native  # noqa: E402


def apps(root):
    """(category, folder) of every format 2 app by its id"""
    out = {}
    for category, folder in build.find_apps(root):
        man = json.loads(build._read(os.path.join(root, category, folder, "mooboard.json")))
        if man.get("format") == 2:
            out[man["id"]] = (category, folder, man)
    return out


def packages(repo, sha):
    """package.json of each native app there that names a "moved", by id"""
    out = {}
    for name in looks.git(repo, "ls-tree", "--name-only", sha, "--", "native-apps/").split("\n"):
        listed = name and looks.git(repo, "ls-tree", "--name-only", sha, "--", name + "/package.json").strip()
        spec = json.loads(looks.git(repo, "show", "%s:%s" % (sha, listed))) if listed else {}
        if "moved" in spec:
            out[spec["id"]] = spec
    return out


def prep(root, app_id, sha, spec, here):
    if app_id not in here:
        raise build.Refused("%s is no app of this Store" % app_id)
    category, folder, app = here[app_id]
    where = "%s/%s/%s" % (category, folder, native.NATIVE_DIR)
    for key in native.SAME:
        if key in spec and spec[key] != app.get(key):
            raise build.Refused("%s: package.json's %s is not the app's own" % (where, key))
    if spec["moved"] != native.moved_of(app_id):
        raise build.Refused("%s: package.json's moved is %s" % (where, spec["moved"]))
    man = {"format": 4, "id": app_id, "name": app["name"], "version": spec["version"], "by": app["by"],
           "description": app["description"], "category": category, "runtime": native.RUNTIME, "arch": "esp32s3",
           "minFirmware": spec["minFirmware"], "boards": ["s3"]}
    if "lights" in app and "lights" not in spec:
        raise build.Refused("%s: package.json has no lights, and the app has" % where)
    man.update((key, spec[key]) for key in ("settings", "controls", "lights") if key in spec)
    if "input" in spec:
        man["input"] = spec["input"]
    text = looks.dump(man)
    native.check_manifest(text.encode(), category, folder, build, app)
    looks.write(os.path.join(root, where, "mooboard.json"), text)
    looks.write(os.path.join(root, where, native.RECORD), looks.dump(
        {"source": "native-apps/" + app_id, "firmware": sha, "held": True}))
    code = os.path.join(root, where, native.CODE)
    if os.path.isfile(code):
        os.remove(code)
    return "%s %s" % (where, spec["version"])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("cmd", choices=["prep"])
    parser.add_argument("ids", nargs="*")
    parser.add_argument("--all", action="store_true")
    parser.add_argument("--firmware-git", required=True)
    parser.add_argument("--commit", required=True)
    args = parser.parse_args(argv)
    try:
        sha = looks.git(args.firmware_git, "rev-parse", args.commit + "^{commit}").strip()
        there, here, failed = packages(args.firmware_git, sha), apps(looks.ROOT), []
        for app_id in sorted(there) if args.all else args.ids:
            if app_id not in there:
                raise build.Refused("%s has no moved package %s" % (sha[:9], app_id))
            try:
                print(prep(looks.ROOT, app_id, sha, there[app_id], here))
            except (build.Refused, native.Refused) as refused:
                failed.append(str(refused))
        if failed:
            raise build.Refused("\n  ".join(["%d not prepared" % len(failed)] + failed))
    except (build.Refused, native.Refused) as refused:
        print("refused: %s" % refused, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
