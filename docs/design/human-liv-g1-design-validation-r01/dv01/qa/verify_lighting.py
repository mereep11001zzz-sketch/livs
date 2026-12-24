"""Check the independently archived neutral, mirrored and clothed DV01 records.

This reads metadata and actual PNGs. It does not reconstruct the render history.
Run from dv01, e.g. python3 -B qa/verify_lighting.py M01/r03 F01/r03
"""
import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

HEAD = ("art_head", "head_q35", "head_right", "eye_q", "nose_q", "ear_rear_R")
CLOTHED = ("body_q", "shoulder_R", "2-shoulder_R", "knee")
MODES = ("saved", "mirror", "clothed")
LAMPS = {
    "Key": (1.85, 1.25, 2.85, 191, 1.39),
    "Fill": (-1.62, 1.27, 1.88, 55, 1.80),
    "Turn": (-.94, -2.10, 2.50, 119, 1.75),
    "Back": (1.70, -1.35, 1.55, 45, 1.82),
}


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def validate_mode(d, mode, study, cams, spec, saved):
    folder = d / "relief" / mode
    p = folder / "uniform.json"
    packet = json.loads(p.read_text())
    expected = CLOTHED if mode == "clothed" else HEAD
    material = ("Study materials incl. underwear" if mode == "clothed" else
                "All slots use linear RGB 0.44, roughness 0.72, IOR 1.40")
    check(packet["material"] == material, f"{p} material")
    check(packet["lighting"] == ("As saved in study" if mode == "saved" else "Mirror X"),
          f"{p} lighting mode")
    check(packet["person"] == d.parent.name and packet["revision"] == d.name, f"{p} IDs")
    check(packet["study_sha256"] == study and packet["cameras_sha256"] == cams, f"{p} study")
    check(packet["samples"] == 24 and abs(packet["exposure"] + .68) < 1e-6, f"{p} settings")
    check(set(packet["lights"]) == set(LAMPS), f"{p} lamps")
    for name, (x, y, z, power, diameter) in LAMPS.items():
        lamp = packet["lights"][name]
        v = lamp["position_m"] + [lamp["watts"], lamp["diameter_m"]]
        target = [x if mode == "saved" else -x, y, z, power, diameter]
        check(len(v) == 5 and np.allclose(v, target, atol=1e-6, rtol=0), f"{p} {name}")
    check(set(packet["views"]) == set(expected), f"{p} views")
    check({png.stem for png in folder.glob("*.png")} == set(expected), f"{p} files")
    for key in expected:
        info = packet["views"][key]
        view = key.removeprefix("2-")
        frame = 2 if view != key else 1
        image = folder / (key + ".png")
        check(info["camera"] == view and info["frame"] == frame and frame in spec[view]["frames"],
              f"{image} camera or frame")
        check(info["filename"] == image.name and digest(image) == info["sha256"], f"{image} PNG")
        with Image.open(image) as im:
            check(im.format == "PNG" and im.mode == "RGBA" and im.size == (704, 704)
                  and info["n"] == im.width, f"{image} dimensions")
            a = np.asarray(im)[:, :, 3].copy()
            luma = np.asarray(im.convert("L"))
        check(a.max() == 255 and np.ptp(luma[a == 255]) > 12, f"{image} empty or flat")
        row = dict(person=d.parent.name, revision=d.name, mode=mode, view=view, frame=frame,
                   mask_changes_128="", max_alpha_delta="", opaque_mean_absolute_L_delta="",
                   metadata_sha256=digest(p))
        if mode == "saved":
            saved[key] = (a, luma)
        if mode == "mirror":
            b, ref = saved[key]
            common = (a == 255) & (b == 255)
            check(common.any(), f"{image} no overlapping opaque pixels")
            row.update(mask_changes_128=int(((a >= 128) != (b >= 128)).sum()),
                       max_alpha_delta=int(np.abs(a.astype(int) - b).max()),
                       opaque_mean_absolute_L_delta=round(float(
                           np.abs(luma[common].astype(int) - ref[common]).mean()), 4))
        yield row


def run(d, modes):
    d = d.resolve()
    r = json.loads((d / "readback.json").read_text())
    study = digest(d / "study.blend")
    cams = digest(d / "cameras.json")
    check((r["person"], r["revision"]) == (d.parent.name, d.name), f"{d} IDs")
    check(r["blend_sha256"] == study and r["cameras_sha256"] == cams, f"{d} readback")
    spec = json.loads((d / "cameras.json").read_text())
    saved = {}
    for mode in MODES:
        if mode in modes:
            yield from validate_mode(d, mode, study, cams, spec, saved)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("study", type=Path, nargs="+")
    ap.add_argument("--modes", choices=MODES, nargs="+", default=MODES)
    args = ap.parse_args()
    if "mirror" in args.modes and "saved" not in args.modes:
        ap.error("mirror needs saved as the reference")
    rows = [row for d in args.study for row in run(d, args.modes)]
    w = csv.DictWriter(sys.stdout, fieldnames=list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
