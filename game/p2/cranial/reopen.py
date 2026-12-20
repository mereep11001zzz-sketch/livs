"""Compare edited geometry, topology, keys, binding and pivots after rebuilding.
The .blend container may contain different session or view state.
"""
from pathlib import Path
import bpy,hashlib,numpy as np,sys,json,struct

def extract(src):
 bpy.ops.wm.open_mainfile(filepath=str(src.resolve()))
 data={}
 for s in 'MF':
  rig=bpy.data.objects['Drive.'+s]
  bones=[(b.name,b.parent.name if b.parent else '',b.head_local[:],b.tail_local[:],b.matrix_local.to_3x3().col[0][:]) for b in rig.data.bones]
  digest=lambda value:hashlib.sha256(json.dumps(value,sort_keys=True).encode()).hexdigest()
  data[rig.name]=[len(bones),digest(bones),digest(json.loads(rig['segment_offsets']))]
  for part in ['Skin','Structure','Muscle','Support']:
   obj=bpy.data.objects[part+s]
   mesh=obj.data
   n=len(mesh.vertices)
   hasher=hashlib.sha256()
   v=np.empty(3*n,dtype=np.float32)
   for layer in [mesh.vertices]:
    layer.foreach_get('co',v)
    hasher.update(v.tobytes())
   for key in mesh.shape_keys.key_blocks:
    key.data.foreach_get('co',v)
    hasher.update(key.name.encode()+v.tobytes())
   mesh.calc_loop_triangles()
   faces=np.empty(3*len(mesh.loop_triangles),dtype=np.int32)
   mesh.loop_triangles.foreach_get('vertices',faces)
   hasher.update(faces.tobytes())
   for i,node in enumerate(mesh.vertices):
    for g in node.groups:
     hasher.update(struct.pack('<If',i,g.weight)+obj.vertex_groups[g.group].name.encode())
   if part=='Structure':
    for tag in ['skull','axial']:hasher.update(obj[tag].encode())
   data[obj.name]=[n,len(mesh.shape_keys.key_blocks),hasher.hexdigest()]
 return data

if __name__=='__main__':
 a,b=map(Path,sys.argv[sys.argv.index('--')+1:])
 old=extract(a)
 result=extract(b)
 for k in old:
  print('MATCH' if result[k]==old[k] else 'DIFF',k,*result[k])
 assert old==result
