import bpy, json, sys, math, random
from pathlib import Path
from mathutils import Vector
out=Path(sys.argv[sys.argv.index('--')+1]); case=sys.argv[sys.argv.index('--')+2]; seed=int(sys.argv[sys.argv.index('--')+3]); out.mkdir(parents=True,exist_ok=True)
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
sc=bpy.context.scene; sc.unit_settings.system='METRIC'; sc.unit_settings.scale_length=1
r=random.Random(seed)
def put(name,parent=None,t=(0,0,0),rot=(0,0,0),s=(1,1,1),intent=False):
 o=bpy.data.objects.new(name,None); sc.collection.objects.link(o); o.parent=parent;o.location=t;o.rotation_euler=rot;o.scale=s;o['assetId']=name;o['unit']='m';o['mirrorIntent']=int(intent);return o
def mesh(name,parent,verts,faces,c):
 m=bpy.data.meshes.new(name);m.from_pydata(verts,[],faces);m.update();o=bpy.data.objects.new(name,m);sc.collection.objects.link(o);o.parent=parent;o['assetId']=name;o['unit']='m';o['mirrorIntent']=0
 mat=bpy.data.materials.new(name+'-mat');mat.use_nodes=True;bs=mat.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(*c,1);bs.inputs['Metallic'].default_value=.2;bs.inputs['Roughness'].default_value=.6;m.materials.append(mat);return o
def box(name,parent,x,y,z):
 verts=[(a*x,(b-0.5)*y,c*z) for c in (0,1) for b in (0,1) for a in (0,1)]
 return mesh(name,parent,verts,[(0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)],(.2,.4,.7))
def tri(name,parent):
 x,y,z=[r.uniform(.2,1.3) for _ in range(3)]
 return mesh(name,parent,[(0,0,0),(x,0,0),(.13,y,0),(.05,.09,z)],[(0,2,1),(0,1,3),(1,2,3),(2,0,3)],(.7,.22,.12))
if case=='FX01':
 for name,pos in [('A',(0,0,0)),('B',(3,0,0))]:
  root=put('FX01-'+name,t=pos);h=put('FX01-'+name+'-hinge',root,rot=(0,0,0 if name=='A' else math.pi/2));box('FX01-'+name+'-leaf',h,.95,.04,2.05);put('FX01-'+name+'-latch',h,t=(.95,0,1))
else:
 root=put(case+'-root',t=(.17,-.43,.7),rot=(.2,-.1,.3),s=(-1.2,.8,1.3),intent=True)
 c=put(case+'-child',root,t=(.2,.4,.1),rot=(.1,.4,-.2),s=(.7,1.1,1.3));tri(case+'-single',c)
 d=put(case+'-double',c,t=(-.2,.18,.13),rot=(.07,.1,.2),s=(.8,-1.1,.9),intent=True);tri(case+'-doublemesh',d)
 if case=='H': tri(case+'-heldout-extra',root)
bpy.context.view_layer.update()
C=[[1,0,0],[0,0,1],[0,-1,0]]
truth={"case":case,"unit":"m","nodes":{}}
for o in sc.objects:
 row={"parent":o.parent.name if o.parent else None,"world":[list(v) for v in o.matrix_world],"local":[list(v) for v in o.matrix_local],"mirrorIntent":o['mirrorIntent']}
 if o.type=='MESH':
  m=o.data;m.calc_loop_triangles();row['triangles']=[{"xyz":[list(m.vertices[i].co) for i in t.vertices],"normal":list(t.normal)} for t in m.loop_triangles]
  bs=m.materials[0].node_tree.nodes.get('Principled BSDF');row['material']={"name":m.materials[0].name,"baseColorFactor":list(bs.inputs['Base Color'].default_value),"metallicFactor":bs.inputs['Metallic'].default_value,"roughnessFactor":bs.inputs['Roughness'].default_value}
 truth['nodes'][o.name]=row
(out/'source-truth.json').write_text(json.dumps(truth,indent=2))
bpy.ops.wm.save_as_mainfile(filepath=str((out/'asset.blend').resolve()))
for ext,fmt in [('glb','GLB'),('gltf','GLTF_SEPARATE')]:
 bpy.ops.export_scene.gltf(filepath=str((out/('asset.'+ext)).resolve()),export_format=fmt,export_extras=True,export_yup=True,export_animations=False,export_normals=True)
