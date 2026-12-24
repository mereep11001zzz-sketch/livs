"""Reopen F01 studies, check the H07/H08 sections and trace the visible cheek transition.

blender -b --factory-startup --disable-autoexec -t 1 --python-exit-code 1 \
  -P qa/verify_ala.py -- output.json F01/r05 F01/r06
"""
import argparse
import csv
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def load(folder):
    report = read(folder / "readback.json")
    name = folder / "study.blend"
    check(report["blend_sha256"] == audit.digest(name), "study")
    check(report["cameras_sha256"] == audit.digest(folder / "cameras.json"), "cameras")
    check(report["person"] == "F01" and report["revision"] == folder.name, folder)
    with (folder / "renders.csv").open(encoding="utf-8") as f:
        photo = next(r for r in csv.DictReader(f) if r["file"] == "1-art_head.png")
    check(photo["study_sha256"] == report["blend_sha256"] and
          photo["camera_sha256"] == report["cameras_sha256"] and
          photo["png_sha256"] == audit.digest(folder / "renders/1-art_head.png")
          and photo["frame"] == "1" and photo["n"] == "1000", "archived picture")
    bpy.ops.wm.open_mainfile(filepath=str(name), load_ui=False, use_scripts=False)
    s = bpy.context.scene
    s.frame_set(1)
    check((s["dv_person"], s["dv_revision"]) == ("F01", folder.name), "scene version")
    dg = bpy.context.evaluated_depsgraph_get()
    ob = s.objects["Body"]
    ev = ob.evaluated_get(dg)
    check(np.array_equal(np.array(ev.matrix_world), np.eye(4)), "body transform")
    data = ev.data
    data.calc_loop_triangles()
    pts = np.empty((len(data.vertices), 3), dtype=np.float32)
    tri = np.empty((len(data.loop_triangles), 3), dtype=np.int32)
    data.vertices.foreach_get("co", pts.ravel())
    data.loop_triangles.foreach_get("vertices", tri.ravel())
    g = audit.studio_digest(pts.astype(float) * 1000, tri)
    check(g == report["frames"]["1"]["Body"]["geometry_sha256"], "Body")
    cam = s.objects["DV.art_head"]
    check(cam.data.type == "PERSP" and cam.data.sensor_fit == "HORIZONTAL"
          and max(abs(cam.data.shift_x), abs(cam.data.shift_y)) < 1.e-8
          and cam["dv_pixels"] == 1000, "camera")
    check(np.allclose(np.array(cam.matrix_world), report["camera"]["art_head"]["world_matrix_m"],
                      atol=1.e-7, rtol=0), "camera matrix")
    tree = BVHTree.FromObject(ob, dg)
    scene_sha = {"study_sha256": report["blend_sha256"], "body_sha256": g,
                 "camera_sha256": report["cameras_sha256"], "art_head_sha256": photo["png_sha256"]}
    return tree, cam, scene_sha, report["frames"]["1"]


def summarize(x, y, pixels, spacing):
    """Search on the medial and lateral slopes separately. No anatomical label is fitted."""
    check(np.all(np.diff(x) > 0) and x[0] < 12 and x[-1] > 35, "profile coverage")
    def change(pos):
        return (np.interp(pos - spacing, x, y) - np.interp(pos + spacing, x, y)) / (2*spacing)
    def location(a, b, high):
        pos = np.arange(a, b+.01, .25)
        values = change(pos)
        i = np.argmax(values) if high else np.argmin(abs(values))
        return [float(pos[i]), round(float(np.interp(pos[i], x, pixels)), 3),
                round(float(values[i]), 4), bool(i == 0 or i == len(pos)-1)]
    return {"steep": location(14, 22, True), "shallow": location(21, 33, False)}


def inspect(folder):
    tree, cam, ids, meshes = load(folder)
    center = cam.matrix_world.translation
    basis = cam.matrix_world.to_quaternion().to_matrix()
    focal = cam.data.lens * 1000. / cam.data.sensor_width

    def cast(u, v):
        ray = basis @ Vector((u - 499.5, 499.5 - v, -focal))
        hit, _, _, _ = tree.ray_cast(center, ray.normalized(), 4.)
        check(hit is not None, ("missing surface", u, v))
        return np.array(hit, dtype=float) * 1000.

    def project(point):
        x, y, z = basis.transposed() @ (Vector(point * .001) - center)
        check(z < 0, "behind camera")
        return 499.5 - focal*x/z, 499.5 + focal*y/z

    others = {}
    for name, mesh in meshes.items():
        if name == "Body":
            continue
        corners = product(*zip(*mesh["bbox_mm"]))
        vs = [project(np.array(corner))[1] for corner in corners]
        check(max(vs) < 599.5 or min(vs) > 634.5, (name, "potential obstruction"))
        others[name] = [round(min(vs), 3), round(max(vs), 3)]

    # Ungraded geometry. Every pixel center in this window has a first Body hit.
    cols = np.arange(390, 610)
    rows = np.arange(600, 635)
    cloud = np.asarray([[cast(x, y) for x in cols] for y in rows])
    errors = [max(abs(u-x), abs(v-y)) for y, line in zip(rows, cloud)
              for x, p in zip(cols, line) for u, v in [project(p)]]
    max_return_px = round(float(max(errors)), 6)
    check(max(errors) < .01, "round trip >0.01 px")
    visible = {}
    for v in (606, 610, 614, 618, 622, 626):
        visible[str(v)] = {}
        for name, polarity in (("screen_left", 1), ("screen_right", -1)):
            line = cloud[v - rows[0]]
            selection = slice(109, None, -1) if polarity == 1 else slice(110, None)
            x, y, _ = line[selection].T
            visible[str(v)][name] = summarize(polarity*x, y, cols[selection], 1.)

    meta = read(folder / "measure/sections-1.json")
    check(meta["body_geometry_sha256"] == ids["body_sha256"], "sections")
    cuts = {}
    with np.load(folder / "measure/sections-1.npz", allow_pickle=False) as archive:
        for key in ("H07", "H08"):
            plane = next(d for d in meta["planes"] if d["id"] == key)
            check(plane["loops"] == 1 and plane["u"] == [1., 0., 0.] and
                  plane["v"] == [0., 1., 0.] and plane["center"][:2] == [0., 0.], plane)
            pts = archive[key + "__0"]
            z = plane["center"][2]
            result = dict(points=len(pts), z_mm=z, xy_sha256=sha256(pts.tobytes()).hexdigest())
            for name, polarity in (("screen_left", 1), ("screen_right", -1)):
                take = (pts[:, 1] > 90) & (polarity * pts[:, 0] >= 8) & (polarity * pts[:, 0] <= 38)
                arc = np.column_stack((pts[take].astype(float), np.full(take.sum(), z)))
                arc = arc[np.argsort(polarity*arc[:, 0])]
                uv = np.array([project(p) for p in arc])
                errors = [np.linalg.norm(cast(*sample)-p) for p, sample in zip(arc, uv)]
                check(max(errors) < .01, ("hidden section or wrong surface", key, max(errors)))
                result[name] = dict(visible_points=len(arc), max_error_mm=round(float(max(errors)), 6),
                                    v_range_px=np.round([uv[:, 1].min(), uv[:, 1].max()], 3).tolist(),
                                    samples={str(h): summarize(polarity*arc[:, 0], arc[:, 1], uv[:, 0], h)
                                             for h in (.75, 1., 1.5, 2.)})
            cuts[key] = result
    return dict(revision=folder.name, **ids, other_object_vertical_bounds_px=others,
                image_samples=int(cloud.size // 3),
                max_return_px=max_return_px, visible_profiles=visible, sections=cuts), cloud


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("out", type=Path)
    ap.add_argument("studies", type=Path, nargs=2)
    args = ap.parse_args(sys.argv[sys.argv.index("--")+1:])
    studies, clouds = zip(*(inspect(s.resolve()) for s in args.studies))
    check(studies[0]["camera_sha256"] == studies[1]["camera_sha256"], "camera mismatch")
    payload = dict(blender=bpy.app.version_string, studies=studies,
                   sample_fields=["absolute_x_mm", "image_u_px", "outward_drop_mm_per_mm", "on_limit"],
                   same_sections=studies[0]["sections"] == studies[1]["sections"],
                   max_displacement_mm=float(np.linalg.norm(clouds[1]-clouds[0], axis=2).max()))
    args.out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
    print("Same H07/H08", payload["same_sections"], "max mm", payload["max_displacement_mm"])
