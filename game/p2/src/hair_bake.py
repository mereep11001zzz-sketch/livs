"""Append an independent scalp binding for the simplified skin in Godot space."""
from pathlib import Path
from mathutils.bvhtree import BVHTree
import bpy, numpy as np,sys,struct,json
out=Path(sys.argv[sys.argv.index('--')+1]).resolve()
def surfaces(tag):
 with (out/(tag+'.bin')).open('rb') as f:
  def part():return f.read(struct.unpack('<I',f.read(4))[0])
  part()
  for lod in range(2):
   v=np.frombuffer(part(),'<f').reshape(-1,3)
   part();part();part()
   faces=np.frombuffer(part(),'<i').reshape(-1,3)
   yield BVHTree.FromPolygons(v.tolist(),faces.tolist(),all_triangles=True)
   for _ in json.loads(part()):part();part()
trees={tag:list(surfaces(tag)) for tag in 'MF'}
for o in bpy.context.scene.objects:
 data=o.data;name=o.name
 assert len(data.splines)==len(data['root_face'])==720
 arr=np.array([[p.co[:3] for p in s.points] for s in data.splines],dtype='<f')
 assert arr.shape==(720,17,3)
 arr=arr[:,:,[0,2,1]];arr[:,:,2]*=-1
 near,far=trees[name[0]]
 attachment=arr[:,0].copy()
 low=attachment.copy()
 for k,p in enumerate(attachment.tolist()):
  hit,_,_,gap=near.find_nearest(p)
  assert gap<.001,(name,k,gap)
  arr[k,0]=hit
  low[k]=far.find_nearest(p)[0]
 with (out/(name+'.bin')).open('wb') as file:
  file.write(arr.tobytes())
  file.write(low.tobytes())
 print(name,arr.shape,data['surface'])
