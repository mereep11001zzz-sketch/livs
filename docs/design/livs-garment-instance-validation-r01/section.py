"""Supplementary S01 scan on the three reopened .blend files, no scene changes."""
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector

root, out = map(Path, sys.argv[sys.argv.index("--")+1:])
xs = list(range(-180, 181, 2))


def scan(stem, name, y, sign):
    bpy.ops.wm.open_mainfile(filepath=str(root/(stem+".blend")), load_ui=False, use_scripts=False)
    view = bpy.context.view_layer
    view.update()
    obj = bpy.context.scene.objects[name].evaluated_get(bpy.context.evaluated_depsgraph_get())
    imat = obj.matrix_world.inverted()
    samples = []
    for x in xs:
        start = imat @ Vector((x/1000, y, -.32))
        vec = imat.to_3x3() @ Vector((0, sign, 0))
        yes, hit, _, _ = obj.ray_cast(start, vec, distance=2)
        if not yes:
            raise ValueError((stem, x))
        samples.append((obj.matrix_world @ hit).y*1000)
    return samples


a = scan("G01-1", "G01-1", 0, -1)
b = scan("dent", "G01-1", 0, -1)
g = scan("layers", "Gauge-400x70", -1, 1)
profile = [[x, round(t, 5), round(r, 5), round(s, 5), round(t-r, 5), round(t-s, 5)]
           for x, t, r, s in zip(xs, g, a, b, strict=True)]
report = dict(z_mm=-320, column=["x", "gauge_y", "normal_y", "dent_y", "normal_gap", "dent_gap"],
              profile=profile, center=profile[xs.index(0)], minimum=min(profile, key=lambda v: v[5]))
print("SECTION", report["center"], report["minimum"])
out.write_text(json.dumps(report, separators=(",", ":"))+"\n")
