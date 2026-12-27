"""Actual Blender authoring and export. All geometry authored here; no external models."""
import bpy,math,json,sys,random
from pathlib import Path
from mathutils import Vector
argv=sys.argv[sys.argv.index('--')+1:]
out=Path(argv[0]);out.mkdir(parents=True,exist_ok=True);case=argv[1];seed=int(argv[2])
r=random.Random(seed)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene;sc.unit_settings.system='METRIC';sc.unit_settings.scale_length=1
def mat(k, rgba,metal,rough):
 m=bpy.data.materials.new(k);m.use_nodes=True
 p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=rgba;p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough
 m['livs_material_id']=k
 return m
mats=[mat(case+'-mat-timber',(0.22,0.09,0.035,1),0.,.62),mat(case+'-mat-enamel',(.045,.30,.16,1),.12,.34),mat(case+'-mat-steel',(.28,.31,.34,1),.81,.26)]
def tags(ob,key,kind):
 ob['livs_id']=case+':'+key;ob['livs_schema']='M25-static-v1';ob['livs_unit']='m';ob['livs_kind']=kind
def box(x,y,z):
 v=[(a*x/2,b*y/2,c*z/2) for a,b,c in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]]
 q=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
 return v,[(a,b,c) for a,b,c,d in q]+[(a,c,d) for a,b,c,d in q]
def prism(poly,height):
 # orient CCW x/y polygon, triangulated fan caps with outward normals.
 n=len(poly);v=[(x,y,0) for x,y in poly]+[(x,y,height) for x,y in poly]
 f=[]
 for i in range(1,n-1):f.extend([(0,i+1,i),(n,n+i,n+i+1)])
 for i in range(n):j=(i+1)%n;f.extend([(i,j,j+n),(i,j+n,i+n)])
 return v,f
def mesh(key,geo,parent,loc,rot,scale,matpattern):
 me=bpy.data.meshes.new(case+'-'+key+'-mesh');me.from_pydata(geo[0],[],geo[1]);me.update()
 # all triangles explicit, material slots and per-corner UVs exercise split vertices.
 for m in mats:me.materials.append(m)
 u=me.uv_layers.new(name='UVMap')
 for p in me.polygons:
  p.use_smooth=False;p.material_index=matpattern[p.index%len(matpattern)]
  for i,li in enumerate(p.loop_indices):
   u.data[li].uv=((p.index%5)*.13+i*.07,.1+(p.index%7)*.1+i*.04)
 ob=bpy.data.objects.new(case+'-'+key,me);sc.collection.objects.link(ob);ob.parent=parent;ob.location=loc;ob.rotation_euler=rot;ob.scale=scale
 tags(ob,key,'component');return ob
root=bpy.data.objects.new(case+'-assembly',None);sc.collection.objects.link(root);tags(root,'assembly','assembly')
root.location=(.37,-.21,.63);root.rotation_euler=(.21,-.19,.43);root.scale=(1.15,1.15,1.15)
if case=='A':
 mesh('base',box(.74,.45,.12),root,(.025,-.08,.06),(.03,.06,-.07),(1.,.8,1.1),[0,1])
 post=mesh('upright',box(.13,.16,.83),root,(.21,.03,.51),(.12,.17,-.19),(1.1,.94,.85),[2])
 mesh('head',prism([(-.16,-.09),(.19,-.09),(.12,.14),(-.10,.19)],.06),post,(.02,.04,.4),(.10,0,.1),(1.,1.,1.),[1,2,1])
elif case=='B':
 hub=mesh('panel',box(.67,.075,.5),root,(-.4,.2,.2),(.1,.23,-.08),(.85,1.3,1.04),[1,2])
 mesh('sidefoot',prism([(-.18,-.10),(.25,-.06),(.09,.17),(-.21,.13)],.09),root,(-.3,.05,-.1),(0,.22,.13),(1.,1.,1.4),[0,2])
 mesh('trim',box(.04,.08,.39),hub,(.21,.04,.12),(.0,.15,-.2),(1.,1.,1.),[2,1])
else:
 # Held-out seed controls different geometry, topology, count, hierarchy; verifier has no case-specific rules.
 n=5+seed%3;poly=[((.13+.06*r.random())*math.cos(i*2*math.pi/n),(.18+.05*r.random())*math.sin(i*2*math.pi/n)) for i in range(n)]
 hub=mesh('sample-head',prism(poly,.19+.03*r.random()),root,(.2,-.17,.44),(.3,-.1,.4),(1.2,.71,1.05),[1,0,2,2])
 for k in range(2+seed%3):
  mesh('bracket-'+str(k),box(.07+r.random()*.2,.04+r.random()*.11,.12+r.random()*.3),hub,(r.uniform(-.2,.2),r.uniform(-.1,.3),r.uniform(-.15,.15)),(.1*k,-.13*k,.21*k),(1.,1.05,.9),[k%3,(k+1)%3])
bpy.context.view_layer.update()
# Authoring truth measured before export, no glTF import used. Native Blender coordinate basis.
truth={'case':case,'seed':seed,'unit':'m','source_axis':'Z_UP','nodes':{},'materials':{}}
for m in mats:
 p=m.node_tree.nodes.get('Principled BSDF')
 truth['materials'][m['livs_material_id']]=dict(baseColorFactor=list(p.inputs['Base Color'].default_value),metallicFactor=p.inputs['Metallic'].default_value,roughnessFactor=p.inputs['Roughness'].default_value)
for ob in sc.objects:
 rec=dict(id=ob['livs_id'],parent=ob.parent['livs_id'] if ob.parent else None,world_matrix=[list(row) for row in ob.matrix_world],kind=ob['livs_kind'],name=ob.name)
 if ob.type=='MESH':
  me=ob.data;me.calc_loop_triangles();faces=[]
  for tri in me.loop_triangles:
   p=me.polygons[tri.polygon_index]
   faces.append(dict(material=me.materials[p.material_index]['livs_material_id'],local=[list(me.vertices[k].co) for k in tri.vertices],world=[list(ob.matrix_world@me.vertices[k].co) for k in tri.vertices],normals=[list(me.corner_normals[li].vector) for li in tri.loops],uv=[list(me.uv_layers.active.data[li].uv) for li in tri.loops]))
  rec['triangles']=faces
 truth['nodes'][rec['id']]=rec
(out/'source-truth.json').write_text(json.dumps(truth,sort_keys=True,indent=2))
bpy.ops.wm.save_as_mainfile(filepath=str(out/'original.blend'))
for fmt,ext in [('GLB','glb'),('GLTF_SEPARATE','gltf')]:
 bpy.ops.export_scene.gltf(filepath=str(out/f'asset.{ext}'),export_format=fmt,export_yup=True,export_extras=True,export_normals=True,export_texcoords=True,export_materials='EXPORT',export_animations=False,export_skins=False,export_morph=False,export_cameras=False,export_lights=False,export_apply=False)
