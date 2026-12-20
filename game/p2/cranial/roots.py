"""Read actual near/far root positions from the baked guide data in model space."""
from pathlib import Path
import struct,sys,csv,json,hashlib,numpy as np
from mathutils.bvhtree import BVHTree
def blob(f):return f.read(int.from_bytes(f.read(4),'little'))
def meshes(path):
 with path.open('rb') as f:
  blob(f)
  for lod in (0,1):
   pts=np.frombuffer(blob(f),'<f').reshape(-1,3)
   for _ in range(3):blob(f)
   t=np.frombuffer(blob(f),'<i').reshape(-1,3)
   yield BVHTree.FromPolygons(pts.tolist(),t.tolist(),all_triangles=True)
   for j in range(len(json.loads(blob(f)))*2):blob(f)
def keep(j):
 return j<112 or (j<184 and (j-112)%2==1) or (j>=184 and (j-184)%8 in (1,3,4,6))
def test(stage,out):
 with out.open('w',newline='') as fp:
  w=csv.writer(fp)
  w.writerow('guide lod roots max_mm p95_mm sha256'.split())
  for sex in 'MF':
   for lod,tree in enumerate(meshes(stage/(sex+'.bin'))):
    for style in '123':
     tag=sex+style
     data=(stage/(tag+'.bin')).read_bytes()
     p=np.frombuffer(data,'<f').reshape(720*18,3)
     roots=p[720*17:] if lod else p[:720*17:17]
     distances=[tree.find_nearest(v.tolist())[3]*1000. for j,v in enumerate(roots) if not lod or keep(j)]
     assert max(distances)<.001 and len(distances)==(416 if lod else 720)
     w.writerow([tag,lod,len(distances),max(distances),np.percentile(distances,95),hashlib.sha256(data).hexdigest()])
if __name__=='__main__':test(*map(Path,sys.argv[sys.argv.index('--')+1:]))
