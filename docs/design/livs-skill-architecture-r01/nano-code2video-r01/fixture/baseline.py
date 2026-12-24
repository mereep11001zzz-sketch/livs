import bpy, json, os
from mathutils import Vector
from pathlib import Path

bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine='CYCLES'
scene.cycles.device='CPU'
scene.cycles.samples=8
scene.cycles.seed=73
scene.cycles.use_denoising=False
scene.render.threads_mode='FIXED'
scene.render.threads=2
scene.render.resolution_x=240
scene.render.resolution_y=160
scene.render.resolution_percentage=100
scene.render.fps=12
scene.frame_start=1
scene.frame_end=3
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGB'
scene.view_settings.view_transform='Standard'
scene.world=bpy.data.worlds.new('World')
scene.world.color=(.12,.12,.12)
out=Path(os.environ['LIVS_OUT'])
out.mkdir(parents=True,exist_ok=True)

bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,0))
ground=bpy.context.object
ground.name='Ground'
m=bpy.data.materials.new('GroundMaterial')
m.diffuse_color=(.12,.14,.17,1)
m.use_nodes=True
m.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(.12,.14,.17,1)
m.node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value=.68
ground.data.materials.append(m)

bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=16,location=(0,0,.83))
core=bpy.context.object
core.name='Core'
core.scale=(1,.7,.75)
m=bpy.data.materials.new('CoreMaterial')
m.diffuse_color=(.36,.51,.66,1)
m.use_nodes=True
m.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(.36,.51,.66,1)
m.node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value=.35
core.data.materials.append(m)
for p in core.data.polygons:
    p.use_smooth=True

bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=16,location=(0,-.12,1.26))
cap=bpy.context.object
cap.name='UpperCurve'
cap.scale=(1.1,.48,.24)
m=bpy.data.materials.new('UpperCurveMaterial')
m.diffuse_color=(.71,.45,.32,1)
m.use_nodes=True
m.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(.71,.45,.32,1)
m.node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value=.42
cap.data.materials.append(m)
for p in cap.data.polygons:
    p.use_smooth=True

bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=16,location=(0,-.12,.43))
cap=bpy.context.object
cap.name='LowerCurve'
cap.scale=(1.1,.48,.19)
m=bpy.data.materials.new('LowerCurveMaterial')
m.diffuse_color=(.71,.45,.32,1)
m.use_nodes=True
m.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(.71,.45,.32,1)
m.node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value=.42
cap.data.materials.append(m)
for p in cap.data.polygons:
    p.use_smooth=True

lightdata=bpy.data.lights.new('Key','AREA')
lightdata.energy=600
lightdata.shape='DISK'
lightdata.size=4
light=bpy.data.objects.new('Key',lightdata)
scene.collection.objects.link(light)
light.location=(2,-4,5)
light.rotation_euler=(Vector((0,0,.78))-light.location).to_track_quat('-Z','Y').to_euler()
lightdata=bpy.data.lights.new('Fill','AREA')
lightdata.energy=260
lightdata.shape='DISK'
lightdata.size=3
light=bpy.data.objects.new('Fill',lightdata)
scene.collection.objects.link(light)
light.location=(-3,2,3)
light.rotation_euler=(Vector((0,0,.78))-light.location).to_track_quat('-Z','Y').to_euler()

data=bpy.data.cameras.new('Camera')
camera=bpy.data.objects.new('Camera',data)
scene.collection.objects.link(camera)
scene.camera=camera
data.lens=52

manifest=[]
for frame,pos in enumerate(((4,-7,3),(6,-4,2),(-3,-6,4)),1):
    scene.frame_set(frame)
    camera.location=pos
    camera.rotation_euler=(Vector((0,0,.78))-camera.location).to_track_quat('-Z','Y').to_euler()
    scene.render.filepath=str(out/f'frame-{frame:02d}.png')
    bpy.context.view_layer.update()
    manifest.append({'frame':frame,'matrix':[[round(v,8) for v in row] for row in camera.matrix_world],
        'meshes':[(o.name,len(o.data.vertices),len(o.data.polygons),tuple(round(v,6) for v in o.location),tuple(round(v,6) for v in o.scale),tuple(round(v,6) for v in o.data.materials[0].diffuse_color)) for o in scene.objects if o.type=='MESH']})
    bpy.ops.render.render(write_still=True)
(out/'manifest.json').write_text(json.dumps(manifest,indent=2))
