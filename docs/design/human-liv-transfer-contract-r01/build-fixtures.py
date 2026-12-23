"""Blender calibration assets: nonhuman, no third-party geometry."""
import bpy,math,json,hashlib
from pathlib import Path
from mathutils import Vector
P=Path(__file__).parent;F=P/'fixtures';F.mkdir(exist_ok=True)
def reset():
 bpy.ops.wm.read_factory_settings(use_empty=True)
 s=bpy.context.scene;s.unit_settings.system='METRIC';s.unit_settings.scale_length=1;s.render.fps=24;s.frame_start=1;s.frame_end=25
 return s
def export(name,anim=False,skin=True,morph=True):
 bpy.ops.export_scene.gltf(filepath=str(F/(name+'.glb')),export_format='GLB',export_yup=True,export_animations=anim,export_skins=skin,export_morph=morph)
def material(name,roughness=.7,metallic=0,texture=False,alpha=False):
 m=bpy.data.materials.new(name);m.use_nodes=True
 p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(.2,.4,.65,1);p.inputs['Roughness'].default_value=roughness;p.inputs['Metallic'].default_value=metallic
 if texture:
  img=bpy.data.images.new('SyntheticChecker',width=4,height=4,alpha=False)
  pix=[]
  for y in range(4):
   for x in range(4):pix.extend((.95,.30,.05,1) if (x+y)%2 else (.04,.15,.6,1))
  img.pixels= pix;img.pack();node=m.node_tree.nodes.new('ShaderNodeTexImage');node.image=img;m.node_tree.links.new(node.outputs['Color'],p.inputs['Base Color'])
 if alpha:
  p.inputs['Alpha'].default_value=.5;m.surface_render_method='BLENDED'
 return m
def beam(name,mat):
 verts=[];faces=[]
 for z in (0,.25,.5,.75,1):
  verts += [(-.1,-.07,z),(.1,-.07,z),(.1,.07,z),(-.1,.07,z)]
 faces.append((3,2,1,0))
 for z in range(4):
  for i in range(4):faces.append((z*4+i,z*4+(i+1)%4,(z+1)*4+(i+1)%4,(z+1)*4+i))
 faces.append((16,17,18,19))
 mesh=bpy.data.meshes.new(name);mesh.from_pydata(verts,[],faces);mesh.update()
 ob=bpy.data.objects.new(name,mesh);bpy.context.scene.collection.objects.link(ob);ob.data.materials.append(mat)
 uv=mesh.uv_layers.new(name='UVMap')
 # unique UV by face corners (all quads)
 for face in mesh.polygons:
  for i,j in enumerate(face.loop_indices):uv.data[j].uv=[(0,0),(1,0),(1,1),(0,1)][i]
 return ob
def rig(ob):
 arm=bpy.data.armatures.new('CALIBRATION_RIG');r=bpy.data.objects.new('CALIBRATION_RIG',arm);bpy.context.scene.collection.objects.link(r)
 bpy.context.view_layer.objects.active=r;r.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
 b=arm.edit_bones.new('UpperArm.L');b.head=(0,0,0);b.tail=(0,0,.5)
 b2=arm.edit_bones.new('Forearm.L');b2.head=(0,0,.5);b2.tail=(0,0,1);b2.parent=b;b2.use_connect=True
 bpy.ops.object.mode_set(mode='OBJECT')
 g1=ob.vertex_groups.new(name='UpperArm.L');g2=ob.vertex_groups.new(name='Forearm.L')
 for i,v in enumerate(ob.data.vertices):
  w=max(0,min(1,(v.co.z-.25)/.5));g1.add([i],1-w,'REPLACE');g2.add([i],w,'REPLACE')
 mod=ob.modifiers.new('Bind','ARMATURE');mod.object=r;ob.parent=r
 return r
def add_morph(ob):
 ob.shape_key_add(name='Basis');k=ob.shape_key_add(name='WidenTop')
 for v in k.data:
  if v.co.z>.5:v.co.x*=1+(v.co.z-.5)*.8
def add_anim(r,s):
 b=r.pose.bones['Forearm.L'];b.rotation_mode='XYZ'
 b.rotation_euler=(0,0,0);b.keyframe_insert(data_path='rotation_euler',frame=1)
 b.rotation_euler=(.4,0,0);b.keyframe_insert(data_path='rotation_euler',frame=25)
 s.frame_set(1)
variants=[
 ('plain',False,False,False,False,False,.7,0),
 ('pbr-factors',False,False,False,False,False,.15,.9),
 ('skin',True,False,False,False,False,.7,0),
 ('morph',False,True,False,False,False,.7,0),
 ('texture',False,False,True,False,False,.7,0),
 ('clip',True,False,False,True,False,.7,0),
 ('alpha',False,False,False,False,True,.7,0),
 ('combined',True,True,True,True,True,.7,0)]
for name,skin,morph,tex,anim,alpha,rough,metal in variants:
 s=reset();o=beam('CalibrationBeam',material('CalibrationMaterial',rough,metal,tex,alpha))
 if skin:r=rig(o)
 if morph:add_morph(o)
 if anim:add_anim(r,s)
 if name=='combined':
  bpy.ops.wm.save_as_mainfile(filepath=str(F/'combined.blend'),compress=True)
 export(name,anim,skin,morph)
for corrected in (False,True):
 s=reset()
 for name,p in [('Axis_Right',(.2,0,0)),('Axis_Forward',(0,.3,0)),('Axis_Up',(0,0,.4))]:
  if corrected:p=(-p[0],-p[1],p[2])
  bpy.ops.mesh.primitive_cube_add(size=.04,location=p);bpy.context.object.name=name
 export('axis-canonical' if corrected else 'axis-default',False,False,False)
print('built',len(list(F.glob('*.glb'))),'GLBs')
s=reset();o=beam('CalibrationBeam',material('CalibrationMaterial'));add_morph(o)
bpy.ops.export_scene.gltf(filepath=str(F/'morph-dense.glb'),export_format='GLB',export_yup=True,export_animations=False,export_skins=False,export_morph=True,export_try_sparse_sk=False)
s=reset();o=beam('CalibrationBeam',material('CalibrationMaterial'));r=rig(o);o.parent=None
export('skin-root',False,True,False)
print('built',len(list(F.glob('*.glb'))),'GLBs including dense morph and root skin')
