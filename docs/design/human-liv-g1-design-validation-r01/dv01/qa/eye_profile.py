"""Independent image readings for the brow saddle and outer upper lid.

Read the native pixels of the approved crops and matched DV01 art_head views.
These checks describe the image only. Shading and pigment change the readings.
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

from lip_profile import ART, BANDS, DV, SOURCE_SHA, sample


def readings(person, rev, mode, path, digest, size):
    if sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError(f"image hash mismatch at {path}")
    with Image.open(path) as im:
        x, y = np.arange(im.width), np.arange(im.height)
        if mode != "art":
            if im.size != (size, size):
                raise ValueError(f"unexpected dimensions at {path}")
            u0, v0 = BANDS[person][0]
            x = (x + .5 - size / 2.) * (400. / size) + u0
            y = (y + .5 - size / 2.) * (400. / size) + v0
        alpha = np.asarray(im.convert("RGBA"))[:, :, 3]
        for channel in ("L", "R", "G", "B") if mode == "art" else ("L",):
            a = np.asarray(im.convert("L") if channel == "L" else im.getchannel(channel))
            for shift in (0, -1, 1) if channel == "L" else (0,):
                if person == "M01":
                    metric = "brow_median_8bit"
                    xs = (136, 148, 160)
                    iy = np.flatnonzero(np.abs(y - (157 + shift)) <= 1.5)
                    dx, dy = 0, shift
                else:
                    metric = "upper_dark_y_px"
                    xs = (116, 118, 120, 122, 124, 225, 227, 229, 231, 233)
                    iy = np.flatnonzero((y >= 149) & (y <= 163))
                    dx, dy = shift, 0
                for col in xs:
                    ix = np.flatnonzero(np.abs(x - col - dx) <= 1.5)
                    if not ix.size or not iy.size or np.any(alpha[np.ix_(iy, ix)] != 255):
                        raise ValueError(f"incomplete sampling region at {path}")
                    if person == "M01":
                        value, edge = float(np.median(a[np.ix_(iy, ix)])), ""
                    else:
                        value, edge = sample(a, ix, iy, y)
                    yield dict(person=person, revision=rev, mode=mode, channel=channel,
                               metric=metric, x_px=col, dx_px=dx, dy_px=dy,
                               value=value, edge_columns=edge, png_sha256=digest)


def measure(revisions, clay):
    for person in ("M01", "F01"):
        if not clay:
            path = ART / f"approved-{person}-face-crop.png"
            yield from readings(person, "art", "art", path, SOURCE_SHA[person], None)
        elif person == "F01":
            # The lash stripe used for F01 disappears with a single material.
            continue
        for rev in revisions:
            src = DV / person / rev
            for mode in ("saved", "mirror") if clay else ("study",):
                if clay:
                    folder = src / "relief" / mode
                    meta = json.loads((folder / "uniform.json").read_text())
                    p = meta["views"]["art_head"]
                    if p["camera"] != "art_head" or p["frame"] != 1:
                        raise ValueError("unexpected single-material view")
                    path, digest, size = folder / p["filename"], p["sha256"], p["n"]
                else:
                    meta = json.loads((src / "comparison/face-summary.json").read_text())
                    path, digest, size = src / "renders/1-art_head.png", meta["render_sha256"], 1000
                if (meta["person"], meta["revision"]) != (person, rev):
                    raise ValueError(f"metadata mismatch at {path}")
                yield from readings(person, rev, mode, path, digest, size)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("revisions", nargs="+")
    parser.add_argument("--clay", action="store_true", help="read only M01 with reversed lighting control")
    args = parser.parse_args()
    if any(not re.fullmatch(r"r[0-9]{2}", r) for r in args.revisions):
        parser.error("use rNN revision IDs")
    rows = list(measure(args.revisions, args.clay))
    writer = csv.DictWriter(sys.stdout, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
