"""Export a fixed reunion commit with two private GLBs in a fresh directory.

Run from a checkout. No working-tree art, edits or test output is archived.
The separate source ZIP is private and includes both models.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
from zipfile import ZIP_DEFLATED, ZipFile


PROJECT = Path(__file__).resolve().parents[1]
REPO = PROJECT.parents[1]
REL = Path("game/reunion")
LICENSES = ["LICENSE-Godot.txt", "COPYRIGHT-Godot.txt"]
GODOT = "4.5.1.stable.official.f62fdbde1"
TEMPLATE = "78ccc576e8f8bffd7ef6ad6f36ebd72a41e609a1052225a55b3407c96ea84065"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(*args, log=None):
    proc = subprocess.run(args, cwd=REPO, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          text=True, encoding="utf-8", errors="replace", timeout=300)
    if log:
        log.write_text(proc.stdout, encoding="utf-8")
    if proc.returncode != 0 or "ERROR:" in proc.stdout:
        raise SystemExit(proc.stdout[-3500:] + "\nFailed: " + str(args[0]))
    return proc.stdout.strip()


def file_table(directory):
    return {p.relative_to(directory).as_posix(): sha(p) for p in sorted(directory.rglob("*"))
            if p.is_file()}


def pack(directory, archive):
    with ZipFile(archive, "x", ZIP_DEFLATED, compresslevel=6) as z:
        for path in sorted(directory.rglob("*")):
            if path.is_file():
                z.write(path, path.relative_to(directory).as_posix())
    with ZipFile(archive) as z:
        if z.testzip() is not None:
            raise SystemExit("ZIP verification failed")
    return sha(archive)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--godot", type=Path, required=True)
    ap.add_argument("--models", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--commit", default="HEAD")
    opts = ap.parse_args()
    out = opts.out.resolve()
    gd = opts.godot.resolve()
    commit = run("git", "rev-parse", "--verify", opts.commit + "^{commit}")
    if not re.fullmatch("[a-f0-9]{40}", commit) or run(gd, "--version") != GODOT:
        raise SystemExit("Check commit or Godot version")
    out.mkdir(parents=True, exist_ok=False)
    source = out / "source"
    source.mkdir()
    files = [f"game/p0/{name}" for name in LICENSES]
    # git archive can prefetch unrelated blobs in partial clones.
    listing = run("git", "ls-tree", "-r", "--full-tree", commit, "--",
                  REL.as_posix(), "docs/implementation/reunion", *files)
    for entry in listing.splitlines():
        metadata, name = entry.split("\t", 1)
        mode, kind, oid = metadata.split()
        if mode not in ("100644", "100755") or kind != "blob" or not re.fullmatch(
                r"[A-Za-z0-9_./-]+", name) or ".." in Path(name).parts or Path(name).is_absolute():
            raise SystemExit(f"Unexpected source entry: {entry}")
        target = source / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(subprocess.check_output(["git", "cat-file", "blob", oid],
                                                    cwd=REPO, timeout=45))
    project = source / REL
    if Path(__file__).read_text(encoding='utf8') != (project / 'tools/package.py').read_text(encoding='utf8'):
        raise SystemExit("Run the packager from the selected revision")
    build = re.search(r'^const ID = "([A-Za-z0-9.-]+)"$',
                      (project / "build.gd").read_text(encoding="utf-8"), re.M)[1]
    if "DEV" in build or not build:
        raise SystemExit("Supply a fixed build identifier")
    assets = project / "assets"
    assets.mkdir()
    for actor in ["M01", "F01"]:
        src = opts.models / (actor + ".glb")
        with src.open("rb") as stream:
            if stream.read(8) != b"glTF\x02\x00\x00\x00":
                raise SystemExit("Invalid glTF asset")
        shutil.copyfile(src, assets / src.name)
    glb = file_table(assets)
    run(sys.executable, project / "tools/prepare_models.py")
    release = out / "win64"
    release.mkdir()
    for name in LICENSES:
        shutil.copyfile(source / "game/p0" / name, release / name)
    guide = (project / "PLAY.txt").read_text(encoding="utf-8")
    (release / "PLAY.txt").write_text(guide, encoding="utf-8-sig", newline="\r\n")
    info = {"title": "LIVS", "build": build, "commit": commit, "godot": GODOT,
            "models": glb, "target": "Windows x86_64", "save_version": 1}
    (source / "SOURCE.json").write_text(json.dumps(info, indent=2) + "\n", encoding="utf-8")
    result = {}
    base = "LIVS-" + build
    src_zip = out / (base + "-Source-private.zip")
    result[src_zip.name] = pack(source, src_zip)
    cmd = (gd, "--headless", "--path", project)
    run(*cmd, "--import", log=out / "import.log")
    for actor in ["M01", "F01"]:
        scenes = list((project / ".godot/imported").glob(actor + ".glb-*.scn"))
        if len(scenes) != 1 or scenes[0].stat().st_size < 1_000_000:
            raise SystemExit("Check imported model " + actor)
    exe = release / "LIVS.exe"
    run(*cmd, "--export-release", "Windows Desktop", exe, log=out / "export.log")
    if sha(exe) != TEMPLATE or (release / "LIVS.pck").stat().st_size < 2_000_000:
        raise SystemExit("Check export template or pack")
    info["files"] = file_table(release)
    (release / "BUILD.json").write_text(json.dumps(info, indent=2) + "\n", encoding="utf-8")
    play_zip = out / (base + "-Win64.zip")
    result[play_zip.name] = pack(release, play_zip)
    (out / "SHA256SUMS").write_text("".join(f"{h}  {name}\n" for name, h in result.items()),
                                    encoding="ascii")
    print(json.dumps({"manifest": info, "archives": result}, indent=2))


if __name__ == "__main__":
    main()
