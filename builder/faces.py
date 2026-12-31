#!/usr/bin/env python3
"""Clock faces as data (the firmware's docs/face-packages.md): pictures and drawing lines the board plays, with no code.

An app folder is a face when its mooboard.json has "uses": "face". It is Clock Faces/<Name>/ with:
  mooboard.json   format 2, minFirmware 0.5.0 or later, and no controls, lights, cores, or api. "settings" (one to four
                  choices) and "takes" (Show seconds, the clock color) are for 0.5.1 and later
  icon.png        32x32, cut from the face itself by pack
  data/face.bin   the face, and nothing beside it
  face.json       {"source": "clock-faces/<id>", "firmware": "<sha it was built from>", "sha256": "<face.bin's>"}, or
                  {"source", "held": true} until pack makes the first two: a plain build leaves it out, a signed one refuses it
  listing/, README.md, LICENSE as any app
  newer/          the same without listing/, a higher version for boards from 0.5.0-alpha.3 on. The face's own files stay as
                  older boards run them. "spots" (where the board draws its small pictures) and "slide" need such a board, so
                  a face that older boards already have takes them here. Neither goes in the index row
index3.json alone lists it, with "theme" "clock", so no board or app that reads index2.json sees one.

What a face may hold is for the firmware's own checker (pw_faces Pack.cpp), and there is no second one here. pack runs it,
and plays every hard minute change, before it writes face.json, and a build takes only the file face.json names. The build
reads the 16 byte header for the sizes and versions.

waiting.txt at the repo's top names the faces, one id a line, that are ready but not offered yet: they are checked as the
others are, and left out of the index, the packages, and listings.json.

faces-firmware.txt there is the one firmware commit every face is built from, the release's. Each build refuses a face
packed at another one. A signed build makes every face again from the firmware repo at that commit, and refuses any that
isn't, byte for byte, the one here. So a new release head goes in the file, and then every face is packed again. The lines
under it are earlier releases' commits. A face with a newer/ may stay as one of them made it, since the newest firmware
draws only the newer one, and boards already have this file.

  python3 builder/faces.py pack "Clock Faces/Candle" ... --firmware FIRMWARE_REPO
      builds data/face.bin and icon.png from the firmware's clock-faces/, checks them there, and writes face.json, and
      the spots and slide of a face that has them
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
KEYS = ("format", "id", "name", "version", "by", "description", "category", "uses", "minFirmware", "boards", "settings", "spots", "slide", "takes")
FILES = ("mooboard.json", "icon.png", "data", RECORD, "listing", "README.md", "LICENSE")
NEWER = "newer"
ASKS_FIRMWARE = "0.5.1"            # the first that reads settings and takes, and plays level 3
TAKES = ("seconds", "color")
SPOTS_FIRMWARE = "0.5.0-alpha.3"   # the first that reads spots, slide, and index3.json's "newer"
# pw_apps Manifest.cpp readPackSpots, but for "pick" and "own", which no face here uses yet
SPOT_KEYS = ("topLeft", "topRight", "bottomLeft", "bottomRight", "top", "bottom", "left", "right")
SPOTS_MAX, SLIDE_MAX = 4, 32
# pw_faces Pack.h kMagic, kFormat, kLevel, kHeadBytes, kFileMax, kBodyMax
MAGIC, FORMAT, LEVEL, HEADER = b"MBFC", 1, 3, 16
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
    return pins(root, build)[0]


def pins(root, build):
    """that commit, then the earlier releases' whose files newer/ leaves as they are"""
    path = os.path.join(root, PIN)
    if not os.path.isfile(path):
        raise build.Refused("%s is missing: it names the firmware commit the clock faces are built from" % PIN)
    shas = build._read(path).decode("utf-8", "replace").split()
    if not shas or not all(re.fullmatch("[0-9a-f]{40}", sha) for sha in shas) or len(set(shas)) != len(shas):
        raise build.Refused("%s must be one whole commit, and any earlier ones under it" % PIN)
    return shas


def held(base, app_id, where, build):
    """a new face that waits for its pack"""
    path = os.path.join(base, RECORD)
    if not os.path.isfile(path):
        return False
    try:
        record = json.loads(build._read(path).decode("utf-8"), object_pairs_hook=build._unique)
    except ValueError:
        return False   # load says what is wrong
    if not isinstance(record, dict) or "held" not in record:
        return False
    if record != {"source": "clock-faces/" + app_id, "held": True} or record["held"] is not True:
        raise build.Refused('%s/%s is {"source": "clock-faces/%s", "held": true} until it is packed' % (where, RECORD, app_id))
    if os.path.exists(os.path.join(base, "data")):
        raise build.Refused("%s is held and has data/%s: pack it again" % (where, FILE))
    return True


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


def check_spots(man, where, build):
    """a face's spots and slide as the board reads them"""
    spots, slide = man.get("spots"), man.get("slide", 0)
    if type(slide) is not int or not 0 <= slide <= SLIDE_MAX:
        raise build.Refused("%s: slide is 0 to %d columns" % (where, SLIDE_MAX))
    if not isinstance(spots, list) or not 1 <= len(spots) <= SPOTS_MAX:
        raise build.Refused("%s: spots is a list of 1 to %d" % (where, SPOTS_MAX))
    for spot in spots:
        if not isinstance(spot, dict) or list(spot) not in (["key", "box"], ["key", "box", "dark"]) or spot["key"] not in SPOT_KEYS \
                or type(spot.get("dark", True)) is not bool:
            raise build.Refused("%s: a spot is a key, a box, and dark" % where)
        box = spot["box"]
        if not isinstance(box, list) or len(box) != 4 or any(type(n) is not int for n in box):
            raise build.Refused("%s: a spot's box is x, y, w, h" % where)
        x, y, w, h = box
        if x < 0 or y < 0 or not 8 <= w or not 7 <= h <= 20 or x + w > 128 or y + h > 32:
            raise build.Refused("%s: a spot's box is on the panel, 8 wide and 7 to 20 tall" % where)
    if len({spot["key"] for spot in spots}) != len(spots):
        raise build.Refused("%s: a spot is there twice" % where)
    if build.firmware_floor(man["minFirmware"]) < build.firmware_floor(SPOTS_FIRMWARE):
        raise build.Refused("%s: spots need minFirmware %s or later" % (where, SPOTS_FIRMWARE))


def check_asks(man, level, where, build):
    """a face's settings and takes as the board reads them (pw_apps Manifest.cpp readPackAsks), with the level they need"""
    settings, takes = man.get("settings"), man.get("takes")
    if settings is not None:
        build.check_settings(settings, where)
        if not 1 <= len(settings) <= 4 or any(s["type"] != "choice" for s in settings) \
                or any(not " " <= c <= "~" for s in settings for word in s["options"] for c in word):
            raise build.Refused("%s: a face's settings are one to four choices of plain letters" % where)
    if takes is not None and takes not in ([TAKES[0]], [TAKES[1]], list(TAKES)):
        raise build.Refused("%s: takes is seconds, color, or both" % where)
    asks = settings is not None or takes is not None
    if asks != (level > 2):
        raise build.Refused("%s: a face with settings or takes is level 3, and this one is %d" % (where, level))
    if asks and build.firmware_floor(man["minFirmware"]) < build.firmware_floor(ASKS_FIRMWARE):
        raise build.Refused("%s: settings and takes need minFirmware %s or later" % (where, ASKS_FIRMWARE))


def load_newer(root, category, folder, own, build, floor=None):
    """(manifest, icon, package, file name) of a face's version for newer boards, or None"""
    if not os.path.isdir(os.path.join(root, category, folder, NEWER)):
        return None
    where = "%s/%s/%s" % (category, folder, NEWER)
    man, icon, package, boards, _, _ = load(root, category, folder, build, floor, NEWER)
    for key in ("id", "by", "category"):
        if man[key] != own[key]:
            raise build.Refused("%s: %s must be the face's own" % (where, key))
    if boards != own.get("boards", list(build.BOARDS)):
        raise build.Refused("%s: boards must be the face's own" % where)
    if build.order(man["version"]) <= build.order(own["version"]):
        raise build.Refused("%s: version must be above %s, the one older boards run" % (where, own["version"]))
    if build.firmware_floor(man["minFirmware"]) < build.firmware_floor(SPOTS_FIRMWARE):
        raise build.Refused("%s: minFirmware must be %s or later, or older boards run it too" % (where, SPOTS_FIRMWARE))
    return man, icon, package, "%s-%s.mooboard" % (man["id"], man["version"])


def load(root, category, folder, build, floor=None, inner=None):
    """a face as build.load_app returns an app + `inner` for its version in that folder"""
    where, base = "%s/%s" % (category, folder), os.path.join(root, category, folder)
    if inner:
        where, base = "%s/%s" % (where, inner), os.path.join(base, inner)
    if category != CATEGORY:
        raise build.Refused("%s: a face is a %s app" % (where, CATEGORY))
    for name in build._visible(os.listdir(base)):
        if name not in (tuple(n for n in FILES if n != "listing") if inner else FILES + (NEWER,)):
            raise build.Refused("%s/%s is not part of a clock face (%s)" % (where, name, ", ".join(FILES)))
    if not os.path.isfile(os.path.join(base, "mooboard.json")):
        raise build.Refused("%s/mooboard.json is missing" % where)
    man = build.check_manifest(build._read(os.path.join(base, "mooboard.json")), category, folder)
    waits = not inner and held(base, man["id"], where, build)
    for name in () if waits else ("icon.png", RECORD):
        if not os.path.isfile(os.path.join(base, name)):
            raise build.Refused("%s/%s is missing" % (where, name))
    for key in man:
        if key not in KEYS:
            raise build.Refused("%s/mooboard.json: a face takes no %s" % (where, key))
    if build.firmware_floor(man.get("minFirmware", "0.0.0")) < build.firmware_floor(MIN_FIRMWARE):
        raise build.Refused("%s: a face needs minFirmware %s or later" % (where, MIN_FIRMWARE))
    if "spots" in man or "slide" in man:
        check_spots(man, where + "/mooboard.json", build)
    least = build.raised(man["minFirmware"], floor)
    if build.firmware_floor(least) >= build.firmware_floor(man["minFirmware"]):   # a bare 0.5.0 would let its alphas in
        man["minFirmware"] = least
    if waits:
        raise build.Held(where, man, None, "data/" + FILE, "faces.py")
    icon = build._read(os.path.join(base, "icon.png"))
    build.check_icon(icon, where + "/icon.png")
    data = os.path.join(base, "data")
    if not os.path.isdir(data) or build._visible(os.listdir(data)) != [FILE]:
        raise build.Refused("%s: a face is data/%s alone" % (where, FILE))
    body = build._read(os.path.join(data, FILE))
    man["unpacked"] = unpacked(body, "%s/data/%s" % (where, FILE), build)
    check_asks(man, body[6], where + "/mooboard.json", build)
    try:
        record = json.loads(build._read(os.path.join(base, RECORD)).decode("utf-8"), object_pairs_hook=build._unique)
    except ValueError:
        raise build.Refused("%s/%s is not valid JSON" % (where, RECORD))
    if not isinstance(record, dict) or set(record) != {"source", "firmware", "sha256"} \
            or record["source"] != "clock-faces/" + man["id"] or not re.fullmatch("[0-9a-f]{40}", str(record["firmware"])):
        raise build.Refused('%s/%s is {"source": "clock-faces/%s", "firmware": sha, "sha256": hex}' % (where, RECORD, man["id"]))
    pin, *earlier = pins(root, build)
    if record["firmware"] != pin and not (record["firmware"] in earlier and not inner and os.path.isdir(os.path.join(base, NEWER))):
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
    for folder in folders:
        base = os.path.join(top, folder)
        if held(base, json.loads(build._read(os.path.join(base, "mooboard.json")))["id"], CATEGORY + "/" + folder, build):
            raise build.Refused("%s/%s is held: pack it before a signed build" % (CATEGORY, folder))
    at_pin(firmware, build, root)
    try:
        made = kit(firmware)
    except ImportError as missing:
        raise build.Refused("a signed build makes the clock faces again and needs numpy and pillow (%s)" % missing)
    folders += [folder + "/" + NEWER for folder in folders if os.path.isdir(os.path.join(top, folder, NEWER))]
    for folder in folders:
        base = os.path.join(root, CATEGORY, folder)
        man = json.loads(build._read(os.path.join(base, "mooboard.json")))
        app_id = man["id"]
        if os.path.isdir(os.path.join(base, NEWER)):   # as an earlier release made it, by its sha256 (load)
            if json.loads(build._read(os.path.join(base, RECORD)))["firmware"] in pins(root, build)[1:]:
                continue
        if app_id in made.names() and not os.path.isdir(os.path.join(base, NEWER)):
            check_fields(man, made, "%s/%s" % (CATEGORY, folder), build)
        body = made.face(app_id).bytes() if app_id in made.names() else None
        for name, want in (("data/" + FILE, body), ("icon.png", body and made.icon(app_id, body))):
            if want != build._read(os.path.join(base, name)):
                raise build.Refused("%s/%s/%s is not the one the pinned firmware makes: pack it again" % (CATEGORY, folder, name))
    return len(folders)


def check_fields(man, made, where, build):
    """a face's version, spots, and settings are the firmware's"""
    own = dict(made.spec(man["id"]))
    if own.get("settings"):
        own["settings"] = made.settings_of(man["id"])
    for key, none in (("version", None), ("settings", None), ("spots", None), ("slide", 0), ("takes", None)):
        if own.get(key, none) != man.get(key, none):
            raise build.Refused("%s: %s is %s in the pinned firmware, not %s" % (
                where, key, json.dumps(own.get(key, none)), json.dumps(man.get(key, none))))


def pack(app, firmware, build, root):
    """data/face.bin, icon.png, and face.json from the firmware's clock-faces/<id>, checked and played there"""
    base = os.path.join(root, app)
    man = json.loads(build._read(os.path.join(base, "mooboard.json")))
    source, pin = "clock-faces/" + man["id"], at_pin(firmware, build, root)
    faces = kit(firmware)
    if man["id"] not in faces.names():
        raise build.Refused("%s is not a finished face in the firmware repo" % man["id"])
    own, older = faces.spec(man["id"]), os.path.isdir(os.path.join(base, NEWER))
    if own["name"] != man["name"]:
        raise build.Refused("%s: name is %s there, not %s" % (app, own["name"], man["name"]))
    if not older:
        moved = man
        if "spots" in man and "spots" in own:   # where they are is the firmware's to say
            moved = dict(man, spots=[{k: s[k] for k in ("key", "box", "dark") if k in s} for s in own["spots"]])
            moved.pop("slide", None)
            moved.update({"slide": own["slide"]} if own.get("slide") else {})
            check_spots(moved, app, build)
        if own.get("settings") or own.get("takes"):   # and what it takes
            moved = dict(moved, settings=faces.settings_of(man["id"]), takes=own["takes"])
            moved = {k: moved[k] for k in KEYS if moved.get(k)}
        check_fields(moved, faces, app, build)
    face = faces.face(man["id"])
    body = face.bytes()
    unpacked(body, app, build)
    if older and body != build._read(os.path.join(base, "data", FILE)):
        raise build.Refused("%s: the firmware makes only its newer version now, and boards already have this one" % app)
    worst, _at, usual = faces.walk(body)   # every hard minute change by day and night + it stops at one too slow to draw
    if not older and moved != man:
        with open(os.path.join(base, "mooboard.json"), "w", encoding="utf-8") as f:
            f.write(json.dumps(moved, ensure_ascii=False, indent=2) + "\n")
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
        index = json.load(f)
    rows = [r for r in index["apps"] + index.get("newer", []) if r["uses"] == USES]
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
