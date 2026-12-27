# Independent W141 static mirror fixture. No producer create.py reused.
import bpy,sys,json
from pathlib import Path
O=Path(sys.argv[-1]);O.mkdir(exist_ok=True,parents=True);bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;sc.unit_settings.system='METRIC';sc.unit_settings.scale_length=1
nodes=[];truth={'case':'QA-MIXED-MIRROR-141','unit':'m','nodes':{}}
def make(name,par,loc,rot,scale,geo=None):
 me=None
 if geo:
  me=bpy.data.meshes.new(name+'-mesh');me.from_pydata(geo[0],[],geo[1]);me.update();mat=bpy.data.materials.new(name+'-material');mat.use_nodes=True;p=mat.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(.13,.37,.62,1);p.inputs['Metallic'].default_value=.24;p.inputs['Roughness'].default_value=.67;me.materials.append(mat)
  for q in me.polygons:q.use_smooth=False
 ob=bpy.data.objects.new(name,me);sc.collection.objects.link(ob);ob.parent=par;ob.location=loc;ob.rotation_euler=rot;ob.scale=scale;ob['assetId']=name;ob['unit']='m';ob['mirrorIntent']=int(scale[0]*scale[1]*scale[2]<0);nodes.append(ob);return ob
r=make('qa141-root',None,(.17,-.83,.29),(.21,-.09,.31),(-1.14,.89,1.22));geo=([(-.32,.06,-.24),(.46,-.17,.13),(.11,.36,-.05),(-.05,.15,.71)],[(0,2,1),(0,1,3),(1,2,3),(2,0,3)]);a=make('qa141-inherited',r,(.12,.09,.20),(.13,.31,-.24),(.73,1.26,.90),geo);make('qa141-double',a,(-.34,.22,.16),(.10,-.18,.38),(1.11,-.68,1.32),geo);bpy.context.view_layer.update()
for ob in nodes:
 row={'parent':ob.parent['assetId'] if ob.parent else None,'world':[list(x) for x in ob.matrix_world],'local':[list(x) for x in ob.matrix_local],'mirrorIntent':int(ob['mirrorIntent'])}
 if ob.type=='MESH':
  me=ob.data;me.calc_loop_triangles();row['triangles']=[{'xyz':[list(me.vertices[k].co) for k in t.vertices],'normal':list(me.polygons[t.polygon_index].normal)} for t in me.loop_triangles];m=me.materials[0];p=m.node_tree.nodes.get('Principled BSDF');row['material']={'name':m.name,'baseColorFactor':list(p.inputs['Base Color'].default_value),'metallicFactor':p.inputs['Metallic'].default_value,'roughnessFactor':p.inputs['Roughness'].default_value}
 truth['nodes'][ob['assetId']]=row
(O/'source-truth.json').write_text(json.dumps(truth,indent=2));bpy.ops.export_scene.gltf(filepath=str(O/'asset.glb'),export_format='GLB',export_yup=True,export_extras=True,export_normals=True,export_texcoords=False,export_materials='EXPORT',export_animations=False,export_skins=False,export_morph=False,export_cameras=False,export_lights=False,export_apply=False)
