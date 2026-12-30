#!/usr/bin/env python3
"""Updates to the music and calendar looks, each on its own: prepared from a firmware commit, picked for a release, and taken back.

  looks.py prep neon-sign --firmware-git REPO --commit SHA --picture look.png [--notes TEXT] [--date YYYY-MM-DD]
                     [--least VERSION]
      writes Music Themes/<Name>/, or Calendar Themes/<Name>/ as its package.json says, from the firmware's native-apps/<id> at that commit: its name, version, words, and icon,
      the simulator's look.png, and native.json with that commit and "held". A new name moves the folder. --least 0.5.0-alpha.2 keeps it to boards
      that read index3.json
  looks.py pick night-drive neon-sign --from BRANCH
      takes those looks from a branch where they are prepared, and leaves every other one as it is here
  looks.py back neon-sign --to COMMIT
      the look as it was at COMMIT, one version up from the one here, as boards never go down a version
  looks.py same DIST --live DIR --but neon-sign ...
      checks a build against the Store that is live: but for the looks named, every row, package, and icon is the same

prep, pick, and back also write listings.json, and stage the look's folder. A held look is signed by native.py pack, which builds the commit
native.json names. Python 3 standard library, git, and openssl only.
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402
import listing  # noqa: E402
import native  # noqa: E402

WHERE = {build.THEMES: ("music", "Media"), build.CALENDARS: ("calendar", "Calendar")}   # what a look is, and the app's page for it


def git(repo, *args, binary=False):
    result = subprocess.run(["git", "-C", repo] + list(args), stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if result.returncode:
        raise build.Refused("git %s in %s failed: %s" % (args[0], repo, result.stderr.decode().strip()))
    return result.stdout if binary else result.stdout.decode()


def write(path, body):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(body if isinstance(body, bytes) else body.encode())


def dump(value):
    return json.dumps(value, ensure_ascii=False, indent=2) + "\n"


def looks(root):
    """each look's folder by its id, as "Music Themes/Neon Glow\""""
    out = {}
    for top in build.LOOKS:
        for folder in sorted(os.listdir(os.path.join(root, top))) if os.path.isdir(os.path.join(root, top)) else []:
            path = os.path.join(root, top, folder, "mooboard.json")
            if os.path.isfile(path):
                out[json.loads(build._read(path))["id"]] = "%s/%s" % (top, folder)
    return out


def settle(root):
    """a Mac may keep a folder's old letter case after a switch of branches: each look's folder gets its own name again"""
    for place in looks(root).values():
        top, folder = place.split("/")
        name = manifest(root, place)["name"]
        if name != folder and name.lower() == folder.lower():
            os.rename(os.path.join(root, place), os.path.join(root, place + ".tmp"))
            os.rename(os.path.join(root, place + ".tmp"), os.path.join(root, top, name))


def manifest(root, place):
    return json.loads(build._read(os.path.join(root, place, "mooboard.json")))


def replace(root, old, new, files):
    """the look's folder is these files and no others, in its new place, staged + git on a Mac passes over a rename that
    changes letter case alone, so the old one leaves the index first"""
    if old is not None:
        shutil.rmtree(os.path.join(root, old))
        git(root, "rm", "-r", "-q", "--cached", "--ignore-unmatch", "--", old, new)
    for path, body in files.items():
        write(os.path.join(root, new, path), body)
    git(root, "add", "--", new)


def write_listings(root):
    write(os.path.join(root, listing.TOP), listing.top_bytes(build.listings_rows(root)))


def readme(man):
    return "# %s\n\n%s\n\nA %s theme. Pick it in the mooboard app, on %s.\n" % ((man["name"], man["description"]) + WHERE[man["category"]])


def history(old, version, date, notes):
    """what's new with this version first + a fix (the third number) keeps the entry it has"""
    short = ".".join(version.split(".")[:2])
    if old and old[0]["version"] == short:
        return old
    if not date or (old and not notes):
        raise build.Refused("%s is a new entry in what's new: give --date and --notes" % short)
    return [{"version": short, "date": date, "notes": notes or "First release."}] + old


def prep(root, app_id, repo, commit, picture, notes=None, date=None, least=None):
    sha = git(repo, "rev-parse", commit + "^{commit}").strip()
    source = "native-apps/" + app_id
    spec = json.loads(git(repo, "show", "%s:%s/package.json" % (sha, source)))
    if spec["id"] != app_id or spec["category"] not in build.LOOKS:
        raise build.Refused("%s at %s is no look" % (source, sha[:9]))
    had = looks(root).get(app_id)
    old = []
    if had is not None:
        now = manifest(root, had)
        record = json.loads(build._read(os.path.join(root, had, native.RECORD)))
        higher = build.order(spec["version"]) > build.order(now["version"])
        if not higher and not (record.get("held") and spec["version"] == now["version"]):
            raise build.Refused("%s is %s there, not above the %s here" % (app_id, spec["version"], now["version"]))
        old = json.loads(build._read(os.path.join(root, had, "listing", "history.json")))
    man = {"format": 4, "id": app_id, "name": spec["name"], "version": spec["version"], "by": spec["by"],
           "description": spec["description"], "category": spec["category"], "runtime": native.RUNTIME, "arch": "esp32s3",
           "minFirmware": least or spec["minFirmware"], "boards": ["s3"]}
    replace(root, had, "%s/%s" % (spec["category"], spec["name"]), {
        "mooboard.json": dump(man), "README.md": readme(man),
        "icon.png": git(repo, "show", "%s:%s/icon.png" % (sha, source), binary=True),
        native.RECORD: dump({"source": source, "firmware": sha, "held": True}),
        "listing/look.png": build._read(picture),
        "listing/history.json": dump(history(old, spec["version"], date, notes))})
    write_listings(root)
    return "%s: %s %s from %s" % (app_id, man["name"], man["version"], sha[:9])


def tree(root, ref, place):
    """a look's files at `ref`"""
    names = git(root, "ls-tree", "-r", "-z", "--name-only", ref, "--", place).split("\0")
    return {name[len(place) + 1:]: git(root, "show", "%s:%s" % (ref, name), binary=True) for name in names if name}


def looks_at(root, ref):
    out = {}
    for place in git(root, "ls-tree", "-z", "--name-only", ref, "--", *(top + "/" for top in build.LOOKS)).split("\0"):
        if place:
            out[json.loads(git(root, "show", "%s:%s/mooboard.json" % (ref, place)))["id"]] = place
    return out


def pick(root, ids, ref):
    there, here, said = looks_at(root, ref), looks(root), []
    for app_id in ids:
        if app_id not in there:
            raise build.Refused("%s has no %s" % (ref, app_id))
    for app_id in ids:
        replace(root, here.get(app_id), there[app_id], tree(root, ref, there[app_id]))
        man = manifest(root, there[app_id])
        said.append("%s: %s %s" % (app_id, man["name"], man["version"]))
    write_listings(root)
    return said


def back(root, app_id, ref):
    here, there = looks(root).get(app_id), looks_at(root, ref).get(app_id)
    if here is None or there is None:
        raise build.Refused("%s is not a look here and at %s" % (app_id, ref))
    now, files = manifest(root, here), tree(root, ref, there)
    man, record = json.loads(files["mooboard.json"]), json.loads(files[native.RECORD])
    if "firmware" not in record:
        raise build.Refused("%s at %s names no firmware commit" % (app_id, ref))
    major, minor, fix = (int(n) for n in now["version"].split("."))
    old = json.loads(files["listing/history.json"])
    if [major, minor] != [int(n) for n in old[0]["version"].split(".")]:   # what's new starts at the version it has
        old = json.loads(build._read(os.path.join(root, here, "listing", "history.json")))
    was = record.get("was", man["version"])   # what the source calls itself, were it taken back twice
    man["version"] = "%d.%d.%d" % (major, minor, fix + 1)
    files.pop(native.CODE, None)
    files.update({"mooboard.json": dump(man), "listing/history.json": dump(old), native.RECORD: dump(
        {"source": record["source"], "firmware": record["firmware"], "was": was, "held": True})})
    replace(root, here, there, files)
    write_listings(root)
    return "%s: %s %s, the code of %s at %s" % (app_id, man["name"], man["version"], was, record["firmware"][:9])


def same(dist, live, but):
    """what differs between a build and the live Store, by name + Refused for anything but the looks in `but`"""
    def read(folder, name):
        return build._read(os.path.join(folder, name))
    new, old = (json.loads(read(folder, "index2.json")) for folder in (dist, live))
    for key in set(new) | set(old):
        if key not in ("stamp", "themes") and new.get(key) != old.get(key):
            raise build.Refused("index2.json: %s is not the live Store's" % key)
    if list(new) != list(old):
        raise build.Refused("index2.json: its keys are not the live Store's")
    for name, stamp in (("index.json", "generated"), ("cores.json", "stamp")):
        a, b = (json.loads(read(folder, name)) for folder in (dist, live))
        a.pop(stamp), b.pop(stamp)
        if json.dumps(a) != json.dumps(b):
            raise build.Refused("%s is not the live Store's" % name)
    icons, had = read(dist, "icons2.bin"), read(live, "icons2.bin")
    first = min([t["icon"]["offset"] for t in old.get("themes", [])] or [len(had)])
    if icons[:first] != had[:first]:
        raise build.Refused("icons2.bin: an app's icon is not the live Store's")
    rows, was = ({t["id"]: t for t in index.get("themes", [])} for index in (new, old))
    for app_id in sorted(set(rows) | set(was)):
        if app_id in but:
            continue
        a, b = rows.get(app_id), was.get(app_id)
        if a is None or b is None:
            raise build.Refused("%s is %s, and it is not one of this release's" % (app_id, "gone" if a is None else "new"))
        if {k: v for k, v in a.items() if k != "icon"} != {k: v for k, v in b.items() if k != "icon"} \
                or a["icon"]["sha256"] != b["icon"]["sha256"]:
            raise build.Refused("%s changed, and it is not one of this release's" % app_id)
    for row in new["apps"] + new.get("parts", []) + new.get("themes", []):
        body = read(dist, row["file"])
        if hashlib.sha256(body).hexdigest() != row["sha256"] or len(body) != row["size"]:
            raise build.Refused("%s is not its row's file" % row["file"])
    said = []
    for app_id in but:
        if app_id not in rows:
            raise build.Refused("%s is not in this build" % app_id)
        a, b = rows[app_id], was.get(app_id)
        if b is not None and build.order(a["version"]) <= build.order(b["version"]):
            raise build.Refused("%s is %s, and the live Store has %s" % (app_id, a["version"], b["version"]))
        said.append("%s: %s, %d B" % (app_id, "%s to %s" % (b["version"], a["version"]) if b else "new, " + a["version"], a["size"]))
    kept = len(new["apps"]) + len(new.get("parts", [])) + len(rows) - len(but)
    said.append("%d other rows and packages are the live Store's" % kept)
    if os.path.isfile(os.path.join(live, "index3.json")):
        said += same3(dist, live, but)
    return said


def same3(dist, live, but):
    """the same for index3.json, whose live list has every app that a board of today may hold or want: none goes, none asks
    for a newer board than it did, and a version for newer boards alone is in "newer\""""
    new, old = (json.loads(build._read(os.path.join(folder, "index3.json"))) for folder in (dist, live))
    if new["categories"][:len(old["categories"])] != old["categories"]:
        raise build.Refused("index3.json: its categories are not the live Store's")
    icons, had = (build._read(os.path.join(folder, "icons3.bin")) for folder in (dist, live))

    def plain(row, blob):
        return dict({k: v for k, v in row.items() if k not in ("icon", "led", "about")}, **{
            k: hashlib.sha256(blob[row[k]["offset"]:row[k]["offset"] + row[k]["length"]]).hexdigest() for k in ("icon", "led") if k in row})
    said, changed, now = [], 0, {r["id"]: r for r in new["apps"] + new.get("parts", [])}
    for was in old["apps"] + old.get("parts", []):
        row = now.get(was["id"])
        if row is None:
            raise build.Refused("index3.json: %s is gone, and boards have it" % was["id"])
        if build.firmware_floor(row["minFirmware"] if "minFirmware" in row else "0.0.0") > build.firmware_floor(was.get("minFirmware", "0.0.0")):
            raise build.Refused("index3.json: %s now needs %s, so a board of today can't take it: put that version in newer/" % (
                was["id"], row["minFirmware"]))
        if plain(row, icons) == plain(was, had):
            continue
        if was["id"] not in but or build.order(row["version"]) <= build.order(was["version"]):
            raise build.Refused("index3.json: %s changed, and it is not one of this release's" % was["id"])
        changed += 1
    was = {(r["id"], r["version"]): plain(r, had) for r in old.get("newer", [])}
    for row in new.get("newer", []):
        if was.get((row["id"], row["version"]), plain(row, icons)) != plain(row, icons):
            raise build.Refused("index3.json: %s %s changed under the same version" % (row["id"], row["version"]))
    ids = {r["id"] for r in old["apps"] + old.get("parts", [])}
    added = sorted(set(now) - ids)
    if added:
        said.append("index3.json: new, %s" % ", ".join(added))
    if new.get("newer"):
        said.append("index3.json: for newer boards alone, %s" % ", ".join("%s %s" % (r["id"], r["version"]) for r in new["newer"]))
    return said + ["index3.json: %d other rows are the live Store's" % (len(ids) - changed)]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prep")
    p.add_argument("id")
    p.add_argument("--firmware-git", required=True)
    p.add_argument("--commit", required=True)
    p.add_argument("--picture", required=True)
    p.add_argument("--notes")
    p.add_argument("--date")
    p.add_argument("--least", help="a minFirmware above the package's own")
    k = sub.add_parser("pick")
    k.add_argument("ids", nargs="+")
    k.add_argument("--from", dest="ref", required=True)
    b = sub.add_parser("back")
    b.add_argument("id")
    b.add_argument("--to", dest="ref", required=True)
    s = sub.add_parser("same")
    s.add_argument("dist")
    s.add_argument("--live", required=True, help="a folder with the live index.json, index2.json, icons2.bin, and "
                   "cores.json, and with index3.json and icons3.bin to compare those too")
    s.add_argument("--but", nargs="*", default=[])
    args = parser.parse_args(argv)
    try:
        if args.cmd != "same":
            settle(ROOT)
        if args.cmd == "prep":
            said = [prep(ROOT, args.id, args.firmware_git, args.commit, args.picture, args.notes, args.date, args.least)]
        elif args.cmd == "pick":
            said = pick(ROOT, args.ids, args.ref)
        elif args.cmd == "back":
            said = [back(ROOT, args.id, args.ref)]
        else:
            said = same(args.dist, args.live, args.but)
    except build.Refused as refused:
        print("refused: %s" % refused, file=sys.stderr)
        return 1
    print("\n".join(said))
    return 0


if __name__ == "__main__":
    sys.exit(main())
