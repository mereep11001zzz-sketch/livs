"""Owned R05 fixture only. Blender 5.3 CPU headless import/export/reimport; no third-party scripts."""
import bpy,sys,pathlib,json,hashlib,math
from mathutils import Vector
args=sys.argv[sys.argv.index('--')+1:];src=pathlib.Path(args[0]).resolve();out=pathlib.Path(args[1]).resolve();out.mkdir(parents=True,exist_ok=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def snap():
 d={}
 for o in bpy.context.scene.objects:
  if o.type!='MESH':continue
  q=[o.matrix_world@Vector(x) for x in o.bound_box]
  d[o.name]={'bounds':[min(v[k] for v in q) for k in range(3)]+[max(v[k] for v in q) for k in range(3)],'vertices':len(o.data.vertices)}
 return d
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(src)); a=snap()
scene=bpy.context.scene
f=out/'roundtrip.glb'
bpy.ops.export_scene.gltf(filepath=str(f),export_format='GLB')
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(f));b=snap()
common=set(a)&set(b);same_ids=set(a)==set(b)
delta=max((abs(x-y) for n in common for x,y in zip(a[n]['bounds'],b[n]['bounds'])),default=math.inf)
row={'blender_version':bpy.app.version_string,'source':src.name,'source_sha256':sha(src),'roundtrip_sha256':sha(f),'source_meshes':len(a),'roundtrip_meshes':len(b),'ids_preserved':same_ids,'max_bounds_delta_m':delta,'pass':same_ids and len(a)==33 and delta<=.001,'gpu':False,'production_authorization':False}
(out/'probe.json').write_text(json.dumps(row,indent=2)+'\n');print(row)
if not row['pass']:raise RuntimeError('roundtrip check failed')
