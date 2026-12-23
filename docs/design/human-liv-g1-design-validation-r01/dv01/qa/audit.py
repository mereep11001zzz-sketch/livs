"""DV01 static, evaluated geometry inspection. Run in a separate Blender process.

blender -b --factory-startup --disable-autoexec -t 1 --python-exit-code 1 \
    -P qa/audit.py -- M01/study.blend M01/inspection.json
"""
import argparse
import contextlib
import ctypes as ct
import hashlib
import itertools
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
HEIGHTS = {"M01": 1800, "F01": 1700}
EPS = 1e-7                     # kernel arithmetic, not a likeness tolerance
HEIGHT_CHECK = 0.5             # nearest mm, advisory
CHUNK = 16384
KIND = ("cross", "coplanar", "touch", "duplicate")


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def array_digest(a):
    return hashlib.sha256(a).hexdigest()


def studio_digest(p, t):
    # Separate computation, same storage convention as shared/studio.py.
    state = hashlib.sha256()
    for i in range(0, len(p), CHUNK):
        state.update(np.rint(10000. * p[i:i+CHUNK]).astype("<i4"))
    state.update(t.astype("<i4", copy=False))
    return state.hexdigest()


@contextlib.contextmanager
def kernel(directory):
    # Build the adjacent checked-in source only. No downloaded libraries.
    with tempfile.TemporaryDirectory(dir=directory) as d:
        so = Path(d) / "mesh_check.so"
        subprocess.run(["g++", "-O3", "-std=c++17", "-ffp-contract=off",
                        "-fPIC", "-shared", str(HERE / "mesh_check.cpp"),
                        "-o", str(so)], check=True)
        lib = ct.CDLL(str(so))
        data = np.ctypeslib.ndpointer
        xyz = data(dtype=np.float64, ndim=2, flags="C_CONTIGUOUS, ALIGNED")
        ids = data(dtype=np.int32, ndim=2, flags="C_CONTIGUOUS, ALIGNED")
        lib.make_tree.argtypes = [ct.c_int, ct.c_int, xyz, ids]
        lib.make_tree.restype = ct.c_void_p
        lib.release_tree.argtypes = [ct.c_void_p]
        lib.release_tree.restype = None
        lib.inspect_mesh.argtypes = [ct.c_void_p, ct.c_void_p, ct.c_char_p, ct.c_size_t]
        lib.inspect_mesh.restype = ct.c_int
        lib.distances.argtypes = [
            ct.c_void_p, ct.c_int, xyz,
            data(dtype=np.float64, ndim=1, flags="C_CONTIGUOUS, ALIGNED, WRITEABLE"),
            data(dtype=np.int32, ndim=1, flags="C_CONTIGUOUS, ALIGNED, WRITEABLE")]
        lib.distances.restype = ct.c_int
        yield lib


def rounded(point):
    return np.round(point, 7).tolist()


class Mesh:
    """The native tree borrows both arrays until close()."""

    def __init__(self, lib, points, tris):
        self.p = np.ascontiguousarray(points, dtype=np.float64)
        self.t = np.ascontiguousarray(tris, dtype=np.int32)
        if (self.p.ndim != 2 or self.p.shape[1] != 3 or self.t.ndim != 2 or
                self.t.shape[1] != 3 or not self.p.size or not self.t.size or
                max(self.p.size, self.t.size) >= 2**31 or
                not np.all(np.isfinite(self.p)) or self.t.min() < 0 or self.t.max() >= len(self.p)):
            raise ValueError("invalid vertices or indices")
        self.lib = lib
        self.handle = lib.make_tree(len(self.p), len(self.t), self.p, self.t)
        if not self.handle:
            raise MemoryError("BVH build failed")

    def close(self):
        if self.handle:
            self.lib.release_tree(self.handle)
            self.handle = None

    def inspect(self, other=None):
        result = ct.create_string_buffer(32768)
        if self.lib.inspect_mesh(self.handle, other.handle if other else None, result, len(result)):
            raise RuntimeError("mesh check failed")
        return json.loads(result.value)

    def distance(self, pts):
        pts = np.ascontiguousarray(pts, dtype=np.float64)
        if (pts.ndim != 2 or pts.shape[1] != 3 or pts.size >= 2**31 or
                not np.all(np.isfinite(pts))):
            raise ValueError("invalid query")
        distances = np.empty(len(pts), dtype=np.float64)
        ids = np.empty(len(pts), dtype=np.int32)
        if self.lib.distances(self.handle, len(pts), pts, distances, ids):
            raise ValueError("no valid target triangles")
        return distances, ids

    def gaps(self, body, centroids, signed):
        n = len(self.t) if centroids else len(self.p)

        def samples(index):
            return self.p[self.t[index]].mean(axis=-2) if centroids else self.p[index]

        values = np.empty(n, dtype=np.float64)
        nearest = np.empty(n, dtype=np.int32)
        for i in range(0, n, CHUNK):
            j = slice(i, min(n, i+CHUNK))
            values[j], nearest[j] = body.distance(samples(j))
        if not signed:
            np.abs(values, out=values)
        result = {
            "samples": n, "unresolved": int(np.isnan(values).sum()),
            "inside": int((values < -EPS).sum()) if signed else None,
            "touch": int((np.abs(values) <= EPS).sum()),
        }
        if result["unresolved"] == n:
            return result
        for key, op in (("minimum", np.nanargmin), ("maximum", np.nanargmax)):
            i = int(op(values))
            result[key] = {"mm": round(float(values[i]), 7), "id": i,
                           "xyz_mm": rounded(samples(i)), "body_triangle": int(nearest[i])}
        result["p01_p50_p99_mm"] = rounded(np.nanpercentile(values, [1, 50, 99]))
        result["nearest_absolute_mm"] = round(float(np.nanmin(np.abs(values))), 7)
        return result


def role(obj):
    groups = [c.name for c in obj.users_collection]
    if obj.name.startswith("DV.") and any(c.startswith("DV.") for c in groups):
        return "diagnostic"
    if obj.name.startswith("Look.") or any(c.startswith("Look.") for c in groups):
        return "look"
    if obj.name == "Body":
        return "body"
    collection = bpy.data.collections.get("Underwear")
    if collection and obj.name in collection.all_objects:
        return "underwear"
    if obj.name in ("Eye.L", "Eye.R"):
        return "eye"
    return "accessory"


def mesh_from_object(lib, obj, graph):
    evaluated = obj.evaluated_get(graph)
    data = evaluated.to_mesh()
    if data is None:
        raise ValueError("no evaluated mesh")
    try:
        data.calc_loop_triangles()
        xyz = np.empty((len(data.vertices), 3), dtype=np.float32)
        data.vertices.foreach_get("co", xyz.ravel())
        tris = np.empty((len(data.loop_triangles), 3), dtype=np.int32)
        data.loop_triangles.foreach_get("vertices", tris.ravel())
        loose = np.empty(len(data.edges), dtype=np.bool_)
        data.edges.foreach_get("is_loose", loose)
        matrix = np.array(evaluated.matrix_world, dtype=np.float64)
        p = (np.einsum("ij,kj->ki", matrix[:3,:3], xyz) + matrix[:3,3]) * 1000
        info = {
            "role": role(obj), "object_type": obj.type,
            "visible": obj.visible_get(), "hide_render": bool(evaluated.hide_render),
            "visible_camera": bool(evaluated.visible_camera),
            "collections": sorted(c.name for c in obj.users_collection),
            "matrix_world_m": matrix.tolist(),
            "material_slots": [s.material.name if s.material else None for s in obj.material_slots],
            "modifier_types": [m.type for m in evaluated.modifiers],
            "render_difference_candidates": [
                m.name for m in evaluated.modifiers
                if m.show_render != m.show_viewport or
                (m.type in ("SUBSURF", "MULTIRES") and m.render_levels != m.levels)],
            "vertices": len(p), "triangles": len(tris), "polygons": len(data.polygons),
            "loose_edges": int(loose.sum()),
            "geometry_sha256": studio_digest(p, tris),
            "world_xyz_mm_sha256": array_digest(p.astype("<f8", copy=False)),
            "triangles_sha256": array_digest(tris.astype("<i4", copy=False)),
        }
        mesh = Mesh(lib, p, tris)
    finally:
        evaluated.to_mesh_clear()
    return mesh, info


def problem_counts(report):
    return sum(report[k]["pairs"] for k in KIND)


def clean_surface(info):
    top = info["topology"]
    return (not info["loose_edges"] and not any(top[k] for k in (
        "boundary_edges", "edges_over_two_faces", "winding_conflicts",
        "isolated_vertices", "split_fan_vertices", "degenerate_triangles",
        "nonpositive_components")) and not problem_counts(info["self"]))


def frame(lib, scene, frame_id, who, issues):
    scene.frame_set(frame_id)
    graph = bpy.context.evaluated_depsgraph_get()
    report = {
        "pose": "natural" if frame_id == 1 else "A", "objects": {},
        "excluded": {}, "pairs": [], "distance_to_body": {},
    }
    meshes = {}
    infos = report["objects"]

    def note(message, review=False):
        issues["review" if review else "failures"].append(f"frame{frame_id}/{message}")

    def enabled_collections(parent):
        if parent.exclude or parent.collection.hide_render:
            return
        yield parent.collection.name
        for child in parent.children:
            yield from enabled_collections(child)

    active = set(enabled_collections(bpy.context.view_layer.layer_collection))
    if any(obj.is_instance for obj in graph.object_instances):
        note("instances_unchecked", True)
    with contextlib.ExitStack() as stack:
        for obj in sorted(scene.objects, key=lambda o: o.name):
            name = obj.name
            kind = role(obj)
            if kind in ("diagnostic", "look"):
                report["excluded"][name] = kind
                continue
            if obj.type not in ("MESH", "CURVE", "SURFACE", "FONT"):
                if obj.type not in ("CAMERA", "LIGHT", "EMPTY", "ARMATURE"):
                    note(name + "/unsupported_type", True)
                continue
            try:
                m, info = mesh_from_object(lib, obj, graph)
            except ValueError:
                note(name + "/invalid_geometry")
                continue
            stack.callback(m.close)
            meshes[name], infos[name] = m, info
            lo, hi = m.p.min(axis=0), m.p.max(axis=0)
            info["aabb_mm"] = [rounded(lo), rounded(hi)]
            info["span_mm"] = rounded(hi-lo)
            info["topology"] = top = m.inspect()
            info["self"] = m.inspect(m)
            for key, ids in list(top.items()):
                if key.endswith("_examples"):
                    xyz = m.p[ids] if "_vertices_" in key else m.p[m.t[ids]].mean(axis=1)
                    top[key+"_mm"] = rounded(xyz)
            if info["render_difference_candidates"]:
                note(name + "/modifier_settings", True)
            if (not info["visible"] or info["hide_render"] or not info["visible_camera"] or
                    not active.intersection(info["collections"])):
                note(name + "/hidden", kind == "accessory")
            if not clean_surface(info):
                note(name + "/surface_defects", kind == "accessory")
            if kind == "body":
                if top["face_components"] != 1:
                    note(name + "/disconnected")
                if top["euler"] != 2:
                    note(name + "/check_genus", True)
                feet = {}
                for side, mask in (("R", m.p[:,0] > 0), ("L", m.p[:,0] < 0)):
                    z = float(np.min(m.p[mask, 2])) if mask.any() else None
                    feet[side] = z
                    if z is None or abs(z) > HEIGHT_CHECK:
                        note(name + "/floor." + side, True)
                info["minimum_z_by_half_mm"] = feet
                if who in HEIGHTS:
                    delta = hi[2] - lo[2] - HEIGHTS[who]
                    info["height_error_mm"] = round(float(delta), 7)
                    if abs(delta) > HEIGHT_CHECK:
                        note(name + "/height", True)
        if "Body" not in meshes:
            note("no_body")
        garments = [n for n in infos if infos[n]["role"] == "underwear"]
        if not garments:
            note("no_underwear")
        elif who == "F01" and len(garments) < 2:
            note("verify_bra_and_briefs", True)
        for a,b in itertools.combinations(meshes, 2):
            counts = meshes[a].inspect(meshes[b])
            report["pairs"].append({"a": a, "b": b, **counts})
            if problem_counts(counts):
                has_extra = "accessory" in (infos[a]["role"], infos[b]["role"])
                note(a + "~" + b + "/intersections", has_extra)
        if "Body" in meshes:
            body = meshes["Body"]
            clean = clean_surface(infos["Body"])
            for name,m in meshes.items():
                if name == "Body":
                    continue
                if infos["Body"]["topology"]["degenerate_triangles"] == len(body.t):
                    note(name + "/distance_unavailable")
                    continue
                gap = {
                    "signed": clean,
                    "vertices": m.gaps(body, False, clean),
                    "triangle_centers": m.gaps(body, True, clean),
                }
                report["distance_to_body"][name] = gap
                samples = [gap["vertices"], gap["triangle_centers"]]
                if not clean or any(s["unresolved"] for s in samples):
                    note(name + "/gap_sign_unresolved", True)
                if any(s["inside"] for s in samples):
                    note(name + "/inside_body", infos[name]["role"] == "accessory")
                if any(s["touch"] for s in samples):
                    note(name + "/zero_clearance", True)
    return report


def verify_chain(report, source_report, readback):
    """Tie the evaluated objects to the original file and to the measurement pass."""
    checks = report["crosscheck"]
    for kind, path in (("source_report", source_report), ("readback", readback)):
        if not path:
            continue
        ref = json.loads(path.read_text(encoding="utf-8"))
        checks[kind] = {"file_sha256": digest(path), "differences": []}
        failures = checks[kind]["differences"]
        if kind == "source_report":
            if ref["sha256"] != checks["source_sha256"]:
                failures.append("source_sha256")
            if ref["scene"]["person"] != report["scene"]["person"]:
                failures.append("person")
            if ref["issues"]["failures"]:
                failures.append("source_defects")
        else:
            for key, value in (
                    ("person", report["scene"]["person"]),
                    ("revision", report["scene"]["dv_revision"]),
                    ("blend_sha256", report["sha256"]),
                    ("source_sha256", checks["source_sha256"]),
                    ("landmarks_sha256", checks["landmarks_sha256"]),
                    ("cameras_sha256", checks["cameras_sha256"])):
                if ref.get(key) != value:
                    failures.append(key)
        for key, frame_data in report["frames"].items():
            objects = frame_data["objects"]
            expected = ref["frames"][key]
            if kind == "source_report":
                expected = expected["objects"]
            if objects.keys() != expected.keys():
                failures.append(f"frame{key}/object_set")
            for obj in sorted(objects.keys() & expected.keys()):
                for name in ("vertices","triangles","geometry_sha256"):
                    if objects[obj][name] != expected[obj][name]:
                        failures.append(f"frame{key}/{obj}/{name}")
        if failures:
            report["issues"]["failures"].append("crosscheck/"+kind)


def inspect(lib, path, expect_person=None, expect_revision=None, source_report=None, readback=None):
    before = digest(path)
    result = bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)
    if result != {"FINISHED"} or Path(bpy.data.filepath).resolve() != path:
        raise RuntimeError("reopen failed")
    scene = bpy.context.scene
    label = scene.get("dv_person")
    revision = scene.get("dv_revision")
    folder = next((p.name for p in path.parents if p.name in HEIGHTS), None)
    who = expect_person or folder or label
    issues = {"failures": [], "review": []}
    if not label and path.name == "study.blend":
        issues["failures"].append("missing_person")
    if who not in HEIGHTS:
        issues["review"].append("unknown_person")
    if (folder and folder != who) or (label and label != who):
        issues["failures"].append("person_mismatch")
    if ((expect_revision and revision != expect_revision) or
            (not revision and path.name == "study.blend")):
        issues["failures"].append("revision_mismatch")
    unit = scene.unit_settings
    if abs(unit.scale_length - 1.) > 1e-7:
        issues["failures"].append("scale_length")
    if unit.system != "METRIC":
        issues["review"].append("units_display")
    paths = {
        "unpacked_path_count": len(bpy.utils.blend_paths(packed=True)),
        "linked_libraries": len(bpy.data.libraries),
        "all_path_count": len(bpy.utils.blend_paths(packed=False)),
    }
    if paths["unpacked_path_count"] or paths["linked_libraries"]:
        issues["failures"].append("external_references")
    checks = {key+"_sha256": scene.get("dv_"+key+"_sha256")
              for key in ("source","cameras","landmarks")}
    for key in ("cameras", "landmarks"):
        expected = checks[key+"_sha256"]
        if not expected:
            continue
        file = path.with_name(key+".json")
        if not file.is_file() or expected != digest(file):
            issues["failures"].append("crosscheck/"+key)
    report = {
        "schema": "LIVS-DV01-QA-1", "file": path.name, "sha256": before,
        "tools": {"blender": bpy.app.version_string, "numpy": np.__version__,
                  "g++": subprocess.check_output(["g++", "-dumpfullversion"], text=True).strip(),
                  "audit_sha256": digest(HERE / "audit.py"),
                  "kernel_sha256": digest(HERE / "mesh_check.cpp")},
        "scene": {"name": scene.name, "person": who, "dv_person": label,
                  "dv_revision": revision, "unit_system": unit.system,
                  "scale_length": unit.scale_length, "frames": [scene.frame_start, scene.frame_end]},
        "external": paths, "issues": issues, "crosscheck": checks,
        "thresholds": {"geometry_mm": EPS, "degenerate_area_mm2": 1e-10,
                       "height_review_mm": HEIGHT_CHECK},
    }
    if scene.frame_start > 1 or scene.frame_end < 2:
        issues["review"].append("frame_range")
    frames = report["frames"] = {str(i): frame(lib, scene, i, who, issues) for i in (1, 2)}
    natural, pose_a = (f["objects"] for f in frames.values())
    if natural.keys() != pose_a.keys():
        issues["review"].append("objects_changed")
    movement = report["pose_comparison"] = {}
    for name in sorted(natural.keys() & pose_a.keys()):
        n, a = natural[name], pose_a[name]
        movement[name] = {
            "same_triangle_indices": n["triangles_sha256"] == a["triangles_sha256"],
            "same_coordinates": n["world_xyz_mm_sha256"] == a["world_xyz_mm_sha256"],
            "span_x_delta_mm": round(a["span_mm"][0]-n["span_mm"][0], 7),
        }
    if "Body" in movement:
        body = movement["Body"]
        if body["same_coordinates"]:
            issues["failures"].append("identical_body_poses")
        if body["span_x_delta_mm"] <= 0:
            issues["review"].append("no_arm_span_increase")
        if not body["same_triangle_indices"]:
            issues["review"].append("body_triangulation_changed")
    if digest(path) != before:
        raise RuntimeError("file changed during audit")
    verify_chain(report, source_report, readback)
    report["status"] = ("defects" if issues["failures"] else "review" if issues["review"]
                        else "no_findings_in_scope")
    return report


def main(arguments):
    parser = argparse.ArgumentParser()
    parser.add_argument("blend", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--person", choices=HEIGHTS)
    parser.add_argument("--revision")
    parser.add_argument("--source-report",type=Path)
    parser.add_argument("--readback",type=Path)
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args(arguments)
    path = args.blend.resolve(strict=True)
    target = args.out.resolve()
    if path.suffix != ".blend" or target.suffix != ".json" or path == target:
        parser.error("input must be .blend and output .json")
    target.parent.mkdir(parents=True, exist_ok=True)
    with kernel(target.parent) as lib:
        report = inspect(lib, path, args.person, args.revision, args.source_report, args.readback)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=target.parent,
                                     delete=False) as tmp:
        json.dump(report, tmp, indent=2, sort_keys=True, allow_nan=False, ensure_ascii=False)
        tmp.write("\n")
    Path(tmp.name).replace(target)
    print(path.name, report["status"], report["issues"])
    if args.strict and report["status"] != "no_findings_in_scope":
        raise RuntimeError("findings recorded in report")


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--")+1:])
