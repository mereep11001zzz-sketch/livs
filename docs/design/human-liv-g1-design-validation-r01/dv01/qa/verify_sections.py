"""DV01 independent section round trip. Requires only checked-in files.

blender -b --factory-startup --disable-autoexec -t 1 --python-exit-code 1 \
  -P qa/verify_sections.py -- results.json M01/r01 F01/r01
"""
import argparse
import csv
import json
import math
from pathlib import Path
import sys
import tempfile

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE))
import audit

AXIS_HALF_STEP = 5e-7       # origin and basis recorded to six decimals
CSV_HALF_STEP = 5e-5        # widths, lengths and areas to four decimals
NUMERIC = 1e-7              # numerical allowance in each reported unit


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def check_table(xy, half_step, row):
    """Bound the effects of float32 point storage and decimal CSV rounding."""
    next_xy = np.roll(xy, -1, axis=0)
    prev_xy = np.roll(xy, 1, axis=0)
    length = np.linalg.norm(next_xy-xy, axis=1).sum()
    area = .5*((next_xy[:,1]-xy[:,1])*(next_xy[:,0]+xy[:,0])).sum()
    # For signed polygon area, the first-order coefficient of a point's
    # displacement is half the chord between its adjacent points.
    bound_area = .5*np.sum(half_step*(np.linalg.norm(next_xy-prev_xy, axis=1) +
                                     np.roll(half_step, -1)))
    checks = {
        "perimeter_mm": (length, 2*half_step.sum()),
        "signed_area_mm2": (area, bound_area),
        "width_u_mm": (np.ptp(xy[:,0]), 2*half_step.max()),
        "depth_v_mm": (np.ptp(xy[:,1]), 2*half_step.max()),
    }
    delta = {key: abs(float(row[key])-value) for key, (value, _) in checks.items()}
    require(all(np.isfinite(x) for x in delta.values()), "non-finite CSV field")
    mismatches = [key for key, residual in delta.items()
                  if residual > checks[key][1]+CSV_HALF_STEP+NUMERIC]
    return delta, mismatches


def inspect_curves(path, frame, who, body, surface, summary):
    prefix = path/"measure"/f"sections-{frame}"
    section = read_json(prefix.with_suffix(".json"))
    require(section["person"] == who and section["frame"] == int(frame)
            and section["unit"] == "mm" and section["body_geometry_sha256"] == surface,
            "sections belong to a different subject, pose, unit or mesh")
    planes = {p["id"]: p for p in section["planes"]}
    require(planes and len(planes) == len(section["planes"]) == summary["planes"],
            "missing or duplicated plane")
    expected = {key+"__"+str(i): key for key,p in planes.items() for i in range(p["loops"])}
    require(expected and len(expected) == summary["loops"], "loop count mismatch")
    with prefix.with_suffix(".csv").open(encoding="utf-8",newline="") as stream:
        rows = list(csv.DictReader(stream))
    require(len(rows) == len(expected) and {r["curve"] for r in rows} == expected.keys(),
            "CSV loop index mismatch")

    samples = unknown = over = 0
    largest = max_budget = max_fraction = 0.
    worst = None
    table_error, bad_rows = {}, []
    with np.load(prefix.with_suffix(".npz"), allow_pickle=False) as curves:
        require(len(curves.files) == len(expected) and set(curves.files) == expected.keys(),
                "NPZ loop index mismatch")
        for row in rows:
            name = row["curve"]
            require(row["person"] == who and row["frame"] == frame and
                    row["plane"] == expected[name], "CSV identification mismatch")
            plane = planes[row["plane"]]
            axes = np.asarray([plane[k] for k in ("u","v","normal")], dtype=float)
            origin = np.asarray(plane["center"], dtype=float)
            require(axes.shape == (3,3) and origin.shape == (3,) and
                    np.max(np.abs(axes @ axes.T - np.eye(3))) <= 2e-6 and
                    np.linalg.det(axes) > 0, "invalid plane basis")
            stored = curves[name]
            require(stored.dtype == np.dtype("<f4") and stored.shape == (int(row["points"]),2)
                    and len(stored) >= 3 and np.isfinite(stored).all(), "invalid section points")
            xy = stored.astype(float)
            half_step = .5*np.linalg.norm(np.spacing(np.abs(stored)).astype(float), axis=1)
            delta, failures = check_table(xy, half_step, row)
            for key,value in delta.items():
                table_error[key] = max(table_error.get(key, 0.), float(value))
            if failures:
                bad_rows.append({"curve": name, "fields": failures})

            xyz = origin + (xy[:,0:1]*axes[0] + xy[:,1:2]*axes[1])
            # True axes are orthonormal. Add the stored-coordinate error to
            # a triangle-inequality bound on rounded origin and basis components.
            budget = half_step + math.sqrt(3)*AXIS_HALF_STEP*(1+np.abs(xy).sum(axis=1))+NUMERIC
            dist, ids = body.distance(xyz)
            absolute = np.abs(dist)
            samples += len(xy)
            unknown += int(np.count_nonzero(~np.isfinite(absolute)))
            over += int(np.count_nonzero(absolute > budget))
            if not np.isfinite(absolute).any():
                continue
            i = int(np.nanargmax(absolute))
            max_budget = max(max_budget,float(np.max(budget)))
            max_fraction = max(max_fraction,float(np.nanmax(absolute/budget)))
            if absolute[i] > largest or worst is None:
                largest = float(absolute[i])
                worst = {"curve": name, "index": i, "body_triangle": int(ids[i]),
                         "xyz_mm": audit.rounded(xyz[i]), "budget_mm": float(budget[i])}
    empty = section["rejected_empty"]
    require(empty == summary["empty"], "inconsistent list of empty planes")
    return {
        "verified": not (empty or unknown or over or bad_rows),
        "planes": len(planes), "curves": len(rows), "points": samples, "empty": empty,
        "body_geometry_sha256": surface, "unresolved_points": unknown,
        "points_over_rounding_bound": over, "max_distance_mm": largest, "worst": worst,
        "max_rounding_bound_mm": max_budget, "max_fraction_of_bound": max_fraction,
        "max_table_residual": table_error, "table_bad_rows": len(bad_rows),
        "table_examples": bad_rows[:6],
    }


def inspect_file(lib, path):
    files = ["study.blend","measure/dimensions.json","audit.json","readback.json"] + [
        f"measure/sections-{i}.{ext}" for i in (1,2) for ext in ("csv","json","npz")]
    hashes = {file: audit.digest(path/file) for file in files}
    dimensions = read_json(path/"measure/dimensions.json")
    report = read_json(path/"audit.json")
    readback = read_json(path/"readback.json")
    require(hashes["study.blend"] == dimensions["study_sha256"] ==
            report["sha256"] == readback["blend_sha256"], "study SHA mismatch")
    require(bpy.ops.wm.open_mainfile(filepath=str(path/"study.blend"), load_ui=False,
                                     use_scripts=False) == {"FINISHED"}, "study reopen failed")
    scene = bpy.context.scene
    who, rev = scene["dv_person"], scene["dv_revision"]
    require(who in audit.HEIGHTS and who == dimensions["person"] == readback["person"] ==
            report["scene"]["dv_person"] and rev == dimensions["revision"] ==
            readback["revision"] == report["scene"]["dv_revision"], "study ID mismatch")
    require(abs(scene.unit_settings.scale_length-1.) < 1e-7, "scale mismatch")
    frames = {}
    for frame in ("1","2"):
        scene.frame_set(int(frame))
        mesh, props = audit.mesh_from_object(lib,scene.objects["Body"],
                                             bpy.context.evaluated_depsgraph_get())
        try:
            measured = dimensions["frames"][frame]
            audited = report["frames"][frame]["objects"]["Body"]
            for key in ("geometry_sha256","world_xyz_mm_sha256","triangles_sha256"):
                require(props[key] == audited[key], "audit geometry mismatch: "+key)
            sha = props["geometry_sha256"]
            require(sha == readback["frames"][frame]["Body"]["geometry_sha256"] ==
                    measured["body_sha256"], "measurement mesh mismatch")
            frames[frame] = inspect_curves(path,frame,who,mesh,sha,measured["section_summary"])
        finally:
            mesh.close()
        print(who,rev,frame,"max mm",frames[frame]["max_distance_mm"],flush=True)
    require(all(audit.digest(path/file) == h for file,h in hashes.items()), "input changed")
    return {"person": who, "revision": rev, "input_sha256": hashes,
            "mesh_audit_status": report["status"], "frames": frames}


def main(argv):
    parser = argparse.ArgumentParser()
    parser.add_argument("output",type=Path)
    parser.add_argument("studies",nargs="+",type=Path)
    args = parser.parse_args(argv)
    out = args.output.resolve()
    paths = [d.resolve(strict=True) for d in args.studies]
    require(out.suffix == ".json" and not any(out.is_relative_to(p) for p in paths),
            "choose a separate JSON output outside the study directories")
    out.parent.mkdir(exist_ok=True,parents=True)
    with audit.kernel(out.parent) as lib:
        studies = [inspect_file(lib,path) for path in paths]
    require(len({s["person"] for s in studies}) == len(studies) and
            len({s["revision"] for s in studies}) == 1, "duplicate subject or mixed revisions")
    frames = [f for study in studies for f in study["frames"].values()]
    result = {
        "scope": "stored Body section points and CSV geometry only",
        "tools": {"blender": bpy.app.version_string, "numpy": np.__version__,
                  "sha256": {p:audit.digest(HERE/p) for p in
                             ("verify_sections.py","audit.py","mesh_check.cpp")}},
        "rounding": {"axis_half_step": AXIS_HALF_STEP, "csv_half_step": CSV_HALF_STEP,
                     "numeric_allowance": NUMERIC, "coordinates": "float32"},
        "verified": all(f["verified"] for f in frames),
        "points": sum(f["points"] for f in frames),
        "max_distance_mm": max(f["max_distance_mm"] for f in frames),
        "studies": sorted(studies,key=lambda s:s["person"]),
    }
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=out.parent,
                                     delete=False) as tmp:
        json.dump(result,tmp,indent=2,sort_keys=True,allow_nan=False,ensure_ascii=False)
        tmp.write("\n")
    Path(tmp.name).replace(out)
    if not result["verified"]:
        raise RuntimeError("round-trip failures recorded in report")


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--")+1:])
