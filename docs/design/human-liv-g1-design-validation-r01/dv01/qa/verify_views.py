"""Audit DV01 overlay rows against their archived PNGs and section samples.

Run from dv01 with: python3 -B qa/verify_views.py r04 r05 > checks.json
The 2D drawing intervals are taken as given. No silhouette is repositioned.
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
AXIS = {"front": (-1, 0, 0), "left": (0, -1, 0),
        "right": (0, 1, 0), "back": (1, 0, 0)}
SETS = ("S01", "R02", "R03", "H02")


def require(ok, label):
    if not ok:
        raise ValueError(str(label))


def sha(p):
    return sha256(p.read_bytes()).hexdigest()


def index_csv(p, **keys):
    with p.open(encoding="utf-8", newline="") as f:
        return [r for r in csv.DictReader(f) if all(r[k] == v for k, v in keys.items())]


def runs(coords):
    if not coords:
        return []
    result = []
    lo = hi = coords[0]
    for value in coords[1:]:
        if value > hi + 1:
            result.append((lo, hi))
            lo = value
        hi = value
    return result + [(lo, hi)]


def intervals(text):
    return [tuple(map(float, part.split(".."))) for part in text.split("|")]


def raster_at_z(mask, head, height, origin, step, z):
    # Nearest pixel at each grid column and the nearest grid height.
    spacing, span, top = (.5, 348, 12) if head else (1., 423, 35)
    offset = round((height + top - z) / spacing) * spacing - top
    j = round(origin[1] + offset / step)
    require(0 <= j < len(mask), "outside PNG")
    cols = []
    for ix in range(-span, span + 1):
        col = round(origin[0] + ix * spacing / step)
        if 0 <= col < mask.shape[1] and mask[j, col]:
            cols.append(ix)
    return [(a * spacing, b * spacing) for a, b in runs(cols)]


def project(r, plane, arrays, axis, shift):
    key = plane["id"]
    ends = []
    for i in range(plane["loops"]):
        raw = arrays[f"{key}__{i}"]
        u = (np.dot(axis, plane["center"]) - shift +
             np.asarray(raw, dtype=float) @ [np.dot(axis, plane[k]) for k in ("u", "v")])
        ends.append((float(u.min()), float(u.max())))
    listed = intervals(r["body_cut_all_projected_intervals_mm"])
    require(len(listed) == len(ends) and np.allclose(listed, ends, atol=.005001, rtol=0), r)
    lo, hi = ends[plane["selected"]]
    fields = ("main_cut_start_mm", "main_cut_end_mm", "main_cut_span_mm")
    errors = [abs(float(r[k]) - value) for k, value in zip(fields, (lo, hi, hi - lo))]
    require(max(errors) <= .000501, r)
    return len(ends), max(errors)


def side_landmarks(tables, meta, folder, who, rev, height):
    """Remove the shared ankle position without treating it as an observation."""
    rows = index_csv(tables / "points.csv", person=who, revision=rev)
    joints = json.loads((folder / "landmarks.json").read_text())["joints"]
    records = []
    for series in ("R02", "R03", "S01"):
        for view in ("left", "right"):
            sign = AXIS[view][1]
            ref = next(d for d in meta if d["set"] == series and d["person"] == who
                       and d["view"] == view and d["revision"] == "art")
            x, y = ref["uv_origin_at_crown_px"]
            mm = ref["mm_per_px"]
            values = {}
            for part in ("ankle", "knee", "hip", "wrist", "elbow", "shoulder"):
                key = part + (".L" if view == "left" else ".R")
                r = next(d for d in rows if d["set"] == series and d["view"] == view
                         and d["feature"] == key)
                observed = ((float(r["source_x_px"]) - x) * mm,
                            height - (float(r["source_y_px"]) - y) * mm)
                model = (sign * joints[key][1], joints[key][2])
                delta = (float(r["d_screen_mm"]), float(r["d_z_mm"]))
                require(np.allclose(np.subtract(model, observed), delta, rtol=0, atol=.003), r)
                values[part] = dict(delta_y_mm=sign * delta[0], delta_z_mm=delta[1],
                                    read_window_mm=float(r["reading_window_mm"]))
            require(abs(values["ankle"]["delta_y_mm"]) < .001, "unregistered ankle")
            relative = {k: round(values["wrist"][k] - values["hip"][k], 3)
                        for k in ("delta_y_mm", "delta_z_mm")}
            relative["combined_read_window_mm"] = round(
                values["wrist"]["read_window_mm"] + values["hip"]["read_window_mm"], 2)
            records.append(dict(series=series, side=view, joints=values,
                                wrist_minus_hip=relative))
    return records


def art_offset(tables, folder, who, rev):
    """Reread both ankles from the saved masks; only evaluate a whole-image shift."""
    d = folder / "comparison"
    data = json.loads((d / "silhouette.json").read_text())
    require(data["render_sha256"] == sha(folder / "renders/1-art_body.png"), "art_body")
    with Image.open(d / "reference-mask.png") as ref, Image.open(d / "projected-mask.png") as obj:
        truth, model = np.asarray(ref, dtype=bool), np.asarray(obj, dtype=bool)
    require(truth.shape == model.shape == (1024, 1024), "masks")
    y0, y1 = (886, 921) if who == "M01" else (887, 918)

    def edges(mask):
        pairs = []
        for y in range(y0, y1 + 1):
            run = [(a, b) for a, b in runs(np.flatnonzero(mask[y]).tolist()) if b - a >= 2]
            require(len(run) == 2, "ankle bands")
            pairs.append(run)
        return np.median(pairs, axis=0)
    delta = (edges(model) - edges(truth)).mean(axis=1)
    ranges = {}
    for i, side in enumerate(("R", "L")):
        raw = index_csv(d / "silhouette-rows.csv", zone="ankle", side=side)
        require([int(q["y_px"]) for q in raw] == list(range(y0, y1+1)), "ankle rows")
        midpoints = {}
        for kind in ("model", "source", "low", "high"):
            xx = [[float(r[f"{kind}_{col}_px"]) for col in ("x0", "x1")] for r in raw]
            midpoints[kind] = float(np.median(xx, axis=0).mean())
        require(midpoints["model"] - midpoints["source"] == delta[i], "ankle offset")
        ranges[side] = [midpoints["model"] - midpoints[k] for k in ("low", "high")]
    pixel_move = round(-float(delta.mean()))
    moved = np.zeros_like(model)
    w = model.shape[1]
    dst = slice(max(0, pixel_move), min(w, w + pixel_move))
    src = slice(max(0, -pixel_move), min(w, w - pixel_move))
    moved[:, dst] = model[:, src]
    tests = index_csv(tables / "registration-tests.csv", person=who, revision=rev,
                      registration="ankle_pair")
    gains = {}
    for r in tests:
        sl = slice(*data["bands"][r["zone"]]["y_incl_excl"])
        a, b, c = truth[sl], model[sl], moved[sl]
        before, after = [(a & m).sum() / (a | m).sum() for m in (b, c)]
        change = round(float(100 * (after - before)), 4)
        require(pixel_move == int(r["applied_integer_px"])
                and abs(after - float(r["iou"])) < 1.e-7
                and change == float(r["change_percentage_points"]), r)
        gains[r["zone"]] = change
    require(set(gains) == set(data["bands"]), "missing comparison")
    return dict(ankle_image_right_positive_px=dict(R=float(delta[0]), L=float(delta[1])),
                threshold_low_high_px=ranges, shift_px=pixel_move,
                iou_change_percentage_points=gains)


def inspect(rev, who, height):
    folder = DV / who / rev
    tables = DV / "views" / rev
    rows = index_csv(tables / "sections.csv", revision=rev, person=who)
    meta = json.loads((tables / "registration.json").read_text())["records"]
    records = [d for d in meta if d["revision"] == rev and d["person"] == who]
    registration = {(d["set"], d["view"]): d for d in records}
    require(len(records) == len(registration)
            and set(registration) == {(s, v) for s in SETS for v in AXIS}, "registration")
    report = json.loads((folder / "readback.json").read_text())
    study = sha(folder / "study.blend")
    cameras = json.loads((folder / "cameras.json").read_text())
    camera_sha = sha(folder / "cameras.json")
    require(report["cameras_sha256"] == camera_sha and report["blend_sha256"] == study,
            "readback")
    section = json.loads((folder / "measure/sections-1.json").read_text())
    require(section["body_geometry_sha256"] == report["frames"]["1"]["Body"]["geometry_sha256"],
            "Body SHA")
    source = json.loads((DV / "qa" / ("section-test-" + rev + ".json")).read_text())
    check = next(d for d in source["studies"] if d["person"] == who and d["revision"] == rev)
    for name in ("study.blend", "measure/sections-1.json", "measure/sections-1.npz"):
        require(check["input_sha256"][name] == sha(folder / name), name)
    require(check["frames"]["1"]["verified"], "section audit")
    with np.load(folder / "measure/sections-1.npz", allow_pickle=False) as archive:
        arrays = {k: archive[k] for k in archive.files if re.fullmatch("[HT][0-9]{2}__[0-9]+", k)}
    cams = {}
    selected = {}
    for series, view in registration:
        axis = AXIS[view]
        head = series == "H02"
        reg = registration[series, view]
        cam = ("head_" if head else "body_") + view
        photo = folder / "renders" / ("1-" + cam + ".png")
        require(reg["path"] == photo.relative_to(DV.parents[1]).as_posix(), photo)
        require(reg["study_sha256"] == study, "study")
        if cam not in cams:
            items = index_csv(folder / "renders.csv", file=photo.name)
            require(len(items) == 1 and items[0]["study_sha256"] == study
                    and items[0]["png_sha256"] == sha(photo)
                    and items[0]["camera_sha256"] == camera_sha, photo)
            spec = cameras[cam]
            require(spec["projection"] == "ORTHO" and not any(spec["shift"])
                    and tuple(spec["uvw"][0]) == axis and spec["uvw"][1] == [0, 0, 1], cam)
            n = spec["n"]
            step = spec["width_mm"] / n
            with Image.open(photo) as im:
                require(im.size == (n, n) and im.mode == "RGBA", photo)
                mask = np.asarray(im.getchannel("A")) >= 128
            x0 = (n - 1) / 2 - np.dot(axis, spec["center_mm"]) / step
            y0 = (n - 1) / 2 - (height - spec["center_mm"][2]) / step
            if head:
                y = round(y0 + 45 / step)
                cols = np.flatnonzero(mask[y - 3:y + 4].any(axis=0))
                x = (int(cols[0]) + int(cols[-1])) / 2
            else:
                x = x0
            cams[cam] = (mask, [x, y0], step, (x - x0) * step)
        mask, origin, step, shift = cams[cam]
        require(np.allclose(reg["uv_origin_at_crown_px"], origin, rtol=0, atol=1e-8)
                and abs(reg["mm_per_px"] - step) < 1e-8
                and abs(reg["drawing_shift_excluded_mm"] - shift) < 1e-8, reg)
        for p in section["planes"]:
            if not re.fullmatch(("H" if head else "T") + "[0-9]{2}", p["id"]):
                continue
            z = p["center"][2]
            if head and z < height - 283:
                continue
            selected[series, view, p["id"]] = (p, raster_at_z(mask, head, height, origin,
                                                              step, z), shift)
    loops = 0
    worst = 0.
    offsets = []
    for item in rows:
        series, view, plane = (item[k] for k in ("set", "view", "plane"))
        p, measured, shift = selected.pop((series, view, plane))
        require(abs(p["center"][2] - float(item["z_mm"])) <= .000501, item)
        require(intervals(item["render_intervals_mm"]) == measured, item)
        count, err = project(item, p, arrays, AXIS[view], shift)
        loops += count
        worst = max(worst, err)
        if view not in ("left", "right") or plane not in ("T08", "T11", "T12"):
            continue
        reference = intervals(item["drawing_intervals_mm"])
        require(len(measured) == len(reference) == 1, item)
        a, b = reference[0]
        c, d = measured[0]
        offsets.append(dict(series=series, side=view, plane=plane,
                            front_positive_center_delta_mm=AXIS[view][1] * (c+d-a-b) / 2,
                            span_delta_mm=(d-c)-(b-a)))
    require(not selected, "missing rows")
    return dict(person=who, revision=rev, study_sha256=study, rendered_pngs=len(cams),
                registration_sha256=sha(tables / "registration.json"),
                overlay_sections_sha256=sha(tables / "sections.csv"),
                overlay_points_sha256=sha(tables / "points.csv"),
                plate_views=len(registration), interval_rows=len(rows), loop_projections=loops,
                max_table_error_mm=round(worst, 8), sagittal_2d=offsets,
                ankle_test=art_offset(tables, folder, who, rev),
                side_offsets=side_landmarks(tables, meta, folder, who, rev, height))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("revisions", nargs="+", choices=("r04", "r05"))
    versions = ap.parse_args().revisions
    results = [inspect(rev, who, h) for rev in versions
               for who, h in (("M01", 1800), ("F01", 1700))]
    json.dump(dict(verified=True, results=results), sys.stdout, indent=2)
    print()
