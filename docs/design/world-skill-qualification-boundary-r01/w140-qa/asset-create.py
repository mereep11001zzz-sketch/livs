import bpy,sys,json
from pathlib import Path
O=Path(sys.argv[-1]);O.mkdir(exist_ok=True,parents=True);bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;sc.unit_settings.system='METRIC';sc.unit_settings.scale_length=1
truth={'case':'QA-tetra-assembly','seed':941,'unit':'m','source_axis':'Z_UP','nodes':{},'materials':{}}
ms=[]
for tag,rgba,metal,rough in [('qa-red',(.11,.03,.27,1),.12,.73),('qa-green',(.02,.48,.30,1),.67,.21)]:
 m=bpy.data.materials.new(tag);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=rgba;p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough;m['livs_material_id']=tag;ms.append(m);truth['materials'][tag]={'baseColorFactor':list(p.inputs['Base Color'].default_value),'metallicFactor':p.inputs['Metallic'].default_value,'roughnessFactor':p.inputs['Roughness'].default_value}
def obj(name,kind,geo=None,parent=None,loc=(0,0,0),rot=(0,0,0),scale=(1,1,1)):
 me=None
 if geo:
  me=bpy.data.meshes.new(name);me.from_pydata(*[geo[0],[],geo[1]]);me.update();u=me.uv_layers.new(name='UVMap')
  for m in ms:me.materials.append(m)
  for pp in me.polygons:
   pp.material_index=pp.index%2;pp.use_smooth=False
   for i,l in enumerate(pp.loop_indices):u.data[l].uv=(.19+i*.17,.09+pp.index*.13+i*.035)
 ob=bpy.data.objects.new(name,me);sc.collection.objects.link(ob);ob.parent=parent;ob.location=loc;ob.rotation_euler=rot;ob.scale=scale
 for k,v in [('livs_id',name),('livs_schema','M25-static-v1'),('livs_unit','m'),('livs_kind',kind)]:ob[k]=v
 return ob
r=obj('QA:assembly','assembly',loc=(.21,-.79,.47),rot=(.09,-.31,.72),scale=(.92,.92,.92));geo=([(-.31,.02,-.18),(.29,-.18,.03),(.12,.43,.23),(-.11,.06,.71)],[(0,2,1),(0,1,3),(1,2,3),(2,0,3)]);q=obj('QA:tetra','component',geo,r,(.11,.05,.14),(.37,.26,-.14),(1.31,.88,.73));geo2=([(-.21,-.09,.08),(.19,-.03,.04),(.15,.36,.13),(-.08,.22,.48)],[(0,2,1),(0,1,3),(1,2,3),(2,0,3)]);obj('QA:child','component',geo2,q,(-.24,.13,.29),(.03,.31,.29),(.87,1.11,1.19));bpy.context.view_layer.update()
for ob in sc.objects:
 rec={'id':ob['livs_id'],'name':ob.name,'kind':ob['livs_kind'],'parent':ob.parent['livs_id'] if ob.parent else None,'world_matrix':[list(row) for row in ob.matrix_world]}
 if ob.type=='MESH':
  me=ob.data;me.calc_loop_triangles();rec['triangles']=[{'material':me.materials[me.polygons[t.polygon_index].material_index]['livs_material_id'],'local':[list(me.vertices[k].co) for k in t.vertices],'world':[list(ob.matrix_world@me.vertices[k].co) for k in t.vertices],'normals':[list(me.corner_normals[k].vector) for k in t.loops],'uv':[list(me.uv_layers.active.data[k].uv) for k in t.loops]} for t in me.loop_triangles]
 truth['nodes'][rec['id']]=rec
(O/'source-truth.json').write_text(json.dumps(truth,indent=2));bpy.ops.export_scene.gltf(filepath=str(O/'asset.glb'),export_format='GLB',export_yup=True,export_extras=True,export_normals=True,export_texcoords=True,export_materials='EXPORT',export_animations=False,export_skins=False,export_morph=False,export_cameras=False,export_lights=False,export_apply=False)
