"""Build an original, public test asset, not a LIVS character or production art."""
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector

out = Path(sys.argv[sys.argv.index("--") + 1])
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
# Cross-section traces the outer, rim, inner and bottom surfaces of a hollow cup.
profile = [(0.015, 0), (0.072, 0), (0.077, 0.010), (0.090, 0.160),
           (0.082, 0.160), (0.069, 0.014), (0.015, 0.014)]
n = 48
v = [(r*math.cos(j*2*math.pi/n), r*math.sin(j*2*math.pi/n), z)
     for r, z in profile for j in range(n)]
faces = [(k*n+j, k*n+(j+1)%n, (k+1)*n+(j+1)%n, (k+1)*n+j)
         for k in range(len(profile)-1) for j in range(n)]
faces += [tuple(reversed(range(n))), tuple(range((len(profile)-1)*n,len(profile)*n))]
mesh = bpy.data.meshes.new("HollowCupMesh")
mesh.from_pydata(v, [], faces)
mesh.update()
cup = bpy.data.objects.new("HollowCup", mesh)
scene.collection.objects.link(cup)
bpy.ops.mesh.primitive_torus_add(major_segments=32, minor_segments=12,
    major_radius=0.045, minor_radius=0.009, location=(0.107, 0, 0.084),
    rotation=(math.pi/2, 0, 0))
handle = bpy.context.object
handle.name = "Handle"
for obj in (cup, handle):
    mat = bpy.data.materials.new(obj.name + "Ceramic")
    mat.diffuse_color = (0.24, 0.50, 0.63, 1)
    obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = len(p.vertices) == 4
bpy.ops.object.select_all(action="DESELECT")
cup.select_set(True)
handle.select_set(True)
bpy.context.view_layer.objects.active = cup
bpy.ops.export_scene.gltf(filepath=str(out/"import"/"sample.glb"), export_format="GLB",
                          use_selection=True)
bpy.ops.object.camera_add(location=(0.34, -0.47, 0.35))
cam = bpy.context.object
cam.rotation_euler = (Vector((0.025, 0, 0.08))-cam.location).to_track_quat("-Z", "Y").to_euler()
cam.data.type = "ORTHO"
cam.data.ortho_scale = 0.42
scene.camera = cam
bpy.ops.object.light_add(type="AREA", location=(0.20, -0.22, 0.46))
light = bpy.context.object
light.rotation_euler = (Vector((0,0,0.08))-light.location).to_track_quat("-Z","Y").to_euler()
light.data.energy = 28
light.data.shape = "DISK"
light.data.size = 0.30
scene.world = bpy.data.worlds.new("Studio")
scene.world.use_nodes = True
scene.world.node_tree.nodes["Background"].inputs[0].default_value = (0.24,0.24,0.24,1)
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 8
scene.cycles.use_denoising = False
scene.render.resolution_x = scene.render.resolution_y = 256
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = "//sample.png"
bpy.ops.wm.save_as_mainfile(filepath=str(out/"sample.blend"))
bpy.ops.render.render(write_still=True)
