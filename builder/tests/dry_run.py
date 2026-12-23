"""A practice release of this repo with throwaway keys: nothing leaves the machine, and no store key is read.

  python3 builder/tests/dry_run.py --firmware FIRMWARE_REPO --out DIR [--floor VERSION] [--no-tests]

FIRMWARE_REPO is on the commit in faces-firmware.txt, and holds the ones native.json names. Copies the repo's committed files to DIR/repo, makes a native key and a catalog key in DIR/keys, trusts that native key
in the copy alone, packs every held app from the firmware repo, builds and signs DIR/repo/dist, checks it as a board's
install does, and runs the builder's tests there.
"""
import argparse
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))


def run(*args, **options):
    print("+ " + " ".join(args), flush=True)
    subprocess.run(args, check=True, **options)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--firmware", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--floor")
    parser.add_argument("--no-tests", action="store_true")
    args = parser.parse_args()
    out = os.path.abspath(args.out)
    root, keys = os.path.join(out, "repo"), os.path.join(out, "keys")
    os.makedirs(keys)
    run("git", "clone", "-q", "--no-hardlinks", REPO, root)
    for name in ("native", "catalog"):
        run("openssl", "ecparam", "-name", "prime256v1", "-genkey", "-noout", "-out", os.path.join(keys, name + ".pem"))
    sys.path.insert(0, os.path.join(REPO, "builder"))
    import native
    trusted = native.public_key(os.path.join(keys, "native.pem")).hex()
    path = os.path.join(root, "builder", "native.py")
    with open(path, encoding="utf-8") as f:
        text = f.read()
    if text.count("else [STORE_KEY]") != 2:
        sys.exit("native.py no longer trusts the store key where this script looks")
    with open(path, "w", encoding="utf-8") as f:
        f.write(text.replace("else [STORE_KEY]", 'else [bytes.fromhex("%s"), STORE_KEY]' % trusted))
    held = []
    for folder, _, names in sorted(os.walk(root)):
        if "native.json" in names:
            with open(os.path.join(folder, "native.json"), encoding="utf-8") as f:
                if json.load(f).get("held"):
                    held.append(os.path.relpath(folder, root))
    if held:
        run(sys.executable, "builder/native.py", "pack", *held, "--firmware", os.path.abspath(args.firmware), "--key",
            os.path.join(keys, "native.pem"), cwd=root)
    dist = os.path.join(root, "dist")
    run(sys.executable, "builder/build.py", "--out", dist, "--key", os.path.join(keys, "catalog.pem"),
        *(["--floor", args.floor] if args.floor else []), cwd=root,
        env=dict(os.environ, PW_FIRMWARE=os.path.abspath(args.firmware)))   # the clock faces are made again from it
    run(sys.executable, "builder/native.py", "boardcheck", dist, cwd=root)
    if not args.no_tests:
        run(sys.executable, "-m", "unittest", "discover", "-s", "builder/tests", cwd=root,
            env=dict(os.environ, PW_FIRMWARE=os.path.abspath(args.firmware)))


if __name__ == "__main__":
    main()
