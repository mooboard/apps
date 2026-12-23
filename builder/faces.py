#!/usr/bin/env python3
"""Clock faces as data (the firmware's docs/face-packages.md): pictures and drawing lines the board plays, with no code.

An app folder is a face when its mooboard.json has "uses": "face". It is Clock Faces/<Name>/ with:
  mooboard.json   format 2, minFirmware 0.5.0 or later, and no settings, controls, lights, cores, or api
  icon.png        32x32, cut from the face itself by pack
  data/face.bin   the face, and nothing beside it
  face.json       {"source": "clock-faces/<id>", "firmware": "<sha it was built from>", "sha256": "<face.bin's>"}
  listing/, README.md, LICENSE as any app
index3.json alone lists it, with "theme" "clock", so no board or app that reads index2.json sees one.

What a face may hold is for the firmware's own checker (pw_faces Pack.cpp), and there is no second one here. pack runs it,
and plays every hard minute change, before it writes face.json, and a build takes only the file face.json names. The build
reads the 16 byte header for the sizes and versions.

waiting.txt at the repo's top names the faces, one id a line, that are ready but not offered yet: they are checked as the
others are, and left out of the index, the packages, and listings.json.

faces-firmware.txt there is the one firmware commit every face is built from, the release's. Each build refuses a face
packed at another one. A signed build makes every face again from the firmware repo at that commit, and refuses any that
isn't, byte for byte, the one here. So a new release head goes in the file, and then every face is packed again.

  python3 builder/faces.py pack "Clock Faces/Candle" ... --firmware FIRMWARE_REPO
      builds data/face.bin and icon.png from the firmware's clock-faces/, checks them there, and writes face.json
  python3 builder/faces.py check dist --firmware FIRMWARE_REPO
      opens and plays every face in a built dist with the firmware's player

A build needs the Python 3 standard library only. pack, check, and a signed build with faces need numpy, pillow, and a
C++ compiler.
"""
import argparse
import hashlib
import importlib.util
import io
import json
import os
import re
import struct
import subprocess
import sys
import zipfile

USES = "face"
CATEGORY = "Clock Faces"
MIN_FIRMWARE = "0.5.0"
FILE = "face.bin"
RECORD = "face.json"
WAITING = "waiting.txt"
PIN = "faces-firmware.txt"
KEYS = ("format", "id", "name", "version", "by", "description", "category", "uses", "minFirmware", "boards")
FILES = ("mooboard.json", "icon.png", "data", RECORD, "listing", "README.md", "LICENSE")
# pw_faces Pack.h kMagic, kFormat, kLevel, kHeadBytes, kFileMax, kBodyMax
MAGIC, FORMAT, LEVEL, HEADER = b"MBFC", 1, 1, 16
FILE_CAP, BODY_CAP = 256 * 1024, 1024 * 1024


def waiting(root):
    """the ids waiting.txt names, in its order"""
    path = os.path.join(root, WAITING)
    if not os.path.isfile(path):
        return []
    with open(path, encoding="utf-8") as f:
        return [line.strip() for line in f if line.strip() and not line.startswith("#")]


def pinned(root, build):
    """the firmware commit every face here is built from"""
    path = os.path.join(root, PIN)
    if not os.path.isfile(path):
        raise build.Refused("%s is missing: it names the firmware commit the clock faces are built from" % PIN)
    sha = build._read(path).decode("utf-8", "replace").strip()
    if not re.fullmatch("[0-9a-f]{40}", sha):
        raise build.Refused("%s must be one whole commit" % PIN)
    return sha


def check_waiting(root, ids, build):
    """`ids` the faces of this repo"""
    names = waiting(root)
    for name in names:
        if name not in ids:
            raise build.Refused("%s: %s is no face here" % (WAITING, name))
    if len(set(names)) != len(names):
        raise build.Refused("%s names a face twice" % WAITING)


def unpacked(body, where, build):
    """the bytes a face takes in memory, by its header + refused past the board's limits"""
    if len(body) > FILE_CAP:
        raise build.Refused("%s is over 256 KB" % where)
    if len(body) <= HEADER or body[:4] != MAGIC:
        raise build.Refused("%s is not a clock face" % where)
    fmt, level, big, packed = struct.unpack_from("<HHII", body, 4)
    if fmt > FORMAT or level > LEVEL:
        raise build.Refused("%s needs a newer player than the newest firmware's" % where)
    if fmt != FORMAT or not level or packed != len(body) - HEADER:
        raise build.Refused("%s is not a clock face" % where)
    if big > BODY_CAP:
        raise build.Refused("%s is over 1 MB unpacked" % where)
    return big


def load(root, category, folder, build, floor=None):
    """a face as build.load_app returns an app"""
    where, base = "%s/%s" % (category, folder), os.path.join(root, category, folder)
    if category != CATEGORY:
        raise build.Refused("%s: a face is a %s app" % (where, CATEGORY))
    for name in build._visible(os.listdir(base)):
        if name not in FILES:
            raise build.Refused("%s/%s is not part of a clock face (%s)" % (where, name, ", ".join(FILES)))
    for name in ("mooboard.json", "icon.png", RECORD):
        if not os.path.isfile(os.path.join(base, name)):
            raise build.Refused("%s/%s is missing" % (where, name))
    man = build.check_manifest(build._read(os.path.join(base, "mooboard.json")), category, folder)
    for key in man:
        if key not in KEYS:
            raise build.Refused("%s/mooboard.json: a face takes no %s" % (where, key))
    if build.order(man.get("minFirmware", "0.0.0")) < build.order(MIN_FIRMWARE):
        raise build.Refused("%s: a face needs minFirmware %s or later" % (where, MIN_FIRMWARE))
    man["minFirmware"] = build.raised(man["minFirmware"], floor)
    icon = build._read(os.path.join(base, "icon.png"))
    build.check_icon(icon, where + "/icon.png")
    data = os.path.join(base, "data")
    if not os.path.isdir(data) or build._visible(os.listdir(data)) != [FILE]:
        raise build.Refused("%s: a face is data/%s alone" % (where, FILE))
    body = build._read(os.path.join(data, FILE))
    man["unpacked"] = unpacked(body, "%s/data/%s" % (where, FILE), build)
    try:
        record = json.loads(build._read(os.path.join(base, RECORD)).decode("utf-8"), object_pairs_hook=build._unique)
    except ValueError:
        raise build.Refused("%s/%s is not valid JSON" % (where, RECORD))
    if not isinstance(record, dict) or set(record) != {"source", "firmware", "sha256"} \
            or record["source"] != "clock-faces/" + man["id"] or not re.fullmatch("[0-9a-f]{40}", str(record["firmware"])):
        raise build.Refused('%s/%s is {"source": "clock-faces/%s", "firmware": sha, "sha256": hex}' % (where, RECORD, man["id"]))
    pin = pinned(root, build)
    if record["firmware"] != pin:
        raise build.Refused("%s is built at %s, and %s names %s: pack it there" % (where, record["firmware"][:9], PIN, pin[:9]))
    if record["sha256"] != hashlib.sha256(body).hexdigest():
        raise build.Refused("%s/data/%s is not the file the firmware's checker passed (%s)" % (where, FILE, RECORD))
    package = build.write_zip([("mooboard.json", build.manifest_bytes(man)), ("icon.png", icon), ("data/" + FILE, body)])
    boards = man.get("boards", list(build.BOARDS))
    build.check_size(man["id"], len(package), boards)
    return man, icon, package, boards, 3, None


# ---- the firmware's kit ---------------------------------------------------------------------------------------------

def kit(firmware):
    """the firmware repo's tools/faces/build.py, with its player compiled from pw_faces"""
    path = os.path.join(os.path.abspath(firmware), "tools", "faces", "build.py")
    spec = importlib.util.spec_from_file_location("firmware_faces_build", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def play_once(faces, body):
    """opens a face as a board does, which checks every line of it, and draws one frame + ValueError when it won't"""
    p = faces.play.Play(body)
    try:
        return p.frame(faces.play.inputs(1.0, "10:08"))
    finally:
        p.close()


def at_pin(firmware, build, root):
    """the commit faces-firmware.txt names, once the firmware repo is on it with nothing changed in the faces or their kit"""
    def git(*args):
        result = subprocess.run(["git", "-C", firmware] + list(args), stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if result.returncode:
            raise build.Refused("%s is no firmware repo" % firmware)
        return result.stdout.decode().strip()
    pin, head = pinned(root, build), git("rev-parse", "HEAD")
    if head != pin:
        raise build.Refused("the firmware repo is at %s, and %s names %s" % (head[:9], PIN, pin[:9]))
    if git("status", "--porcelain", "--", "clock-faces", "tools/faces", "tools/native_pkg.py", "lib/pw_faces", "lib/pw_core"):
        raise build.Refused("the firmware repo has changes in the faces or their kit; commit them first")
    return pin


def verify(root, firmware, build):
    """each face made again from the pinned commit, and refused when the one here isn't the same file and icon + how many"""
    top = os.path.join(root, CATEGORY)
    folders = [f for f in build._visible(os.listdir(top)) if os.path.isfile(os.path.join(top, f, RECORD))] if os.path.isdir(top) else []
    if not folders:
        return 0
    if not firmware:
        raise build.Refused("a signed build makes the clock faces again: give --firmware or PW_FIRMWARE, the firmware repo "
                            "at the commit in %s" % PIN)
    at_pin(firmware, build, root)
    try:
        made = kit(firmware)
    except ImportError as missing:
        raise build.Refused("a signed build makes the clock faces again and needs numpy and pillow (%s)" % missing)
    for folder in folders:
        base = os.path.join(root, CATEGORY, folder)
        app_id = json.loads(build._read(os.path.join(base, "mooboard.json")))["id"]
        body = made.face(app_id).bytes() if app_id in made.names() else None
        for name, want in (("data/" + FILE, body), ("icon.png", body and made.icon(app_id, body))):
            if want != build._read(os.path.join(base, name)):
                raise build.Refused("%s/%s/%s is not the one the pinned firmware makes: pack it again" % (CATEGORY, folder, name))
    return len(folders)


def pack(app, firmware, build, root):
    """data/face.bin, icon.png, and face.json from the firmware's clock-faces/<id>, checked and played there"""
    base = os.path.join(root, app)
    man = json.loads(build._read(os.path.join(base, "mooboard.json")))
    source, pin = "clock-faces/" + man["id"], at_pin(firmware, build, root)
    faces = kit(firmware)
    if man["id"] not in faces.names():
        raise build.Refused("%s is not a finished face in the firmware repo" % man["id"])
    own = faces.spec(man["id"])
    for key in ("name", "version"):
        if own[key] != man[key]:
            raise build.Refused("%s: %s is %s there, not %s" % (app, key, own[key], man[key]))
    face = faces.face(man["id"])
    body = face.bytes()
    unpacked(body, app, build)
    worst, _at, usual = faces.walk(body)   # every hard minute change by day and night + it stops at one too slow to draw
    os.makedirs(os.path.join(base, "data"), exist_ok=True)
    for name, content in (("data/" + FILE, body), ("icon.png", faces.icon(man["id"], body)), (RECORD, (json.dumps(
            {"source": source, "firmware": pin, "sha256": hashlib.sha256(body).hexdigest()},
            indent=2) + "\n").encode())):
        with open(os.path.join(base, name), "wb") as f:
            f.write(content)
    return "%s: %d B, %d unpacked, about %.1f ms a frame, %.1f at worst" % (app, len(body), face.stats["body"], usual, worst)


def check(dist, firmware):
    """the faces of a built dist that the firmware's player opened and drew"""
    faces, passed = kit(firmware), []
    with open(os.path.join(dist, "index3.json"), encoding="utf-8") as f:
        rows = [r for r in json.load(f)["apps"] if r["uses"] == USES]
    for row in rows:
        with zipfile.ZipFile(os.path.join(dist, row["file"])) as z:
            play_once(faces, z.read("data/" + FILE))
        passed.append("%s %s, %d B" % (row["id"], row["version"], row["size"]))
    return passed


def check_row(row, dist, native):
    """one face's row and package as a board's store install holds them, short of opening the face (check)"""
    where = row["id"]
    if row["category"] != CATEGORY or row.get("theme") != "clock" or "runtime" in row or "moved" in row:
        raise native.Refused("%s: not a clock face's row" % where)
    with open(os.path.join(dist, row["file"]), "rb") as f:
        pkg = f.read()
    if len(pkg) != row["size"] or hashlib.sha256(pkg).hexdigest() != row["sha256"]:
        raise native.Refused("%s: the package is not its row's size and sha256" % where)
    with zipfile.ZipFile(io.BytesIO(pkg)) as z:
        if z.namelist() != ["mooboard.json", "icon.png", "data/" + FILE]:
            raise native.Refused("%s: a face is mooboard.json, icon.png, and data/%s" % (where, FILE))
        man = json.loads(z.read("mooboard.json"))
    for key in ("id", "name", "version", "by", "description", "category", "uses", "minFirmware"):
        if man.get(key) != row.get(key):
            raise native.Refused("%s: the manifest's %s is not the index row's" % (where, key))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("pack", help="build faces from the firmware repo, checked by its player")
    p.add_argument("apps", nargs="+", help="the faces' folders, Clock Faces/Name")
    p.add_argument("--firmware", required=True)
    c = sub.add_parser("check", help="play every face of a built dist in the firmware's player")
    c.add_argument("dist")
    c.add_argument("--firmware", required=True)
    args = parser.parse_args(argv)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import build
    try:
        if args.cmd == "pack":
            for app in args.apps:
                print(pack(app, args.firmware, build, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), flush=True)
        else:
            for line in check(args.dist, args.firmware):
                print("facecheck: %s plays" % line)
    except (build.Refused, ValueError, RuntimeError) as refused:
        print("refused: %s" % refused, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
