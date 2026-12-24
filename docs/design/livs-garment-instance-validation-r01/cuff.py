"""Only the aligned right cuff, assembled from two saved editions in memory."""
from pathlib import Path
import json
import sys

import bpy
from mathutils import Vector

root, out, *flags = sys.argv[sys.argv.index("--")+1:]
art = Path(root)/"art"
out = Path(out)
out.mkdir(exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(art/"G01-4.blend"), load_ui=False, use_scripts=False)
scene = bpy.context.scene
inner = scene.objects["G01-4"]
with bpy.data.libraries.load(str(art/"G03-1.blend"), link=False) as (src, dst):
    dst.objects = [name for name in src.objects if name.startswith("G03-1")]
for ob in dst.objects:
    scene.collection.objects.link(ob)
outer = scene.objects["G03-1"]
outer.location.z = .02
bpy.context.view_layer.update()


def measure(obj, normal, interior):
    g = bpy.context.evaluated_depsgraph_get()
    ob = obj.evaluated_get(g)
    inv = ob.matrix_world.inverted()
    origin = Vector((.570, 0., -.100))
    v = Vector(normal)
    start = origin if interior else origin+.35*v
    ray = v if interior else -v
    ok, pos, _, _ = ob.ray_cast(inv @ start, inv.to_3x3() @ ray, distance=.6)
    if not ok:
        raise RuntimeError("surface absent")
    return ((ob.matrix_world @ pos)-origin).dot(v)*1000


ends = {obj.name: round(max((obj.matrix_world @ v.co).x for v in obj.data.vertices)*1000, 4)
        for obj in (inner, outer)}
gaps = {}
for side, vec in {"front": (0, -1, 0), "back": (0, 1, 0), "top": (0, 0, 1), "bottom": (0, 0, -1)}.items():
    inside = measure(inner, vec, False)
    outside = measure(outer, vec, True)
    gaps[side] = dict(inner_radius=round(inside, 5), outer_radius=round(outside, 5),
                      gap_mm=round(outside-inside, 5))
report = dict(ends_x_mm=ends, axis_origin_mm=[570, 0, -100], shoulder_offset_mm=20, section=gaps)
print("CUFF", report, flush=True)
(out/"cuff-section.json").write_text(json.dumps(report, indent=2, sort_keys=True)+"\n")
if set(ends.values()) != {580.} or any(abs(m["gap_mm"]-(39.32 if side == "bottom" else 19.32)) > .05
                                       for side, m in gaps.items()):
    raise RuntimeError("unexpected sleeve geometry")
if "--render" in flags:
    target = Vector((.566, 0., -.11))
    v = Vector((1., -.56, .24)).normalized()
    cam = scene.camera
    cam.location = target+v*3.1
    cam.rotation_euler = (-v).to_track_quat("-Z", "Y").to_euler()
    cam.data.ortho_scale = .52
    scene.render.filepath = str(out/"cuff.png")
    if (out/"cuff.png").exists():
        raise FileExistsError("new directory required for rendering")
    bpy.ops.render.render(write_still=True)
