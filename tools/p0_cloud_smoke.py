"""P0 cloud preflight: synthetic skin + rig GLB round trip; no game engine required."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = ("docs/implementation/README.md", "docs/design/01-human-liv.md",
            "game/README.md")
BLENDER_JOB = r"""
from pathlib import Path
import bpy
import json
from mathutils import Vector
import sys

output = Path(sys.argv[sys.argv.index("--") + 1])
bpy.ops.wm.read_factory_settings(use_empty=True)
arm = bpy.data.armatures.new("CloudFixture")
rig = bpy.data.objects.new("CloudFixture", arm)
bpy.context.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig
rig.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
bone = arm.edit_bones.new("FixtureBone")
bone.head = (0, 0, 0)
bone.tail = (0, 0, 1)
bpy.ops.object.mode_set(mode="OBJECT")
mesh = bpy.data.meshes.new("FixtureSkin")
mesh.from_pydata([(0, 0, 0), (.25, 0, 0), (.25, 0, 1), (0, 0, 1)], [], [(0, 1, 2, 3)])
mesh.update()
skin = bpy.data.objects.new("FixtureSkin", mesh)
bpy.context.collection.objects.link(skin)
skin.parent = rig
modifier = skin.modifiers.new("FixtureBinding", "ARMATURE")
modifier.object = rig
group = skin.vertex_groups.new(name="FixtureBone")
group.add(list(range(4)), 1.0, "REPLACE")
bpy.ops.export_scene.gltf(filepath=str(output), export_format="GLB", export_animations=False)
assert output.read_bytes()[:4] == b"glTF"
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(output))
rig = next(o for o in bpy.context.scene.objects if o.type == "ARMATURE")
skin = next(o for o in bpy.context.scene.objects if o.type == "MESH")
assert rig.pose.bones.get("FixtureBone")
assert any(m.type == "ARMATURE" and m.object == rig for m in skin.modifiers)
group = skin.vertex_groups["FixtureBone"]
assert all(any(g.group == group.index and g.weight > .99 for g in v.groups) for v in skin.data.vertices)
def points():
    bpy.context.view_layer.update()
    ob = skin.evaluated_get(bpy.context.evaluated_depsgraph_get())
    return [ob.matrix_world @ v.co for v in ob.data.vertices]
rest = points()
assert abs(max(p.z for p in rest) - min(p.z for p in rest) - 1) < 1e-5
pose = rig.pose.bones["FixtureBone"]
pose.rotation_mode = "XYZ"
pose.rotation_euler.x = .4
bent = points()
assert max((a-b).length for a,b in zip(rest,bent)) > .1
pose.rotation_euler.x = 0
assert max((a-b).length for a,b in zip(rest,points())) < 1e-5
print("LIVS_FIXTURE_PASS " + json.dumps({"blender": bpy.app.version_string, "skin": True, "pose_reset": True}))
"""

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blender", default="blender")
    parser.add_argument("--require-blender", action="store_true")
    args = parser.parse_args()
    missing = [f for f in EXPECTED if not (ROOT / f).is_file()]
    if missing:
        parser.error("incomplete checkout: " + ", ".join(missing))
    print("LIVS_CHECKOUT_PASS", flush=True)
    blender = shutil.which(args.blender)
    if not blender:
        print("LIVS_FIXTURE_NOT_RUN: Blender unavailable", flush=True)
        return 2 if args.require_blender else 0
    with tempfile.TemporaryDirectory(prefix="livs-p0-") as work:
        job = Path(work) / "fixture.py"
        job.write_text(BLENDER_JOB, encoding="utf-8")
        cmd = [blender, "--background", "--factory-startup", "--disable-autoexec",
               "--python-exit-code", "1", "--python", str(job), "--", str(Path(work) / "fixture.glb")]
        return subprocess.run(cmd, check=False, timeout=120).returncode

if __name__ == "__main__":
    sys.exit(main())
