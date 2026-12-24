"""Resample fixed M01 DV01 neutral-light patches and compare matched clothed pixels.

Use after qa/verify_lighting.py. Coordinates refer to pixel centres of the 704 px
renders. These observations are not shape measurements or acceptance thresholds.
"""
import argparse
import csv
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image


def raster(root, mode, view):
    path = root / "relief" / mode / (view + ".png")
    with Image.open(path) as image:
        if image.mode != "RGBA" or image.size != (704, 704):
            raise ValueError(f"Unexpected format: {path}")
        return np.asarray(image).copy(), np.asarray(image.convert("L"))


def patches(root, output):
    for mode, view, x, rows in [
        ("saved", "art_head", 349, [326, 338, 350]),
        ("mirror", "art_head", 349, [326, 338, 350]),
        ("mirror", "eye_q", 480, [440, 445, 485, 500]),
        ("clothed", "knee", 170, [380, 404, 420]),
    ]:
        rgba, gray = raster(root, mode, view)
        for y in rows:
            for dx in (-5, 0, 5):
                u = x + dx
                window = np.s_[y - 3:y + 4, u - 7:u + 8]
                if not (rgba[window][:, :, 3] == 255).all():
                    raise ValueError(f"Transparency: {root}/{mode}/{view} ({u},{y})")
                output.writerow([root.name, mode, view, u, y,
                                 f"{gray[window].mean():.3f}", "", "", ""])


def compare(previous, current, output):
    for view in ("shoulder_R", "2-shoulder_R", "knee"):
        a = raster(previous, "clothed", view)[0]
        b = raster(current, "clothed", view)[0]
        delta = np.abs(a.astype(np.int16) - b).max(axis=2)
        output.writerow([current.name, "clothed", view, "", "", "", previous.name,
                         np.count_nonzero(delta), delta.max()])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folders", type=Path, nargs="+")
    args = parser.parse_args()
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow(["revision", "mode", "view", "center_x", "center_y",
                  "mean_L_15x7", "previous", "changed_pixels_RGBA", "max_channel_delta"])
    baseline = None
    prev = None
    for root in args.folders:
        root = root.resolve()
        if root.parent.name != "M01":
            raise ValueError(f"M01 coordinates only: {root}")
        cameras = json.loads((root / "cameras.json").read_text())
        selected = {key: cameras[key] for key in ("art_head", "eye_q", "shoulder_R", "knee")}
        if baseline is not None and baseline != selected:
            raise ValueError(f"Camera mismatch: {root}")
        baseline = selected
        patches(root, out)
        if prev is not None:
            compare(prev, root, out)
        prev = root


if __name__ == "__main__":
    main()
