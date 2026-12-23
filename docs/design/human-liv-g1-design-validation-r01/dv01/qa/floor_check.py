"""Exact closest-pair certificate for the two F01/r02 sole triangles.

Run in Blender with -- path/to/r02/study.blend path/to/proof.json.
This check does not import the audit or use its intersection routine.
"""
import hashlib
import json
import math
from fractions import Fraction
from pathlib import Path
import sys

import bpy
import numpy as np


TRIANGLES = [574140, 575709]
EXPECTED_STUDY = "c1fdcbc2c3375a7a1c55f3cc0aebdad9a905925fea9eb59d29a4c82e1a8f589e"


def prove(xyz):
    # Float32 Blender coordinates in metres. Convert the exact binary values
    # to rationals BEFORE scaling or projecting. All dot products are exact.
    a, b = np.array([Fraction(float(x))*1000 for x in xyz.flat]).reshape(2, 3, 3)
    edge = b[2] - b[0]
    t = ((a[1] - b[0]) @ edge) / (edge @ edge)
    if not 0 < t < 1:
        raise ValueError("closest-point candidate outside edge")
    foot = b[0] + t * edge
    delta = a[1] - foot
    squared = delta @ delta
    # A-B is the convex hull of the nine vertex differences. If their
    # projections on delta are all >= |delta|², every point of A-B has
    # length >= |delta|. Our candidate belongs to A-B and attains the bound.
    margins = [delta @ (x - y) - squared for x in a for y in b]
    if squared <= 0 or min(margins) < 0:
        raise ValueError("strict separation not certified")
    return {
        "xyz_mm": (xyz.astype(np.float64)*1000).tolist(),
        "closest_a": "A[1]",
        "closest_b": "(1-t)*B[0]+t*B[2]",
        "t": str(t),
        "delta_mm": [str(x) for x in delta],
        "support_margins_mm2": [str(x) for x in margins],
        "distance_squared_mm2": str(squared),
        "distance_mm_approx": math.sqrt(float(squared)),
    }


def measure(scene, frame):
    scene.frame_set(frame)
    body = scene.objects["Body"].evaluated_get(bpy.context.evaluated_depsgraph_get())
    if not np.array_equal(body.matrix_world, np.eye(4)):
        raise ValueError("proof requires identity transform")
    mesh = body.to_mesh()
    try:
        mesh.calc_loop_triangles()
        xyz = np.empty((len(mesh.vertices), 3), dtype=np.float32)
        mesh.vertices.foreach_get("co", xyz.ravel())
        tri = np.empty((len(mesh.loop_triangles), 3), dtype=np.int32)
        mesh.loop_triangles.foreach_get("vertices", tri.ravel())
        ids = tri[TRIANGLES]
        return {
            "world_xyz_mm_sha256": hashlib.sha256(xyz.astype("<f8")*1000).hexdigest(),
            "triangles_sha256": hashlib.sha256(tri.astype("<i4")).hexdigest(),
            "vertex_ids": ids.tolist(),
            **prove(xyz[ids]),
        }
    finally:
        body.to_mesh_clear()


def main(source, output):
    with source.open("rb") as f:
        sha = hashlib.file_digest(f, "sha256").hexdigest()
    if sha != EXPECTED_STUDY or output.suffix != ".json":
        raise ValueError("expected the archived F01/r02/study.blend and a JSON output")
    if bpy.ops.wm.open_mainfile(filepath=str(source.resolve()), load_ui=False,
                               use_scripts=False) != {"FINISHED"}:
        raise RuntimeError("reopen failed")
    scene = bpy.context.scene
    if (scene.get("dv_person"), scene.get("dv_revision"),
        scene.unit_settings.scale_length) != ("F01", "r02", 1.0):
        raise ValueError("wrong scene or scale")
    report = {
        "blender": bpy.app.version_string,
        "study_sha256": sha,
        "triangle_ids": TRIANGLES,
        "frames": {str(i): measure(scene, i) for i in (1, 2)},
    }
    output.write_text(json.dumps(report, indent=2, allow_nan=False)+"\n", encoding="utf-8")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[sys.argv.index("--")+1:]))
