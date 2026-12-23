import bpy,json,hashlib
from pathlib import Path
P=Path(__file__).parent;F=P/'fixtures'
def inspect(label):
  mesh=[o for o in bpy.context.scene.objects if o.type=='MESH' and not any(c.name=='glTF_not_exported' for c in o.users_collection)]
  helper=[o.name for o in bpy.data.objects if o.type=='MESH' and o not in mesh]
  rigs=[o for o in bpy.data.objects if o.type=='ARMATURE']
  return {'label':label,'mesh_count':len(mesh),'import_helper_meshes':helper,'bones':sorted(b.name for o in rigs for b in o.data.bones),'shape_keys':sorted(k.name for o in mesh if o.data.shape_keys for k in o.data.shape_keys.key_blocks),'actions':sorted(a.name for a in bpy.data.actions),'image_count':len([i for i in bpy.data.images if i.type=='IMAGE' and i.size[0]>0]),'rigged_mesh':any(any(m.type=='ARMATURE' for m in o.modifiers) for o in mesh)}
r=inspect('reopened Blender .blend')
assert r['mesh_count']==1 and len(r['bones'])==2 and 'WidenTop' in r['shape_keys'] and r['actions'] and r['image_count'] and r['rigged_mesh']
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(F/'combined.glb'))
s=inspect('reimported combined GLB')
print('REIMPORT',s,flush=True)

assert s['mesh_count']==1 and len(s['bones'])==2 and 'WidenTop' in s['shape_keys'] and s['actions'] and s['image_count'] and s['rigged_mesh']
(P/'reopen-result.json').write_text(json.dumps({'scope':'source reopening and GLB reimport in Blender only, not native engine','blend_sha256':hashlib.sha256((F/'combined.blend').read_bytes()).hexdigest(),'glb_sha256':hashlib.sha256((F/'combined.glb').read_bytes()).hexdigest(),'source':r,'import':s},indent=2)+'\n')
print(r,s)
