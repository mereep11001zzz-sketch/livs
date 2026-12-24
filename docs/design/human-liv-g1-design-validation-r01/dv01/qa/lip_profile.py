"""Reread three bands of the visible mouth seam in unmodified DV01 PNGs.

From dv01 run python3 -B qa/lip_profile.py r02 r03 > result.csv
The measured quantity is image darkness, not a surface or an expression label.
"""
import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

import numpy as np
from PIL import Image

DV = Path(__file__).resolve().parents[1]
ART = DV.parents[1] / "human-liv-baseline-r03"
# Source crop coordinates in pixels. Sample slightly inside the corners.
# Centre of pupil pair, centre of y search, x at left / middle / right.
BANDS = {
    "M01": ((147, 159), 250, (114, 148, 181)),
    "F01": ((174.5, 161), 241, (149, 176, 204)),
}
SOURCE_SHA = {
    "M01": "ac5ea22f6439dd2f577015bf0ca0df8fc33fc7d878573e1e1379d4d8941e92ec",
    "F01": "da571c5d3f246020a02de73895dfc4aed28a6994163293010db9095416f8d440",
}


def sample(values, ix, iy, y):
    # First (uppermost) row in case of ties. Median over native columns.
    idx = values[np.ix_(iy, ix)].argmin(axis=0)
    edge = np.count_nonzero((idx == 0) | (idx == len(iy) - 1))
    return round(float(np.median(y[iy[idx]])), 3), int(edge)


def read_pixels(path, person, revision, expected_sha):
    digest = sha256(path.read_bytes()).hexdigest()
    if digest != expected_sha:
        raise ValueError(f"image hash mismatch for {person} {revision}")
    (u0, v0), middle, xs = BANDS[person]
    with Image.open(path) as image:
        x, y = np.arange(image.width), np.arange(image.height)
        if revision != "art":
            # DV01 original-angle registration as defined in shared/optic.py
            if image.size != (1000, 1000):
                raise ValueError("expected a 1000 px DV01 face render")
            x, y = (x - 499.5) * .4 + u0, (y - 499.5) * .4 + v0
        iy = np.flatnonzero(abs(y - middle) <= 5)
        alpha = np.asarray(image.convert("RGBA"))[:, :, 3]
        for mode in ("L", "R", "G", "B"):
            if revision != "art" and mode != "L":
                continue
            a = np.asarray(image.convert("L") if mode == "L" else image.getchannel(mode))
            for shift in (0, -1, 1) if mode == "L" else (0,):
                row = dict(person=person, revision=revision, channel=mode, shift_px=shift)
                hits = 0
                for key, col in zip(("left", "middle", "right"), xs):
                    ix = np.flatnonzero(abs(x - (col + shift)) <= 1.5)
                    if not ix.size or not iy.size or np.any(alpha[np.ix_(iy, ix)] < 255):
                        raise ValueError("sampling region missing or transparent")
                    row[key + "_y_px"], edge = sample(a, ix, iy, y)
                    hits += edge
                delta = .5 * (row["left_y_px"] + row["right_y_px"]) - row["middle_y_px"]
                yield dict(row, end_mean_minus_middle_px=round(delta, 3),
                           edge_columns=hits, png_sha256=digest)


def measure(revisions, build):
    for person in BANDS:
        path = ART / f"approved-{person}-face-crop.png"
        yield from read_pixels(path, person, "art", SOURCE_SHA[person])
        for revision in revisions:
            src = DV / person / revision
            info = json.loads((src / "comparison/face-summary.json").read_text())
            if (info["person"], info["revision"]) != (person, revision):
                raise ValueError(f"face summary mismatch for {person} {revision}")
            png = src / "renders/1-art_head.png"
            if not png.is_file() and build:
                png = build / revision / person / "renders/1-art_head.png"
            yield from read_pixels(png, person, revision, info["render_sha256"])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("revisions", nargs="+")
    p.add_argument("--build", type=Path, help="optional root of in-progress render folders")
    args = p.parse_args()
    if any(not re.fullmatch(r"r[0-9]{2}", r) for r in args.revisions):
        p.error("use rNN version IDs")
    rows = list(measure(args.revisions, args.build))
    writer = csv.DictWriter(sys.stdout, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)


if __name__ == "__main__":
    main()
