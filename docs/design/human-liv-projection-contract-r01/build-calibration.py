"""NON-HUMAN calibration geometry only. Blender 4.3.2."""
import bpy, json, hashlib, math
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view
from pathlib import Path
P=Path(__file__).parent
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.unit_settings.system='METRIC'
s.unit_settings.scale_length=1
s.render.engine='CYCLES'
s.cycles.device='CPU'; s.cycles.samples=8; s.cycles.use_denoising=False
s.render.threads_mode='FIXED'; s.render.threads=4
s.render.resolution_x=s.render.resolution_y=384
s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGB'
s.view_settings.view_transform='Standard'
s.view_settings.look='None'
s.view_settings.exposure=0;s.view_settings.gamma=1
s.world=bpy.data.worlds.new('Calibration dark background')
s.world.use_nodes=True
s.world.node_tree.nodes.get('Background').inputs['Color'].default_value=(.015,.015,.015,1)
def mat(name,rgb):
    m=bpy.data.materials.new(name); m.use_nodes=True
    nodes=m.node_tree.nodes;nodes.clear()
    emit=nodes.new('ShaderNodeEmission');emit.inputs['Color'].default_value=(*rgb,1)
    emit.inputs['Strength'].default_value=1
    out=nodes.new('ShaderNodeOutputMaterial');m.node_tree.links.new(emit.outputs[0],out.inputs[0])
    return m
def box(name,center,dimensions,rgb):
    bpy.ops.mesh.primitive_cube_add(size=1,location=center)
    o=bpy.context.object;o.name=name;o.dimensions=dimensions
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    o.data.materials.append(mat(name,rgb));return o
geom=[
box('main block',(0,0,.40),(.40,.32,.70),(.10,.20,.45)),
box('anatomical-right indicator',(.25,.08,.63),(.20,.20,.18),(.90,.30,.05)),
box('anterior indicator',(-.10,.22,.26),(.18,.20,.17),(.04,.65,.20)),
box('posterior indicator',(.10,-.21,.48),(.17,.16,.18),(.58,.14,.65)),
box('upper indicator',(-.12,-.08,.80),(.16,.14,.10),(.80,.65,.07))]
points=[
('P1_RIGHT_HIGH',(.28,.14,.75),(255,0,0)),
('P2_LEFT_BACK',(-.24,-.15,.56),(0,255,0)),
('P3_BACK_LOW',(.12,-.23,.40),(0,0,255)),
('P4_FRONT_LOW',(-.13,.21,.20),(255,0,255)),
('P5_TOP',(0.,0.,.90),(0,255,255))]
markers=[]
for name,loc,clr in points:
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20,ring_count=12,radius=.012,location=loc)
    ob=bpy.context.object;ob.name=name;ob.data.materials.append(mat(name,[x/255 for x in clr]));ob.hide_render=True;markers.append(ob)
# camera frame u=screen right,v=screen up,w=backwards toward camera
axes={
    'front':((-1,0,0),(0,0,1),(0,1,0)),
    'anatomical_left':((0,-1,0),(0,0,1),(-1,0,0)),
    'anatomical_right':((0,1,0),(0,0,1),(1,0,0)),
    'back':((1,0,0),(0,0,1),(0,-1,0)),
    'top':((1,0,0),(0,1,0),(0,0,1)),
    'bottom':((-1,0,0),(0,1,0),(0,0,-1))}
center=Vector((0,0,.45)); cameras={}
for name,(u,v,w) in axes.items():
    d=bpy.data.cameras.new(name);d.type='ORTHO';d.ortho_scale=1.2;d.clip_start=.01;d.clip_end=10
    o=bpy.data.objects.new(name,d);s.collection.objects.link(o)
    rot=Matrix((u,v,w)).transposed().to_4x4()
    rot.translation=center+Vector(w)*3
    o.matrix_world=rot;cameras[name]=o
s.camera=cameras['front'];bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=str(P/'calibration.blend'))
def sha(f): return hashlib.sha256((P/f).read_bytes()).hexdigest()
source_sha=sha('calibration.blend')
manifest={'schema':'LIVS_PROJECTION_CALIBRATION_R01','mode':'synthetic','source':'calibration.blend','source_sha256':source_sha,'scene_version':bpy.app.version_string,'asset_id':'CAL-NONHUMAN-R01','pose_id':'FIXED','units':'m','size_px':[384,384],'ortho_scale_m':1.2,'center_m':list(center),'points':[{'id':n,'xyz_m':loc,'rgb':clr} for n,loc,clr in points],'views':[]}
for name,cam in cameras.items():
    s.camera=cam;bpy.context.view_layer.update()
    # canonical view basis as measured from camera, not merely the requested basis
    m=cam.matrix_world.to_3x3()
    basis=[list(m.col[i]) for i in range(3)]
    observed={}
    for ob in markers:
        uv=world_to_camera_view(s,cam,ob.matrix_world.translation)
        observed[ob.name]=[uv.x*384-.5,(1-uv.y)*384-.5]
    for ob in geom: ob.hide_render=False
    for ob in markers: ob.hide_render=True
    normal=name+'-normal.png';s.render.filepath=str(P/normal);bpy.ops.render.render(write_still=True)
    for ob in geom: ob.hide_render=True
    for ob in markers: ob.hide_render=False
    debug=name+'-markers.png';s.render.filepath=str(P/debug);bpy.ops.render.render(write_still=True)
    manifest['views'].append({'view':name,'asset_id':manifest['asset_id'],'pose_id':manifest['pose_id'],'source_sha256':source_sha,'camera_type':cam.data.type,'size_px':[384,384],'ortho_scale_m':float(cam.data.ortho_scale),'basis':basis,'center_m':list(cam.matrix_world.translation-Vector(basis[2])*3),'projection_px':observed,'normal':normal,'normal_sha256':sha(normal),'markers':debug,'markers_sha256':sha(debug)})
(P/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
