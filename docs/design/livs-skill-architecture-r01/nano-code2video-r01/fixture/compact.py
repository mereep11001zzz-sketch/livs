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

placements=(
 ('Ground',(0,0,0),(1,1,1),(.12,.14,.17,1),.68),
 ('Core',(0,0,.83),(1,.7,.75),(.36,.51,.66,1),.35),
 ('UpperCurve',(0,-.12,1.26),(1.1,.48,.24),(.71,.45,.32,1),.42),
 ('LowerCurve',(0,-.12,.43),(1.1,.48,.19),(.71,.45,.32,1),.42),
)
for name,location,scale,color,rough in placements:
    if name=='Ground':
        bpy.ops.mesh.primitive_plane_add(size=200,location=location)
    else:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=16,location=location)
    o=bpy.context.object
    o.name=name
    o.scale=scale
    m=bpy.data.materials.new(name+'Material')
    m.diffuse_color=color
    m.use_nodes=True
    bsdf=m.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value=color
    bsdf.inputs['Roughness'].default_value=rough
    o.data.materials.append(m)
    if name!='Ground':
        for poly in o.data.polygons:
            poly.use_smooth=True

def aim(o,location):
    o.location=location
    o.rotation_euler=(Vector((0,0,.78))-o.location).to_track_quat('-Z','Y').to_euler()

for name,energy,size,location in (('Key',600,4,(2,-4,5)),('Fill',260,3,(-3,2,3))):
    d=bpy.data.lights.new(name,'AREA')
    d.energy=energy
    d.shape='DISK'
    d.size=size
    o=bpy.data.objects.new(name,d)
    scene.collection.objects.link(o)
    aim(o,location)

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
