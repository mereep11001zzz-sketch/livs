"""Locate changed section samples between two studies with identical plane definitions.

From dv01, python3 -B qa/section_delta.py r05 r06 > result.csv
Use after verify_sections.py on both versions. A plane extends beyond the named region.
"""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import re
import sys

import numpy as np

ROOT = Path(__file__).resolve().parent.parent


def check(cond, what):
    if not cond:
        raise ValueError(what)


def paths(person, rev, frame):
    root = ROOT / person / rev
    log = json.loads((root / "readback.json").read_text(encoding="utf-8"))
    f = root / "measure" / ("sections-" + frame)
    info = json.loads(f.with_suffix(".json").read_text(encoding="utf-8"))
    check(log["person"] == info["person"] == person and log["revision"] == rev, root)
    check(info["frame"] == int(frame) and info["unit"] == "mm" and not info["rejected_empty"], f)
    digest = log["frames"][frame]["Body"]["geometry_sha256"]
    check(info["body_geometry_sha256"] == digest, f)
    return f.with_suffix(".npz"), info, digest


def changes(a, b):
    """Compare actual samples, irrespective of loop ordering. Include repeated points."""
    old, new = (Counter(map(tuple, x)) for x in (a, b))
    return list((old - new).elements()), list((new - old).elements())


def measure(person, frame, old, new):
    f, src, sh = paths(person, old, frame)
    g, dst, dh = paths(person, new, frame)
    for key in ("planes", "axes", "coordinates"):
        check(src[key] == dst[key], ("different definitions", key, f, g))
    planes = {p["id"]: p for p in src["planes"]}
    loops = {f"{k}__{i}": (p, i) for k, p in planes.items() for i in range(p["loops"])}
    check(len(planes) == len(src["planes"]), "repeated plane")
    entries, affected = [], set()
    old_n = new_n = 0
    with np.load(f, allow_pickle=False) as source, np.load(g, allow_pickle=False) as target:
        for record in (source, target):
            check(len(record.files) == len(loops) and set(record.files) == loops.keys(),
                  ("loop keys", f, g))
        for name, (p, i) in loops.items():
            a, b = source[name], target[name]
            for xy in (a, b):
                check(xy.ndim == 2 and xy.shape[1] == 2 and len(xy) > 2 and
                      np.isfinite(xy).all(), ("coordinates", name))
            old_n += len(a)
            new_n += len(b)
            if np.array_equal(a, b):
                continue
            left, right = changes(a, b)
            # The location of changed connections between unchanged samples is ambiguous.
            check(left or right, ("only ordering differs, inspect separately", name))
            xyz = np.array(p["center"]) + np.array(left + right) @ np.array([p["u"], p["v"]])
            bounds = {axis + "_" + sign + "_mm": f"{v:.5f}"
                      for sign, reducer in [("min", np.min), ("max", np.max)]
                      for axis, v in zip("XYZ", reducer(xyz, axis=0))}
            entries.append(dict(plane=p["id"], loop=i, title=p["title"], selected=p["selected"],
                                old_only=len(left), new_only=len(right), **bounds))
            affected.add(p["id"])
    summary = dict(person=person, frame=frame, old_revision=old, new_revision=new,
                   planes=len(planes), changed_planes=len(affected),
                   loops=len(loops), changed_loops=len(entries), old_points=old_n, new_points=new_n,
                   old_body_sha256=sh, new_body_sha256=dh)
    # Preserve a row for a frame with no changed samples.
    for row in entries or [{}]:
        yield {**summary, **row}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("revisions", nargs=2)
    args = ap.parse_args()
    if any(not re.fullmatch(r"r[0-9]{2}", rev) for rev in args.revisions):
        ap.error("supply the two rNN revisions")
    rows = [r for person in ("M01", "F01") for frame in ("1", "2")
            for r in measure(person, frame, *args.revisions)]
    fields = list(dict.fromkeys(k for row in rows for k in row))
    writer = csv.DictWriter(sys.stdout, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
