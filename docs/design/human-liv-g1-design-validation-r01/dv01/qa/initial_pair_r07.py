"""Check and compare the standing 11-view subset for each adult in r06 and r07.

Run from dv01 using python3 -B qa/initial_pair_r07.py > initial-pair.json
Works when the archive has grown beyond the initial 11 views.
"""
import csv
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent
KEYS = ("art_head", "art_body", "head_front", "head_q35", "head_right",
        "head_left", "head_back", "body_front", "body_right", "body_left", "body_back")
VERSIONS = ("r06", "r07")


def require(ok, details):
    if not ok:
        raise ValueError(details)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def inventory(person, version):
    path = ROOT.parent / person / version
    report = json.loads((ROOT / f"section-test-{version}.json").read_text())
    entry, = [e for e in report["studies"] if e["person"] == person and e["revision"] == version]
    study = digest(path / "study.blend")
    require(report["verified"] and entry["input_sha256"]["study.blend"] == study, path)
    camera = digest(path / "cameras.json")
    spec = json.loads((path / "cameras.json").read_text())
    with (path / "renders.csv").open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    selected = {}
    for key in KEYS:
        name = f"1-{key}.png"
        row, = [r for r in rows if r["file"] == name]
        require([row[k] for k in ("study_sha256", "person", "revision", "frame", "view",
                                  "samples", "n", "camera_sha256")] ==
                [study, person, version, "1", key, "48", str(spec[key]["n"]), camera] and
                1 in spec[key]["frames"], (path, key))
        selected[key] = row
    return path, camera, selected


def read(entry, key):
    path, _, rows = entry
    row = rows[key]
    src = path / "renders" / row["file"]
    require(digest(src) == row["png_sha256"], src)
    with Image.open(src) as im:
        require(im.mode == "RGBA" and im.size == (int(row["n"]),) * 2, src)
        return np.asarray(im, dtype=np.int16), np.asarray(im.convert("L"), dtype=np.int16)


def outline(pair, threshold):
    old, new = (a >= threshold for a in pair)
    y, x = np.nonzero(old != new)
    if not len(y):
        return {"pixels": 0}
    ys = np.unique(y)
    changes = dict(pixels=len(y), rows=len(ys),
                   xy_inclusive=[int(x.min()), int(y.min()), int(x.max()), int(y.max())])
    # Only report a displacement if each changed row is a single continuous run
    # whose left edge stays fixed. This avoids confusing gaps and outer edges.
    runs = []
    for mask in (old[ys], new[ys]):
        left = mask.argmax(1)
        right = mask.shape[1] - 1 - mask[:, ::-1].argmax(1)
        if not np.all(mask.sum(1) == right - left + 1):
            return changes
        runs.append((left, right))
    if np.array_equal(runs[0][0], runs[1][0]):
        dx = runs[1][1] - runs[0][1]
        changes.update(right_shift_px=[int(dx.min()), int(dx.max())])
    return changes


def compare(person):
    old, new = [inventory(person, v) for v in VERSIONS]
    require(old[1] == new[1], person)
    views = {}
    for key in KEYS:
        (a, g), (b, h) = read(old, key), read(new, key)
        alpha = (a[:, :, 3], b[:, :, 3])
        solid = (alpha[0] == 255) & (alpha[1] == 255)
        result = dict(png_sha256=[i[2][key]["png_sha256"] for i in (old, new)],
                      max_L_on_common_opaque=int(np.abs(g-h)[solid].max()),
                      alpha_equal=bool(np.array_equal(*alpha)))
        if not result["alpha_equal"]:
            result["masks"] = {str(t): outline(alpha, t) for t in range(32, 225, 32)}
        if person == "M01" and key == "art_head":
            result["under_eye_L"] = {
                str(x): [[float(np.median(img[y-1:y+2, x-9:x+10])) for y in range(528, 541, 4)]
                         for img in (g, h)] for x in (395, 604)}
        views[key] = result
    return dict(camera_sha256=old[1], views=views)


if __name__ == "__main__":
    result = dict(order=VERSIONS, under_eye_y=[528, 532, 536, 540],
                  studies={k: compare(k) for k in ("M01", "F01")})
    print(json.dumps(result, indent=2, allow_nan=False))
