#!/usr/bin/env python3
"""Native apps u1228: an app whose code is a signed package the board runs from PSRAM (firmware docs/native-packages.md).

An app folder is native when its mooboard.json is format 4 with "runtime": "native1". It holds:
  mooboard.json   format, id, name, version, by, description, category, runtime, arch, minFirmware, boards
                  (sdk and code may be left out: the builder writes them from app.mbnp, and checks them if given)
  icon.png        32x32, as every app
  app.mbnp        the signed package (the firmware's tools/native_pkg.py), or none when native.json names a source
  native.json     {"source": "native-apps/<id>", "firmware": "<sha it was built from>", "sha256": "<app.mbnp's>"}
                  or {"source", "held": true} until pack writes the signed app.mbnp (build.py Held). A held one may name
                  the "firmware" commit pack must build, and "was", the version that commit gives it, when an older code
                  goes out under a new version (looks.py back)
  data/, listing/, README.md, LICENSE as any app, and data/<Font>-OFL.txt, the license of a font its code carries

An app that was never built in, in Ambiance, Lifestyle, Games, or Tools, needs minFirmware 0.5.1. It may take settings,
controls, input, lights, and requires of its own, the firmware's package.json's. index3.json alone lists it, as older boards
and phones would show it and can't run it.

An app that left the firmware keeps its folder, and its package's folder is <App>/native/ with the same files but no
listing/ and an icon.png of its own only if it differs. Its mooboard.json names the app as the app's own does, at a
new major version, 2.0.0 at least. Its settings and controls are its own, from the firmware's package.json, and exactly the
board's key table's (sheet_problem). The app's own listing stays as it is for older boards. "moved", the renderer the app had in
the firmware, comes from moved_from.json (the firmware's tools/moved_from.json, the apps that were built in): the builder
writes it after "code", and checks one that is given. index3.json alone lists it (build.py index3_row), so
0.4.10 boards go on with the renderer in their firmware. From sdk 1.4 the manifest names data/'s files with their bytes
and sha256.

A part may have a newer version for index3.json's boards alone, in the same <App>/native/ folder: a higher version with a
minFirmware that 0.5.0-alpha.1 does not meet. index2.json goes on with the part's own.

The package goes out as mooboard.json, icon.png, app.mbnp, then data/ by name, and its index2.json row carries
"uses" and "runtime" "native1". The legacy index.json never lists it. A part, mooboard.json's "part" naming the
built-in app it draws for (NATIVE_PARTS, the firmware's Store.h kNativeStandIns), is no app of its own: its row goes
in index2.json's "parts" and never "apps", so no store lists it, and the board installs it when that built-in is on
(src/firmware/services/Apps.cpp stepNativeSports). "part" stays out of the packaged manifest. A music look's
row goes in index2.json's "themes" (build.py THEMES), and a calendar theme's in index3.json alone (CALENDARS). The code is signed by the store's native key
(the firmware's pw_native/NativeKey.h), checked here as the board checks it; the catalog key signs the index as
always. native-floor.bin at the repo's top, a signed floor list (native_pkg.py floor), goes in both indexes as
"nativeFloor".

  python3 builder/native.py pack "Lifestyle/Sports screens" --firmware FIRMWARE_REPO --key NATIVE_KEY_PEM
      builds the source native.json names in the firmware repo, signs it, writes app.mbnp, its fonts' licenses, and
      native.json, for each folder given
  python3 builder/native.py boardcheck dist [--firmware FIRMWARE_REPO]
      checks every native row in dist/index2.json and its package as a board's store install does
  python3 builder/native.py floor sports-screens=1.0.2 dice=none --serial 2 --key NATIVE_KEY_PEM
      writes native-floor.bin, as the firmware's native_pkg.py floor does, signed through openssl

Python 3 standard library and the openssl command only.
"""
import argparse
import base64
import hashlib
import importlib.util
import io
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import zipfile

MAGIC = b"MBNP"
FORMAT = 1
HEADER = 48
SIGNATURE = 64
# the newest sdk a firmware runs (pw_native Sdk.h) + a package above it waits for a newer firmware
SDK_MAJOR = 1
SDK_MINOR = 7   # 1.2 the song's words, 1.3 a package's own font, 1.4 the store apps, 1.5 the calendar, 1.6 the weather, 1.7 sound
# the first firmware with a minor + a 0.5.0 board refuses a package above its own 1.5
SDK_FIRMWARE = {6: "0.5.1", 7: "0.5.1"}
# pw_native Package.h Limits and the relocation word's bits
TEXT_MAX, DATA_MAX, BSS_MAX, RELOC_MAX = 256 * 1024, 1024 * 1024, 4 * 1024 * 1024, 65536
OFFSET_MASK, SITE_DATA, TARGET_DATA = 0x0FFFFFFF, 1 << 28, 1 << 29
CODE_CAP = 2 * 1024 * 1024   # pw_apps Manifest.h kNativeCodeCap
STACK_CALL = 512   # Package.h kStackCallBytes
# the chip each board runs (Package.h nativeArch) + native packages are built for the s3 alone today
ARCHES = {"esp32s3": "s3"}
NATIVE_FIRMWARE = "0.5.0-alpha.1"   # the first firmware with the loader and manifest format 4
RUNTIME = "native1"
# mooboard.json format 4 in the board's key order (Manifest.cpp kFormat4) + what this builder writes of it
ORDER = ("format", "id", "name", "version", "by", "description", "category", "runtime", "sdk", "arch", "code",
         "moved", "files", "input", "minFirmware", "api", "requires", "boards", "cores", "settings", "controls", "lights",
         "statusIcon")
KEYS = ("format", "id", "name", "version", "by", "description", "category", "runtime", "sdk", "arch", "code",
        "minFirmware", "boards", "part")
# what a moved app's manifest repeats from the app's own, and what it may add
SAME = ("id", "name", "by", "description", "category", "lights")
MOVED_KEYS = KEYS[:-1] + ("moved", "settings", "controls", "lights", "input")
# a native app that was never built in: its own app, or a scene in Ambiance + index3.json alone lists it
NEW_CATEGORIES = ("Ambiance", "Lifestyle", "Games", "Tools")
NEW_FIRMWARE = "0.5.1"
NEW_KEYS = KEYS[:-1] + ("requires", "settings", "controls", "lights", "input")
SCENE_TEXTS = 2   # the board hands a scene two text settings at most
MOVED_VERSION = "2.0.0"   # so a 0.4 board never calls it an update of the app it draws itself
# 0.5.0-alpha.2 copies config.json's old section over an update of these, and drops a pin (the firmware's c16250)
OLD_SETTINGS, OLD_SETTINGS_FIRMWARE = ("life", "plasma", "starfield"), "0.5.0-alpha.3"
INPUTS = ("keys",)
FILES_SDK = 4   # the first minor whose board reads a package's files and input
FILES_CAP = 512 * 1024
FILES_MAX = 4
FILE_NAME = re.compile(r"[a-z0-9._-]{1,31}")
# the apps that were built in, by id, and the renderer each had + the firmware's own list
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "moved_from.json"), encoding="utf-8") as _moved:
    MOVED_FROM = json.load(_moved)
# a part's id and the built-in app it draws for, as the firmware's Store.h kNativeStandIns pairs them
NATIVE_PARTS = {"sports-screens": "sports"}
NEEDED = ("format", "id", "name", "version", "by", "description", "category", "runtime", "arch", "minFirmware",
          "boards")
FILES = ("mooboard.json", "icon.png", "app.mbnp", "native.json", "data", "listing", "README.md", "LICENSE")
NATIVE_DIR = "native"   # a moved app's package, inside the app's folder
CODE = "app.mbnp"
RECORD = "native.json"
LICENSE_FILE = re.compile(r"[A-Za-z0-9]{1,32}-OFL\.txt")
FLOOR_FILE = "native-floor.bin"
FLOOR_MAGIC = b"MBNF"
FLOOR_ROWS_MAX = 64
FLOOR_NONE = 0xFFFFFFFF
SDK = re.compile(r"(0|[1-9][0-9]{0,4})\.(0|[1-9][0-9]{0,4})")
SHA = re.compile(r"[0-9a-f]{64}")
GIT_SHA = re.compile(r"[0-9a-f]{40}")
P256_SPKI_PREFIX = bytes.fromhex("3059301306072a8648ce3d020106082a8648ce3d03010703420004")
# the public half of the store's native key, X || Y (firmware pw_native/NativeKey.h, fingerprint 401b874d) + the
# private half is the owner's and never in this repo
STORE_KEY = bytes.fromhex(
    "41d99f177e7e04b28ba372ae21767e2ca1a9d93dd369c7c5cb15ac54d6b1e7b2"
    "3cafc03b4d4d349e5af3128f5694e3be8f9ee45205742f68365fb4d4158a6df1")
STORE_KEY_FINGERPRINT = "401b874d559f2caa759e54d71a2ef842c2f94133414007d8b4a1e05d86ff4124"


class Refused(Exception):
    """a reason to stop said in one line (build.py puts its own in its place)"""


class Options:
    """what a build knows of native apps: the keys it trusts, openssl, and for a source build the firmware repo and
    the native key"""

    def __init__(self, trust=None, openssl="openssl", firmware=None, key=None, sdk_minor=None):
        self.sdk_minor = sdk_minor or (firmware_sdk(firmware)[1] if firmware else SDK_MINOR)
        self.trust = list(trust) if trust is not None else [STORE_KEY]
        self.openssl = openssl
        self.firmware = firmware
        self.key = key


# ---- the code -------------------------------------------------------------------------------------------------------

def app_tag(app_id):
    """the header's name for an app: the first 4 bytes of sha256 of its id, little end (Package.cpp appTag)"""
    return struct.unpack("<I", hashlib.sha256(app_id.encode()).digest()[:4])[0]


def pack_version(text):
    """a.b.c as the header carries it, or None past the board's ranges (Package.cpp packVersion)"""
    parts = text.split(".")
    if len(parts) != 3 or not all(p.isdigit() for p in parts):
        return None
    a, b, c = (int(p) for p in parts)
    if a > 255 or b > 255 or c > 65535:
        return None
    return a << 24 | b << 16 | c


def parse(blob):
    """a package's header as the board's pw_native parse reads it + Refused with the board's refusal name"""
    if len(blob) < HEADER + SIGNATURE:
        raise Refused("short")
    if blob[:4] != MAGIC:
        raise Refused("magic")
    fmt, head, major, minor, text, data, bss, relocs, entry, tag, version, stack = struct.unpack_from(
        "<HHHHIIIIIIII", blob, 4)
    if fmt != FORMAT or head != HEADER or any(blob[44:HEADER]):
        raise Refused("format")
    if (text == 0 or text > TEXT_MAX or data > DATA_MAX or bss > BSS_MAX or relocs > RELOC_MAX
            or (text | data | bss) % 4):
        raise Refused("sizes")
    if HEADER + text + data + 4 * relocs + SIGNATURE != len(blob):
        raise Refused("sizes")
    if entry % 4 or entry >= text:
        raise Refused("entry")
    at_text, at_data, at_relocs = HEADER, HEADER + text, HEADER + text + data
    for i in range(relocs):
        r, = struct.unpack_from("<I", blob, at_relocs + 4 * i)
        if r & 0xC0000000:
            raise Refused("reloc")
        site, in_data = r & OFFSET_MASK, bool(r & SITE_DATA)
        if site % 4 or site + 4 > (data if in_data else text):
            raise Refused("reloc")
        word, = struct.unpack_from("<I", blob, (at_data if in_data else at_text) + site)
        if word > ((data + bss) if r & TARGET_DATA else text):
            raise Refused("reloc")
    return {"sdkMajor": major, "sdkMinor": minor, "text": text, "data": data, "bss": bss, "relocs": relocs,
            "entry": entry, "tag": tag, "version": version, "stack": stack}


def _der_int(value):
    raw = value.lstrip(b"\x00") or b"\x00"
    if raw[0] & 0x80:
        raw = b"\x00" + raw
    return b"\x02" + bytes([len(raw)]) + raw


def raw_to_der(sig):
    """r || s as openssl's DER ECDSA-Sig-Value"""
    body = _der_int(sig[:32]) + _der_int(sig[32:])
    return b"\x30" + bytes([len(body)]) + body


def der_to_raw(der):
    """openssl's DER ECDSA-Sig-Value as r || s, 32 bytes each"""
    if len(der) < 8 or der[0] != 0x30 or der[1] != len(der) - 2:
        raise Refused("openssl made no ECDSA signature")
    out, at = b"", 2
    for _ in range(2):
        if der[at] != 0x02:
            raise Refused("openssl made no ECDSA signature")
        n = der[at + 1]
        value = der[at + 2:at + 2 + n].lstrip(b"\x00")
        if len(value) > 32:
            raise Refused("openssl made no P-256 signature")
        out += value.rjust(32, b"\x00")
        at += 2 + n
    return out


def _openssl(openssl, args, data=None):
    result = subprocess.run([openssl] + list(args), input=data, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    return result.returncode, result.stdout


def fingerprint(xy):
    return hashlib.sha256(P256_SPKI_PREFIX + xy).hexdigest()


def verify(body, sig, xy, openssl="openssl"):
    """the board's verifySignedBytes: a P-256 signature (r || s) over sha256(body) by the key X || Y"""
    if len(sig) != 64 or not any(sig[:32]) or not any(sig[32:]):
        return False
    pem = (b"-----BEGIN PUBLIC KEY-----\n" + base64.encodebytes(P256_SPKI_PREFIX + xy)
           + b"-----END PUBLIC KEY-----\n")
    scratch = tempfile.mkdtemp()
    try:
        public, signature = os.path.join(scratch, "public.pem"), os.path.join(scratch, "code.der")
        with open(public, "wb") as f:
            f.write(pem)
        with open(signature, "wb") as f:
            f.write(raw_to_der(sig))
        code, _ = _openssl(openssl, ["dgst", "-sha256", "-verify", public, "-signature", signature], body)
    finally:
        shutil.rmtree(scratch)
    return code == 0


def public_key(key, openssl="openssl"):
    """X || Y of a P-256 private key in PEM + the private half is never read into Python"""
    code, spki = _openssl(openssl, ["ec", "-in", key, "-pubout", "-outform", "DER"])
    if code or not spki.startswith(P256_SPKI_PREFIX) or len(spki) != len(P256_SPKI_PREFIX) + 64:
        raise Refused("%s is not an ECDSA P-256 key" % key)
    return spki[len(P256_SPKI_PREFIX):]


def sign(body, key, openssl="openssl"):
    """body and its P-256 signature (r || s) by the PEM key at `key`, as native_pkg.py signs + checked before kept"""
    code, der = _openssl(openssl, ["dgst", "-sha256", "-sign", key], body)
    if code:
        raise Refused("openssl could not sign with %s" % key)
    sig = der_to_raw(der)
    if not verify(body, sig, public_key(key, openssl), openssl):
        raise Refused("openssl could not verify the signature it just made")
    return body + sig


def check_code(blob, man, where, options):
    """app.mbnp as a board's store install checks it: whole, an sdk a firmware runs, the manifest's app and version
    under its signature, a stack bound, and signed by a key the build trusts"""
    if len(blob) > CODE_CAP:
        raise Refused("%s/%s is %d bytes, over the %d a board takes" % (where, CODE, len(blob), CODE_CAP))
    try:
        info = parse(blob)
    except Refused as refused:
        raise Refused("%s/%s is not a native package (%s)" % (where, CODE, refused))
    if info["sdkMajor"] != SDK_MAJOR or info["sdkMinor"] > options.sdk_minor:
        raise Refused("%s/%s needs sdk %d.%d; boards run %d.0 to %d.%d" % (
            where, CODE, info["sdkMajor"], info["sdkMinor"], SDK_MAJOR, SDK_MAJOR, options.sdk_minor))
    if info["tag"] != app_tag(man["id"]) or info["version"] != pack_version(man["version"]):
        raise Refused("%s/%s is another app's or version's, not %s %s" % (where, CODE, man["id"], man["version"]))
    if info["stack"] == 0:
        raise Refused("%s/%s has no stack bound; boards refuse it" % (where, CODE))
    body, sig = blob[:-SIGNATURE], blob[-SIGNATURE:]
    if not any(verify(body, sig, xy, options.openssl) for xy in options.trust):
        raise Refused("%s/%s is not signed by the store's native key (%s)" % (
            where, CODE, ", ".join(fingerprint(xy)[:8] for xy in options.trust)))
    return info


# ---- the manifest ---------------------------------------------------------------------------------------------------

def manifest_bytes(man):
    """mooboard.json as the board's writer lays out format 4: its key order, indent 2, one newline at the end"""
    return (json.dumps({key: man[key] for key in ORDER if key in man}, ensure_ascii=False, indent=2)
            + "\n").encode()


def moved_of(app_id, given=None):
    """the renderer this app had in the firmware, and `given` must be it (the firmware's native_pkg.py moved_of)"""
    had = MOVED_FROM.get(app_id)
    if had is None:
        raise Refused('%s was never built in, so it has no "moved"' % app_id)
    if given is not None and given != had:
        raise Refused('%s was "%s", not %s' % (app_id, had, json.dumps(given)))
    return had


def sheet_problem(man, build):
    """how a moved app's settings and controls differ from the board's key table for the renderer it had, or None: the same
    keys in the same order, each of its type, with its count of options, characters, or items + a board takes a package
    that brings none, and the phone then shows none"""
    table = dict(build.EARLY_KEYS, **build.RENDERER_KEYS).get(man["moved"], {"settings": {}, "controls": {}})
    for part in ("settings", "controls"):
        want, rows = table[part], man.get(part, [])
        has = list(dict.fromkeys(row["key"] for row in rows))   # a button may come again with another arg
        for keys, words in ((set(want) - set(has), "has no %s, which the board's key table has"),
                            (set(has) - set(want), "has an unknown %s, which the board's key table lacks")):
            if keys:
                return "%s %s" % (part, words % ", ".join(sorted(keys)))
        if has != list(want):
            return "%s are in the order %s, and the board's key table has %s" % (part, ", ".join(has), ", ".join(want))
        for row in rows:
            kind, count = want[row["key"]]
            if row["type"] != kind:
                return "%s: %s is a %s, and the board's key table says %s" % (part, row["key"], row["type"], kind)
            if kind == "choice" and len(row["options"]) != count:
                return "%s: %s has %d options, and the board's key table says %d" % (part, row["key"], len(row["options"]), count)
            if kind in ("text", "list") and row["max"] != count:
                return "%s: %s takes %d, and the board's key table says %d" % (part, row["key"], row["max"], count)
    return None


def check_finished(package, name, build):
    """a moved app's finished package, read back: the sheet a board will take from it"""
    with zipfile.ZipFile(io.BytesIO(package)) as z:
        man = json.loads(z.read("mooboard.json").decode("utf-8"))
    why = sheet_problem(man, build)
    if why:
        raise build.Refused("%s: %s" % (name, why))


def check_input(man, where, build):
    asked = man.get("input", ["keys"])
    if not isinstance(asked, list) or not asked or any(i not in INPUTS for i in asked) or len(set(asked)) != len(asked):
        raise build.Refused("%s: input must be a list of %s" % (where, ", ".join(INPUTS)))


def is_new(man, category, build):
    """an app of its own that only boards from index3.json's list run, and no look or part"""
    return category in NEW_CATEGORIES and "part" not in man and not build.met_by_index2(man["minFirmware"])


def check_new(man, category, where, build):
    """an app that was never built in, as a 0.5.1 board takes it: its sheet is its own, read by place"""
    if "part" in man or build.order(man["minFirmware"]) < build.order(NEW_FIRMWARE):
        raise build.Refused("%s: a new native app needs minFirmware %s or later, and is no part" % (where, NEW_FIRMWARE))
    if man["id"] in MOVED_FROM:
        raise build.Refused("%s: %s was built in, so its package goes in %s/" % (where, man["id"], NATIVE_DIR))
    settings, controls = man.get("settings", []), man.get("controls", [])
    build.check_settings(settings, where)
    build.check_controls(controls, settings, where, sends=True)
    if category == "Ambiance":
        if any(key in man for key in ("controls", "input", "requires", "lights")):
            raise build.Refused("%s: a scene takes settings alone" % where)
        if sum(s["type"] == "text" for s in settings) > SCENE_TEXTS:
            raise build.Refused("%s: a scene takes %d text settings at most" % (where, SCENE_TEXTS))
    if "requires" in man:
        parts = man["requires"]
        if (not isinstance(parts, list) or not 1 <= len(parts) <= 8 or len(set(map(str, parts))) != len(parts)
                or any(c not in build.CAPS for c in parts)):
            raise build.Refused("%s: requires must be 1 to 8 of %s, each once" % (where, ", ".join(build.CAPS)))
    check_input(man, where, build)


def check_manifest(body, category, folder, build, app=None):
    """format 4's fields as this builder writes them + build.py's rules for the shared ones + `app` the app's own
    manifest when this is the package of one that left the firmware, or a part's own row when this is its newer version"""
    where = "%s/%s/%smooboard.json" % (category, folder, "" if app is None else NATIVE_DIR + "/")
    newer = app is not None and app["uses"] == RUNTIME
    keys = KEYS if app is None or newer else MOVED_KEYS
    if app is None and category in NEW_CATEGORIES:
        keys += tuple(k for k in NEW_KEYS if k not in keys)
    if len(body) > build.MANIFEST_CAP:
        raise build.Refused("%s is over 8 KB" % where)
    try:
        man = json.loads(body.decode("utf-8"), object_pairs_hook=build._unique)
    except ValueError:
        raise build.Refused("%s is not valid JSON (or repeats a key)" % where)
    if not isinstance(man, dict):
        raise build.Refused("%s is not a JSON object" % where)
    for key in man:
        if key not in keys:
            raise build.Refused("%s: %s is not a key a native app takes yet (%s)" % (where, key, ", ".join(keys)))
    for key in NEEDED:
        if key not in man:
            raise build.Refused("%s needs %s" % (where, key))
    if type(man["format"]) is not int or man["format"] != 4 or man["runtime"] != RUNTIME:
        raise build.Refused('%s: a native app is format 4 with runtime "%s"' % (where, RUNTIME))
    if not isinstance(man["id"], str) or not build.ID.fullmatch(man["id"]):
        raise build.Refused("%s: id must be 1 to 32 of a-z, 0-9 and -" % where)
    if not build._label(man["name"], build.NAME_MAX) or man["name"] != folder:
        raise build.Refused("%s: name must be the folder's name, %s, %d characters at most" % (
            where, folder, build.NAME_MAX))
    if (not isinstance(man["version"], str) or not build.SEMVER.fullmatch(man["version"])
            or pack_version(man["version"]) is None):
        raise build.Refused("%s: version must be X.Y.Z with X and Y 255 and Z 65535 at most" % where)
    if not isinstance(man["by"], str) or not build.BY.fullmatch(man["by"]):
        raise build.Refused("%s: by must be a GitHub-style name" % where)
    if not build._text(man["description"], build.DESCRIPTION_MAX):
        raise build.Refused("%s: description must be 1 to %d characters on one line" % (
            where, build.DESCRIPTION_MAX))
    if man["category"] != category:
        raise build.Refused("%s: category must be %s, its folder" % (where, category))
    if man["arch"] not in ARCHES:
        raise build.Refused("%s: arch must be %s, the chips native packages are built for" % (
            where, ", ".join(ARCHES)))
    if man["boards"] != [ARCHES[man["arch"]]]:
        raise build.Refused('%s: an %s package runs on boards ["%s"] alone' % (where, man["arch"],
                                                                               ARCHES[man["arch"]]))
    least = man["minFirmware"]
    if not isinstance(least, str) or not build.FIRMWARE.fullmatch(least) \
            or build.order(least) < build.order(NATIVE_FIRMWARE):
        raise build.Refused("%s: a native app needs minFirmware %s or later" % (where, NATIVE_FIRMWARE))
    if newer:
        for key in SAME + ("part",):
            if man.get(key) != app.get(key):
                raise build.Refused("%s: %s must be the part's own" % (where, key))
        if build.order(man["version"]) <= build.order(app["version"]):
            raise build.Refused("%s: version must be above %s, the one older boards run" % (where, app["version"]))
        if build.met_by_index2(least):
            raise build.Refused("%s: minFirmware must be above %s, which reads index2.json" % (where, build.INDEX2_NEWEST))
    elif app is not None:
        for key in SAME:
            if man.get(key) != app.get(key):
                raise build.Refused("%s: %s must be the app's own" % (where, key))
        try:
            man["moved"] = moved_of(man["id"], man.get("moved"))
        except Refused as refused:
            raise build.Refused("%s: %s" % (where, refused))
        if app["uses"] != man["moved"]:
            raise build.Refused('%s: the app\'s own uses is %s, not "%s"' % (where, app["uses"], man["moved"]))
        # its settings and controls are the package's own, whatever the listing for older boards has
        build.check_settings(man.get("settings", []), where)
        build.check_controls(man.get("controls", []), man.get("settings", []), where)
        why = sheet_problem(man, build)
        if why:
            raise build.Refused("%s: %s" % (where, why))
        if man["id"] in OLD_SETTINGS and man["version"] != MOVED_VERSION and \
                build.firmware_floor(least) < build.firmware_floor(OLD_SETTINGS_FIRMWARE):
            raise build.Refused("%s: an update of %s needs minFirmware %s, as older boards may copy old settings over it" % (
                where, man["id"], OLD_SETTINGS_FIRMWARE))
        if build.order(man["version"]) < build.order(MOVED_VERSION):
            raise build.Refused("%s: a moved app's version is %s or later" % (where, MOVED_VERSION))
        if build.order(man["version"]) <= build.order(app["version"]):
            raise build.Refused("%s: version must be above %s, the one older boards run" % (where, app["version"]))
        check_input(man, where, build)
    elif any(key in man for key in NEW_KEYS if key not in KEYS) or is_new(man, category, build):
        check_new(man, category, where, build)
    if "part" in man and NATIVE_PARTS.get(man["id"]) != man["part"]:
        raise build.Refused("%s: part must be the built-in app the firmware draws %s for (%s)" % (
            where, man["id"], ", ".join("%s for %s" % kv for kv in sorted(NATIVE_PARTS.items()))))
    if man["id"] in NATIVE_PARTS and "part" not in man:
        raise build.Refused('%s: %s is a part of %s; give "part": "%s" so no store lists it' % (
            where, man["id"], NATIVE_PARTS[man["id"]], NATIVE_PARTS[man["id"]]))
    if "sdk" in man and (not isinstance(man["sdk"], str) or not SDK.fullmatch(man["sdk"])):
        raise build.Refused("%s: sdk must be major.minor" % where)
    if "code" in man:
        code = man["code"]
        if (not isinstance(code, dict) or list(code) != ["bytes", "sha256"] or not build._int(code["bytes"], 1, CODE_CAP)
                or not isinstance(code["sha256"], str) or not SHA.fullmatch(code["sha256"])):
            raise build.Refused("%s: code must be {\"bytes\": n, \"sha256\": hex} of app.mbnp" % where)
    return man


# ---- the source -----------------------------------------------------------------------------------------------------

def read_record(base, where, build):
    path = os.path.join(base, RECORD)
    if not os.path.isfile(path):
        return None
    try:
        record = json.loads(build._read(path).decode("utf-8"), object_pairs_hook=build._unique)
    except ValueError:
        raise build.Refused("%s/%s is not valid JSON" % (where, RECORD))
    if (not isinstance(record, dict) or set(record) - {"source", "firmware", "sha256", "held", "was"}
            or ("was" in record and (not isinstance(record["was"], str) or not build.SEMVER.fullmatch(record["was"])
                                     or "firmware" not in record))
            or record.get("held", True) is not True or ("held" in record and "sha256" in record)
            or not isinstance(record.get("source"), str)
            or not re.fullmatch(r"native-apps/[a-z0-9-]{1,32}", record["source"])
            or ("firmware" in record and not (isinstance(record["firmware"], str)
                                              and GIT_SHA.fullmatch(record["firmware"])))
            or ("sha256" in record and not (isinstance(record["sha256"], str) and SHA.fullmatch(record["sha256"])))):
        raise build.Refused('%s/%s is {"source": "native-apps/<id>", "firmware": sha, "sha256": hex}'
                            % (where, RECORD))
    return record


def firmware_sha(firmware, source):
    """the firmware repo's commit, refused when the package's sources there differ from it"""
    def git(*args):
        result = subprocess.run(["git", "-C", firmware] + list(args), stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if result.returncode:
            raise Refused("git %s in %s failed" % (args[0], firmware))
        return result.stdout.decode().strip()
    with open(os.path.join(firmware, source, "package.json"), encoding="utf-8") as f:
        spec = json.load(f)
    paths = [source] + list(spec["sources"]) + ["native-apps/kit", "lib/pw_native", "tools/native_pkg.py"]
    if git("status", "--porcelain", "--", *paths):
        raise Refused("the firmware repo has changes in the package's sources; commit them first")
    return git("rev-parse", "HEAD"), spec


def build_source(man, record, where, options):
    """app.mbnp from the firmware repo's native-apps/<id>, linked by its tools/native_pkg.py and signed with
    options.key through openssl + its package.json must be this app at this version"""
    if not options.firmware or not options.key:
        raise Refused("%s has no %s: build it with python3 builder/native.py pack, or give --firmware and "
                      "--native-key" % (where, CODE))
    sha, spec = firmware_sha(options.firmware, record["source"])
    if spec.get("id") != man["id"] or spec.get("version") != man["version"]:
        raise Refused("%s/package.json is %s %s, not %s %s" % (record["source"], spec.get("id"), spec.get("version"),
                                                              man["id"], man["version"]))
    if "moved" in man or man["category"] in NEW_CATEGORIES and "part" not in man:   # its sheet is the package's own
        for key in ("settings", "controls", "lights", "input", "requires"):
            if man.get(key) != spec.get(key):
                raise Refused("%s: %s is not the one in %s/package.json" % (where, key, record["source"]))
    tools = os.path.join(os.path.abspath(options.firmware), "tools")
    loader = importlib.util.spec_from_file_location("firmware_native_pkg", os.path.join(tools, "native_pkg.py"))
    packer = importlib.util.module_from_spec(loader)
    path, had = list(sys.path), set(sys.modules)
    own = [name[:-3] for name in os.listdir(tools) if name.endswith(".py")]
    aside = {name: sys.modules.pop(name) for name in own if name in sys.modules}   # another checkout's, as the face kit's
    try:
        loader.loader.exec_module(packer)
        packer.sign = lambda body, key: sign(body, key, options.openssl)   # openssl in place of python's cryptography
        blob, _stack = packer.build_folder(os.path.join(options.firmware, record["source"]), options.key)
        fonts = {name[len("data/"):]: body for name, body in packer.font_licenses(spec)}
    except getattr(packer, "Refused", Refused) as refused:
        raise Refused("%s: native_pkg.py refused, %s" % (where, refused))
    finally:   # the next look may be from another commit, with its own native_stack.py
        sys.path[:] = path
        for name in (set(sys.modules) - had) | set(aside):
            if (getattr(sys.modules.get(name), "__file__", None) or "").startswith(tools + os.sep):
                del sys.modules[name]
        sys.modules.update(aside)
    return blob, sha, fonts


def read_data(folder, where, build, moved=False):
    """data/ as any app's, and the licenses of the fonts its code carries + a moved app's files have the names a board
    reads them by, at the top of data/"""
    apart = [n for n in build._visible(os.listdir(folder)) if LICENSE_FILE.fullmatch(n)
             or (moved and FILE_NAME.fullmatch(n) and os.path.isfile(os.path.join(folder, n)))]
    data = build.read_data(folder, where, apart)
    if moved and data:
        raise build.Refused("%s/data/%s is not an allowed name (a to z, 0 to 9, dot, _ and -, 31 at most, no folders)" % (
            where, sorted(data)[0]))
    data.update((name, build._read(os.path.join(folder, name))) for name in apart)
    return data


# ---- the app --------------------------------------------------------------------------------------------------------

def load(root, category, folder, build, floor=None, options=None, app=None):
    """a native app as build.load_app returns an app: its row's fields, icon, package, boards, entry count, no words +
    `app` is the app's own manifest for the package of one that left the firmware, or a part's for its newer version, in
    <App>/native/"""
    options = options or Options()
    where = "%s/%s" % (category, folder)
    base = home = os.path.join(root, category, folder)
    if app is not None:
        where, base = where + "/" + NATIVE_DIR, os.path.join(base, NATIVE_DIR)
    for name in build._visible(os.listdir(base)):
        if name == NATIVE_DIR and app is None:
            continue   # a part's newer version, checked below
        if name not in FILES or (app is not None and name == "listing"):
            raise build.Refused("%s/%s is not part of a native app (%s)" % (where, name, ", ".join(FILES)))
    drawn = base if app is None or os.path.isfile(os.path.join(base, "icon.png")) else home
    for at, name in ((base, "mooboard.json"), (drawn, "icon.png")):
        if not os.path.isfile(os.path.join(at, name)):
            raise build.Refused("%s/%s is missing" % (where, name))
    man = check_manifest(build._read(os.path.join(base, "mooboard.json")), category, folder, build, app)
    least = build.raised(man["minFirmware"], floor)
    if app is None or app["uses"] != RUNTIME or not build.met_by_index2(least):   # a floor never lets 0.5.0-alpha.1 in
        man["minFirmware"] = least
    if "part" not in man and os.path.isdir(os.path.join(base, NATIVE_DIR)):
        raise build.Refused("%s/%s: only a part has a newer version for later boards" % (where, NATIVE_DIR))
    if "part" in man and os.path.isdir(os.path.join(base, "listing")):
        raise build.Refused("%s: a part has no store listing" % where)
    icon = build._read(os.path.join(drawn, "icon.png"))
    build.check_icon(icon, where + "/icon.png")
    record = read_record(base, where, build)
    if record is not None and "held" in record:
        if os.path.isfile(os.path.join(base, CODE)):
            raise build.Refused("%s is held and has an %s; pack it again" % (where, CODE))
        raise build.Held(where, man, icon)
    data = read_data(os.path.join(base, "data"), where, build, app is not None or is_new(man, category, build)) if os.path.isdir(os.path.join(base, "data")) else {}
    try:
        if os.path.isfile(os.path.join(base, CODE)):
            blob = build._read(os.path.join(base, CODE))
        elif record is not None:
            blob, _sha, fonts = build_source(man, record, where, options)
            if {n: b for n, b in data.items() if LICENSE_FILE.fullmatch(n)} != fonts:
                raise Refused("%s/data is not its fonts' licenses (%s)" % (where, ", ".join(sorted(fonts)) or "none"))
        else:
            raise Refused("%s needs %s or a %s naming its source" % (where, CODE, RECORD))
        if record is not None and "sha256" in record and hashlib.sha256(blob).hexdigest() != record["sha256"]:
            raise Refused("%s/%s is not the package %s records (sha256)" % (where, CODE, RECORD))
        info = check_code(blob, man, where, options)
    except Refused as refused:
        raise build.Refused(str(refused))
    first = SDK_FIRMWARE.get(info["sdkMinor"])
    if first and build.order(man["minFirmware"]) < build.order(first):
        raise build.Refused("%s: sdk 1.%d needs minFirmware %s or later" % (where, info["sdkMinor"], first))
    sdk = "%d.%d" % (info["sdkMajor"], info["sdkMinor"])
    if man.get("sdk", sdk) != sdk:
        raise build.Refused("%s/mooboard.json: sdk %s is not app.mbnp's %s" % (where, man["sdk"], sdk))
    code = {"bytes": len(blob), "sha256": hashlib.sha256(blob).hexdigest()}
    if man.get("code", code) != code:
        raise build.Refused("%s/mooboard.json: code is not app.mbnp's bytes and sha256" % where)
    man.update(sdk=sdk, code=code)
    files = [{"name": path, "bytes": len(data[path]), "sha256": hashlib.sha256(data[path]).hexdigest()}
             for path in sorted(data) if not LICENSE_FILE.fullmatch(path)]
    if info["sdkMinor"] >= FILES_SDK:
        if sum(f["bytes"] for f in files) > FILES_CAP:
            raise build.Refused("%s/data is over 512 KB" % where)
        if len(files) > FILES_MAX:
            raise build.Refused("%s/data is over %d files" % (where, FILES_MAX))
        if files:
            man["files"] = files
    elif (app is not None or is_new(man, category, build)) and (files or "input" in man):
        raise build.Refused("%s: input and files need sdk 1.%d" % (where, FILES_SDK))
    entries = [("mooboard.json", manifest_bytes(man)), ("icon.png", icon), (CODE, blob)]
    entries += [("data/" + path, data[path]) for path in sorted(data)]
    if len(entries) > build.MAX_ENTRIES:
        raise build.Refused("%s has more than %d entries" % (where, build.MAX_ENTRIES))
    package = build.write_zip(entries)
    build.check_size(man["id"], len(package), man["boards"])
    row = {key: man[key] for key in ("id", "name", "category", "by", "description", "version", "minFirmware")}
    if "requires" in man:
        row["requires"] = man["requires"]
    row.update(uses=RUNTIME, boards=man["boards"], native=dict(
        info, sdk=sdk, files=man.get("files"), moved=man.get("moved"), use=sum(len(body) for _, body in entries)))
    if "part" in man:
        row["part"] = man["part"]
    return row, icon, package, man["boards"], len(entries), None


# ---- the floor list -------------------------------------------------------------------------------------------------

def parse_floor(blob):
    """(serial, [(tag, lowest)]) of a floor list as pw_native readFloor reads it, without its signature"""
    if len(blob) < 12 + SIGNATURE or blob[:4] != FLOOR_MAGIC:
        raise Refused("it is not a floor list")
    fmt, rows, serial = struct.unpack_from("<HHI", blob, 4)
    if fmt != 1 or rows > FLOOR_ROWS_MAX or len(blob) != 12 + 8 * rows + SIGNATURE:
        raise Refused("it is not a whole format 1 floor list")
    return serial, [struct.unpack_from("<II", blob, 12 + 8 * i) for i in range(rows)]


def allows(rows, tag, version):
    return not any(t == tag and (lowest == FLOOR_NONE or version < lowest) for t, lowest in rows)


def floor_hex(root, native_rows, previous, options):
    """native-floor.bin's hex for the indexes' nativeFloor, or None without one + signed by a key the build trusts,
    no lower serial than the live index's (boards keep the highest), and withdrawing no version this catalog lists"""
    path = os.path.join(root, FLOOR_FILE)
    if not os.path.isfile(path):
        if previous:
            raise Refused("the live index carries a nativeFloor and this repo has no %s" % FLOOR_FILE)
        return None
    with open(path, "rb") as f:
        blob = f.read()
    try:
        serial, rows = parse_floor(blob)
    except Refused as refused:
        raise Refused("%s: %s" % (FLOOR_FILE, refused))
    if not any(verify(blob[:-SIGNATURE], blob[-SIGNATURE:], xy, options.openssl) for xy in options.trust):
        raise Refused("%s is not signed by the store's native key" % FLOOR_FILE)
    if previous:
        try:
            had, _ = parse_floor(bytes.fromhex(previous))
        except (ValueError, Refused):
            had = None
        if had is not None and (serial < had or (serial == had and blob.hex() != previous)):
            raise Refused("%s has serial %d; the live index's is %d, and boards take only a higher one"
                          % (FLOOR_FILE, serial, had))
    for row in native_rows:
        if not allows(rows, app_tag(row["id"]), pack_version(row["version"])):
            raise Refused("%s withdraws %s %s, which this catalog lists" % (FLOOR_FILE, row["id"], row["version"]))
    return blob.hex()


def make_floor(rows, serial, key, openssl="openssl"):
    """a signed floor list of (app id, lowest version or None to withdraw the app whole)"""
    if len(rows) > FLOOR_ROWS_MAX or not 0 < serial <= 0xFFFFFFFF:
        raise Refused("a floor list is 64 rows at most and a serial from 1")
    body = FLOOR_MAGIC + struct.pack("<HHI", 1, len(rows), serial)
    for app_id, lowest in rows:
        if lowest is not None and pack_version(lowest) is None:
            raise Refused("%s is not a version a board packs" % lowest)
        body += struct.pack("<II", app_tag(app_id), FLOOR_NONE if lowest is None else pack_version(lowest))
    return sign(body, key, openssl)


def previous_floor(path):
    """the nativeFloor of an earlier index.json or None"""
    try:
        with open(path, "rb") as f:
            value = json.loads(f.read().decode("utf-8")).get("nativeFloor")
    except (OSError, ValueError, AttributeError):
        return None
    return value if isinstance(value, str) else None


# ---- the board's check ----------------------------------------------------------------------------------------------

class Board:
    """what a board's store install knows: its firmware, chip, sdk, trusted native keys, and package cap"""

    def __init__(self, firmware="0.5.0", board="s3", trust=None, sdk=(SDK_MAJOR, SDK_MINOR),
                 package_cap=2 * 1024 * 1024, stack_free=12 * 1024 - 4800):
        self.firmware, self.board, self.sdk, self.package_cap = firmware, board, sdk, package_cap
        self.trust = list(trust) if trust is not None else [STORE_KEY]
        self.stack_free = stack_free   # the Sports slot's (Package.h kRenderStackBytes - kSportsCallDepthBytes)


def firmware_sdk(firmware):
    """(major, minor) of the sdk a firmware repo's boards run"""
    with open(os.path.join(firmware, "lib/pw_native/src/pw_native/Sdk.h"), encoding="utf-8") as f:
        text = f.read()
    return tuple(int(re.search(r"#define PW_SDK_%s (\d+)" % n, text).group(1)) for n in ("MAJOR", "MINOR"))


def firmware_board(firmware, version="0.5.0"):
    """a Board from the firmware repo's own headers: NativeKey.h, Sdk.h and Package.h, so the check follows them"""
    def read(path):
        with open(os.path.join(firmware, path), encoding="utf-8") as f:
            return f.read()
    key = read("lib/pw_native/src/pw_native/NativeKey.h")
    words = re.search(r"kNativeKey\[64\] = \{([^}]*)\}", key)
    trust = [bytes(int(b, 16) for b in re.findall(r"0x([0-9a-f]{2})", words.group(1)))] if words else []
    pkg = read("lib/pw_native/src/pw_native/Package.h")
    render = int(re.search(r"kRenderStackBytes = (\d+) \* 1024", pkg).group(1)) * 1024
    depth = int(re.search(r"kSportsCallDepthBytes = (\d+)", pkg).group(1))
    return Board(version, "s3", trust, firmware_sdk(firmware), stack_free=render - depth)


def check_install(row, dist, board, floor_rows, look, openssl="openssl", order=None, three=False):
    """one native row and its package as a board's store install holds them + its line for the report"""
    where = row.get("id", "?")
    if row.get("file") != "%s-%s.mooboard" % (row["id"], row["version"]):
        raise Refused("%s: its file is not <id>-<version>.mooboard" % where)
    if board.board not in row.get("boards", ["s3", "p4"]):
        raise Refused("%s: not for this board" % where)
    if order is not None and row.get("minFirmware") and order(board.firmware) < order(row["minFirmware"]):
        raise Refused("%s: needs firmware %s" % (where, row["minFirmware"]))
    with open(os.path.join(dist, row["file"]), "rb") as f:
        pkg = f.read()
    if len(pkg) != row["size"] or hashlib.sha256(pkg).hexdigest() != row["sha256"]:
        raise Refused("%s: the package is not its row's size and sha256" % where)
    if row["size"] > board.package_cap:
        raise Refused("%s: too big" % where)
    with zipfile.ZipFile(io.BytesIO(pkg)) as z:
        infos = z.infolist()
        names = [i.filename for i in infos]
        if any(i.compress_type != zipfile.ZIP_STORED for i in infos):
            raise Refused("%s: an entry is not stored" % where)
        body = {name: z.read(name) for name in names}
    if names[:3] != ["mooboard.json", "icon.png", CODE]:
        raise Refused("%s: a native package is mooboard.json, icon.png, app.mbnp, then data/" % where)
    data = names[3:]
    if any(not n.startswith("data/") for n in data) or data != sorted(data) or len(set(data)) != len(data):
        raise Refused("%s: an entry after app.mbnp is not data by name" % where)
    text = body["mooboard.json"]
    man = json.loads(text.decode("utf-8"))
    if list(man) != [k for k in ORDER if k in man] or manifest_bytes(man) != text:
        raise Refused("%s: the manifest is not laid out as the writer lays it out" % where)
    if man.get("format") != 4 or man.get("runtime") != RUNTIME:
        raise Refused("%s: not format 4 native1" % where)
    sdk = SDK.fullmatch(str(man.get("sdk", "")))
    if not sdk:
        raise Refused("%s: sdk is not major.minor" % where)
    major, minor = int(sdk.group(1)), int(sdk.group(2))
    if (major, minor) > board.sdk or major != board.sdk[0]:
        raise Refused("%s: sdk %d.%d is not one this firmware runs" % (where, major, minor))
    if man.get("arch") != {"s3": "esp32s3", "p4": "esp32p4"}[board.board]:
        raise Refused("%s: arch %s is not this board's" % (where, man.get("arch")))
    code = man.get("code")
    if not isinstance(code, dict) or list(code) != ["bytes", "sha256"] or not SHA.fullmatch(str(code["sha256"])) \
            or not 1 <= code["bytes"] <= CODE_CAP:
        raise Refused("%s: code is not the bytes and sha256 of app.mbnp" % where)
    for key in ("id", "name", "version", "by", "description", "category", "minFirmware"):
        if man.get(key) != row.get(key):
            raise Refused("%s: the manifest's %s is not the index row's" % (where, key))
    if man.get("boards", ["s3", "p4"]) != row.get("boards", ["s3", "p4"]):
        raise Refused("%s: the manifest's boards are not the index row's" % where)
    if three:
        for key in ("sdk", "arch", "files", "input"):
            if key in row:
                raise Refused("%s: %s is the manifest's alone, never the row's" % (where, key))
        if row.get("moved") != man.get("moved"):
            raise Refused("%s: the row's moved is not the manifest's" % where)
        import build
        why = sheet_problem(man, build) if "moved" in man else None
        if why:
            raise Refused("%s: %s" % (where, why))
        named = [{"name": n[5:], "bytes": len(body[n]), "sha256": hashlib.sha256(body[n]).hexdigest()}
                 for n in data if not LICENSE_FILE.fullmatch(n[5:])]
        if minor >= FILES_SDK and man.get("files", []) != named:
            raise Refused("%s: the manifest's files are not the package's" % where)
        if row.get("use") != sum(len(b) for b in body.values()):
            raise Refused("%s: use is not the bytes the package takes" % where)
    icon = body["icon.png"]
    if len(icon) > 8 * 1024 or icon[:8] != b"\x89PNG\r\n\x1a\n" or struct.unpack(">II", icon[16:24]) != (32, 32):
        raise Refused("%s: the icon is not a 32x32 png of 8 kb at most" % where)
    blob = body[CODE]
    if len(blob) != code["bytes"] or hashlib.sha256(blob).hexdigest() != code["sha256"]:
        raise Refused("%s: app.mbnp is not the manifest's" % where)
    info = parse(blob)
    if info["sdkMajor"] != board.sdk[0] or info["sdkMinor"] > board.sdk[1]:
        raise Refused("%s: sdk" % where)
    if not any(verify(blob[:-SIGNATURE], blob[-SIGNATURE:], xy, openssl) for xy in board.trust):
        raise Refused("%s: signature" % where)
    if (info["sdkMajor"], info["sdkMinor"]) != (major, minor):
        raise Refused("%s: app.mbnp is not the manifest's sdk" % where)
    if info["tag"] != app_tag(row["id"]) or info["version"] != pack_version(row["version"]) or not info["version"]:
        raise Refused("%s: app.mbnp is another app's or version's" % where)
    if not allows(floor_rows, info["tag"], info["version"]):
        raise Refused("%s: this version was withdrawn" % where)
    if (row["id"] == "sports-screens" or look) and (info["stack"] == 0 or info["stack"] + STACK_CALL > board.stack_free):
        raise Refused("%s: stack %d plus %d is over the drawing task's %d" % (where, info["stack"], STACK_CALL,
                                                                             board.stack_free))
    return "%s %s (sdk %s, %d B code, stack %d)" % (row["id"], row["version"], man["sdk"], len(blob), info["stack"])


def read_lists(dist, build, say=lambda line: None):
    """a built dist's lists and icons, checked as a board's reader takes them"""
    bodies = {}
    for name in ("index.json", "index2.json", "index3.json", "cores.json", "icons2.bin", "icons3.bin"):
        if os.path.isfile(os.path.join(dist, name)):
            with open(os.path.join(dist, name), "rb") as f:
                bodies[name] = f.read()
    build.check_lists(bodies, say)


def board_check(dist, board=None, openssl="openssl", order=None):
    """every native row of dist/index2.json and its package as the board's Catalog.cpp readApp, Package.cpp
    checkCatalogRow and checkNativePackage, and pw_native check and admit hold them + the names of the ones that pass"""
    board = board or Board()
    import build
    read_lists(dist, build, print)
    with open(os.path.join(dist, "index2.json"), "rb") as f:
        index = json.loads(f.read().decode("utf-8"))
    with open(os.path.join(dist, "index.json"), "rb") as f:
        legacy = json.loads(f.read().decode("utf-8"))
    floor_rows = []
    if isinstance(index.get("nativeFloor"), str):
        blob = bytes.fromhex(index["nativeFloor"])
        if any(verify(blob[:-SIGNATURE], blob[-SIGNATURE:], xy, openssl) for xy in board.trust):
            floor_rows = parse_floor(blob)[1]
        if legacy.get("nativeFloor") != index["nativeFloor"]:
            raise Refused("index.json and index2.json carry another nativeFloor")
    passed = []
    looks = index.get("themes", [])
    for row in index["apps"]:
        if row.get("id") in NATIVE_PARTS or "part" in row:
            raise Refused("%s: a part is in index2.json's apps, so stores list it" % row["id"])
        if row.get("category") in build.LOOKS:
            raise Refused("%s: a look is in index2.json's apps, so older boards list it" % row["id"])
    for top in build.LOOKS:
        if top in index["categories"] + legacy["categories"]:
            raise Refused("%s is one of the categories, so older boards show it" % top)
    ids = [row.get("id") for row in index["apps"] + index.get("parts", []) + looks]
    if len(set(ids)) != len(ids):
        raise Refused("an app is there twice")
    if len(looks) > build.THEMES_MAX:
        raise Refused("%d looks, over the %d a board reads" % (len(looks), build.THEMES_MAX))
    for row in looks:
        if row.get("category") != build.THEMES or row.get("uses") != RUNTIME:
            raise Refused("%s: not a look" % row.get("id", "?"))
    for row in index["apps"] + index.get("parts", []) + looks:
        if row.get("uses") != RUNTIME:
            continue
        where = row.get("id", "?")
        if row in index.get("parts", []) and (row.get("part") is None or NATIVE_PARTS.get(row["id"]) != row["part"]):
            raise Refused("%s: its part is not the built-in the firmware pairs it with" % where)
        if any(r.get("id") == row["id"] for r in legacy["apps"]):
            raise Refused("%s: the legacy index.json lists a native app" % where)
        if row.get("runtime") != RUNTIME:
            raise Refused("%s: its row's runtime is not %s" % (where, RUNTIME))
        passed.append(check_install(row, dist, board, floor_rows, row in looks, openssl, order))
    return passed


def board_check3(dist, board=None, openssl="openssl", order=None):
    """index3.json beside index2.json: the same apps in the same order, each row index2's but for its icons and theme or
    a native one, the clock faces index2 never has, and every native package as a 0.5.0 board installs it + the names of
    the native ones that pass"""
    import build
    import faces
    board = board or Board()
    read_lists(dist, build)

    def index(name):
        with open(os.path.join(dist, name), "rb") as f:
            return json.loads(f.read().decode("utf-8"))
    two, three = index("index2.json"), index("index3.json")
    if three.get("format") != 3 or three.get("stamp") != two["stamp"] or \
            any(three.get(k) != two.get(k) for k in ("seasonal", "nativeFloor")):
        raise Refused("index3.json is not from index2.json's build")
    floor_rows = []
    if isinstance(three.get("nativeFloor"), str):
        blob = bytes.fromhex(three["nativeFloor"])
        if any(verify(blob[:-SIGNATURE], blob[-SIGNATURE:], xy, openssl) for xy in board.trust):
            floor_rows = parse_floor(blob)[1]
    for row in two["apps"] + two.get("themes", []) + two.get("parts", []):
        if row.get("uses") == faces.USES:
            raise Refused("%s: index2.json lists a clock face, so older boards show it" % row["id"])
    for row in three["apps"] + three.get("newer", []):
        if row.get("uses") == faces.USES:
            faces.check_row(row, dist, sys.modules[__name__])
    own = {r["id"]: r for r in three["apps"]}
    for row in three.get("newer", []):   # beside a row 0.5.0-alpha.2 takes, and never one it takes itself
        was = own.get(row["id"])
        if was is None and build.waits_for_newer(row["minFirmware"]):
            continue   # a new app for newer boards alone, checked with the others below
        if was is None or was["category"] != row["category"] or was["uses"] != row["uses"] or row["uses"] not in (faces.USES, "lua54") \
                or build.order(row["version"]) <= build.order(was["version"]) \
                or build.firmware_floor(row["minFirmware"]) < build.firmware_floor(faces.SPOTS_FIRMWARE):
            raise Refused("%s %s is not a newer version of an app in the list" % (row["id"], row["version"]))
    if len(three["categories"]) > build.CATEGORIES_MAX:
        raise Refused("index3.json has %d categories, over the %d a board reads" % (len(three["categories"]), build.CATEGORIES_MAX))
    passed, apps, had = [], [], {r["id"] for r in two["apps"] + two.get("themes", [])}
    for row in three["apps"]:
        if row.get("uses") == faces.USES:
            continue
        if row["category"] in build.LOOKS and row["id"] not in had:   # one only index3's boards run
            if not build.index3_alone(row["category"], row["minFirmware"]):
                raise Refused("%s: boards that read index2.json run it, and it is not there" % row["id"])
            if row["category"] not in three["categories"]:
                raise Refused("%s: its category is not the index's" % row["id"])
            passed.append(check_install(row, dist, board, floor_rows, True, openssl, order, True))
            continue
        if row.get("runtime") == RUNTIME and row["id"] not in had and "moved" not in row:   # never built in
            if row["category"] not in NEW_CATEGORIES or build.met_by_index2(row["minFirmware"]):
                raise Refused("%s: boards that read index2.json run it, and it is not there" % row["id"])
            passed.append(check_install(row, dist, board, floor_rows, False, openssl, order, True))
            continue
        apps.append(row)
    for old, new, what in ((two["apps"] + two.get("themes", []), apps, "apps"),
                           (two.get("parts", []), three.get("parts", []), "parts")):
        if [r["id"] for r in old] != [r["id"] for r in new]:
            raise Refused("index3.json has not the %s index2.json has" % what if what == "parts"
                          else "index3.json's rows are not the apps index2.json has")
        for was, row in zip(old, new):
            where = row["id"]
            if row.get("category") not in three["categories"]:
                raise Refused("%s: its category is not the index's" % where)
            if row.get("runtime") != RUNTIME:
                apart = ("icon", "led", "theme", "about")
                if {k: v for k, v in row.items() if k not in apart} != {k: v for k, v in was.items() if k not in apart}:
                    raise Refused("%s: its row is not index2.json's" % where)
                continue
            if row.get("uses") != RUNTIME:
                raise Refused("%s: a native row's uses is %s" % (where, RUNTIME))
            if row.get("moved") != (None if was.get("runtime") == RUNTIME else was["uses"]):
                raise Refused("%s: moved is not the renderer older boards draw it with" % where)
            if "moved" in row:
                moved_of(where, row["moved"])
            if was.get("runtime") == RUNTIME and row["version"] != was["version"]:
                if what != "parts" or build.order(row["version"]) < build.order(was["version"]) \
                        or build.met_by_index2(row["minFirmware"]):
                    raise Refused("%s: %s is not a part's newer version for index3.json's boards" % (where, row["version"]))
            passed.append(check_install(row, dist, board, floor_rows, row["category"] in build.LOOKS, openssl, order, True))
    for row in three.get("newer", []):   # the new apps, for a board new enough to list them
        if row["id"] in own or row.get("runtime") != RUNTIME or build.firmware_floor(row["minFirmware"]) > build.firmware_floor(board.firmware):
            continue
        if row["category"] not in three["categories"] or row["category"] not in tuple(NEW_CATEGORIES) + tuple(build.LOOKS):
            raise Refused("%s: its category is not the index's" % row["id"])
        passed.append(check_install(row, dist, board, floor_rows, row["category"] in build.LOOKS, openssl, order, True))
    return passed


# ---- the command ----------------------------------------------------------------------------------------------------

def clone_at(firmware, commit, to):
    for args in (["clone", "-q", "--shared", "--no-checkout", os.path.abspath(firmware), to],
                 ["-C", to, "checkout", "-q", "--detach", commit]):
        result = subprocess.run(["git"] + args, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if result.returncode:
            raise Refused("the firmware repo has no commit %s (%s)" % (commit[:9], result.stderr.decode().strip()))
    return to


def restamp(clone, source, was, version):
    """an older code's package.json under a new version, committed in the throwaway clone"""
    path = os.path.join(clone, source, "package.json")
    with open(path, encoding="utf-8") as f:
        spec = json.load(f)
    if spec["version"] != was:
        raise Refused("%s/package.json is %s, not %s" % (source, spec["version"], was))
    with open(path, "w", encoding="utf-8") as f:
        f.write(json.dumps(dict(spec, version=version), indent=2) + "\n")
    subprocess.run(["git", "-C", clone, "-c", "user.name=store", "-c", "user.email=store@localhost", "commit", "-qam",
                    version], check=True)


def pack(app, firmware, key, openssl="openssl"):
    """app.mbnp and native.json for an app folder from its source in the firmware repo"""
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import build
    base = os.path.join(root, app)
    path, own = os.path.normpath(app).split(os.sep), None
    if path[-1] == NATIVE_DIR and len(path) > 2:   # a moved app's
        path = path[:-1]
        own = build.load_app(root, path[-2], path[-1])[0]
    category, folder = path[-2:]
    where = "%s/%s" % (category, folder) + ("" if own is None else "/" + NATIVE_DIR)
    man = check_manifest(build._read(os.path.join(base, "mooboard.json")), category, folder, build, own)
    record = read_record(base, where, build)
    if record is None:
        raise Refused('%s needs native.json with {"source": "native-apps/<id>"}' % where)
    at = record.get("firmware") if "held" in record else None
    scratch = tempfile.mkdtemp()
    try:
        if at:   # that commit and no other, cloned aside so no checkout has to be on it
            firmware = clone_at(firmware, at, os.path.join(scratch, "firmware"))
        if "was" in record:
            restamp(firmware, record["source"], record["was"], man["version"])
        options = Options(openssl=openssl, firmware=firmware, key=key)
        blob, sha, fonts = build_source(man, record, where, options)
    finally:
        shutil.rmtree(scratch)
    info = check_code(blob, man, where, Options(openssl=openssl, sdk_minor=options.sdk_minor))   # the store's key alone
    with open(os.path.join(base, CODE), "wb") as f:
        f.write(blob)
    data = os.path.join(base, "data")
    for name in os.listdir(data) if os.path.isdir(data) else []:
        if LICENSE_FILE.fullmatch(name) and name not in fonts:
            os.remove(os.path.join(data, name))
    for name, license_text in fonts.items():
        os.makedirs(data, exist_ok=True)
        with open(os.path.join(data, name), "wb") as f:
            f.write(license_text)
    record = dict({"source": record["source"], "firmware": at or sha, "sha256": hashlib.sha256(blob).hexdigest()},
                  **({"was": record["was"]} if "was" in record else {}))
    with open(os.path.join(base, RECORD), "w") as f:
        f.write(json.dumps(record, indent=2) + "\n")
    return blob, info, sha


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("pack", help="build an app's app.mbnp from the firmware repo and sign it")
    p.add_argument("apps", nargs="+", help="the apps' folders, Category/Name or Category/Name/native")
    p.add_argument("--firmware", required=True, help="the firmware repo: at the commit to build from, or any "
                                                              "with the commit a held app's native.json names")
    p.add_argument("--key", required=True, help="the store's native key (PEM), never in this repo")
    p.add_argument("--openssl", default="openssl")
    c = sub.add_parser("boardcheck", help="check the native rows of a built dist as a board's install does")
    c.add_argument("dist")
    c.add_argument("--firmware", help="the firmware repo, to read its native key, sdk, and stack from its headers")
    c.add_argument("--version", default="0.5.1", help="the board's firmware version")
    c.add_argument("--openssl", default="openssl")
    f = sub.add_parser("floor", help="write native-floor.bin at the repo's top")
    f.add_argument("rows", nargs="*", help="id=lowest version, or id=none to withdraw the app")
    f.add_argument("--serial", type=int, required=True, help="higher than the live index's")
    f.add_argument("--key", required=True, help="the store's native key (PEM)")
    f.add_argument("--openssl", default="openssl")
    args = parser.parse_args(argv)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import build
    try:
        if args.cmd == "pack":
            for app in args.apps:
                blob, info, sha = pack(app, args.firmware, args.key, args.openssl)
                print("%s/%s: %d B, sdk %d.%d, text %d, data %d, bss %d, stack %d, firmware %s" % (
                    app, CODE, len(blob), info["sdkMajor"], info["sdkMinor"], info["text"], info["data"],
                    info["bss"], info["stack"], sha))
        elif args.cmd == "floor":
            rows = []
            for r in args.rows:
                app_id, _, lowest = r.partition("=")
                if not app_id or not lowest:
                    raise Refused("a row is id=version or id=none: %r" % r)
                rows.append((app_id, None if lowest == "none" else lowest))
            blob = make_floor(rows, args.serial, args.key, args.openssl)
            path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), FLOOR_FILE)
            with open(path, "wb") as out:
                out.write(blob)
            print("%s: %d B, %d rows, serial %d" % (FLOOR_FILE, len(blob), len(rows), args.serial))
        else:
            board = firmware_board(args.firmware, args.version) if args.firmware else Board(args.version)
            for line in board_check(args.dist, board, args.openssl, build.order):
                print("boardcheck: %s passes" % line)
            if os.path.isfile(os.path.join(args.dist, "index3.json")):
                for line in board_check3(args.dist, board, args.openssl, build.order):
                    print("boardcheck: index3 %s passes" % line)
    except (Refused, build.Refused) as refused:
        print("refused: %s" % refused, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
