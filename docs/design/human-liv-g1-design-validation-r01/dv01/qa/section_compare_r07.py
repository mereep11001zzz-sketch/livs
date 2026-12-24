"""Recheck r06 to r07 at common planes. Separately compare the two moving F01 sections.

From dv01, python3 -B qa/section_compare_r07.py > /tmp/r07-comparison.json
"""
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

sys.dont_write_bytecode = True
from section_delta import check, changes, paths

HERE = Path(__file__).resolve().parent
VERSIONS = ("r06", "r07")
MOVING = ("S_ala_R", "S_ala_L")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def load(person, frame, rev):
    record = json.loads((HERE / f"section-test-{rev}.json").read_text())
    check(record["verified"] is True, "unverified study")
    result, = [r for r in record["studies"] if r["person"] == person and r["revision"] == rev]
    archive, info, body = paths(person, rev, frame)
    report = result["frames"][frame]
    check(report["verified"] and body == report["body_geometry_sha256"], (person, rev, frame))
    for p in (archive, archive.with_suffix(".json"), archive.parent.parent / "readback.json"):
        relative = p.relative_to(archive.parent.parent).as_posix()
        check(result["input_sha256"][relative] == digest(p), ("input changed", p))
    planes = {p["id"]: p for p in info["planes"]}
    keys = {f"{k}__{i}" for k, p in planes.items() for i in range(p["loops"])}
    check(len(planes) == len(info["planes"]) == report["planes"], "duplicate or missing plane")
    with np.load(archive, allow_pickle=False) as f:
        check(len(f.files) == len(keys) == report["curves"] and set(f.files) == keys, "curves")
        curves = {k: f[k] for k in f.files}
    check(sum(map(len, curves.values())) == report["points"], "sample count")
    return info, planes, curves


def front(locations, position):
    """Find the frontmost Y of a closed piecewise-linear loop cut by X or Z."""
    a, b = np.asarray(locations, dtype=float).T
    check(not np.any(a == position), "coincidence with a vertex, inspect separately")
    side = a > position
    hits = side != np.roll(side, -1)
    check(hits.sum() >= 2 and hits.sum() % 2 == 0, "bad crossing count")
    t = (position - a[hits]) / (np.roll(a, -1)[hits] - a[hits])
    return float(np.max((1-t) * b[hits] + t * np.roll(b, -1)[hits]))


def check_move(p, q):
    check(p["id"] in MOVING and q["id"] == p["id"], "unexpected moving plane")
    check({k for k in p.keys() | q.keys() if p.get(k) != q.get(k)} == {"center", "anchor"},
          "unexpected plane definition change")
    for section in (p, q):
        check(section["center"] == section["anchor"] and section["center"][1:] == [0, 0] and
              section["u"] == [0, 1, 0] and section["v"] == [0, 0, 1] and
              section["perturbation_mm"] == 0, "not a translated sagittal plane")


def cross_table(states, name, key):
    positions = [p[name]["center"][0] for _, p, _ in states]
    h = states[0][1][key]
    check(h == states[1][1][key] and h["loops"] == 1 and h["center"][:2] == [0, 0] and
          h["u"] == [1, 0, 0] and h["v"] == [0, 1, 0], "not a fixed transverse plane")
    z = h["center"][2]
    y = np.array([[front(c[key + "__0"], x) for x in positions] for _, _, c in states])
    aligned = []
    for _, planes, curves in states:
        # The small orbital loop does not reach either alar height.
        loops = [curves[f"{name}__{i}"] for i in range(planes[name]["loops"])]
        crossing = [loop for loop in loops if loop[:, 1].min() < z < loop[:, 1].max()]
        check(len(crossing) == 1, "ambiguous sagittal section")
        aligned.append(front(crossing[0][:, ::-1], z))
    residual = float(np.abs(np.diag(y) - aligned).max())
    check(residual < .001, "sagittal and transverse samples disagree by 1 micrometre or more")
    return dict(plane=key, z_mm=z, moving_section=name, x_mm=positions,
                y_mm_by_revision_then_x=y.round(7).tolist(),
                dy_fixed_x_mm=(y[1] - y[0]).round(7).tolist(),
                dy_moving_x_on_same_mesh_mm=(y[:, 1] - y[:, 0]).round(7).tolist(),
                dy_sagittal_to_sagittal_mm=round(aligned[1] - aligned[0], 7),
                max_crossing_residual_mm=round(residual, 9))


def compare(person, frame):
    states = [load(person, frame, rev) for rev in VERSIONS]
    (src, old, a), (dst, new, b) = states
    check(all(src[k] == dst[k] for k in ("axes", "coordinates")), "axes")
    check(tuple(old) == tuple(new) and a.keys() == b.keys(), "planes or loops")
    moved = [k for k in old if old[k] != new[k]]
    expected = MOVING if (person, frame) == ("F01", "1") else ()
    check(set(moved) == set(expected), "unexpected moving plane set")
    for k in moved:
        check_move(old[k], new[k])
    table = [cross_table(states, name, key) for name in moved for key in ("H07", "H08")]
    affected, details = set(), []
    common = 0
    for k, plane in old.items():
        if k in moved:
            continue
        for i in range(plane["loops"]):
            common += 1
            name = f"{k}__{i}"
            if np.array_equal(a[name], b[name]):
                continue
            left, right = changes(a[name], b[name])
            check(left or right, ("ordering change", name))
            xyz = plane["center"] + np.asarray(left + right) @ np.asarray([plane["u"], plane["v"]])
            details.append(dict(curve=name, old_only=len(left), new_only=len(right),
                                low_xyz_mm=xyz.min(0).round(6).tolist(),
                                high_xyz_mm=xyz.max(0).round(6).tolist()))
            affected.add(k)
    return dict(person=person, frame=int(frame), moving=moved, sagittal_crossings=table,
                fixed_planes=len(old)-len(moved), fixed_loops=common,
                changed_fixed_planes=len(affected), changed_fixed_loops=len(details), changes=details)


if __name__ == "__main__":
    data = dict(order=VERSIONS, studies=[compare(k, f) for k in ("M01", "F01") for f in ("1", "2")])
    print(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False))
