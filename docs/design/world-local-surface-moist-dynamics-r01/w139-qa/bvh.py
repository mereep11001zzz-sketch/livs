import numpy as np,json
from pathlib import Path
from mathutils.bvhtree import BVHTree
P=Path(__file__).resolve().parent
D=P.parent/'w139-body';out={}
for n in ['R2','S2','T']:
 z=np.load(D/f'candidate-{n}.npz');v=z['exterior_v'];f=z['exterior_f'];t=BVHTree.FromPolygons(v.tolist(),f.tolist(),all_triangles=True,epsilon=0)
 overlap=[]
 for i,j in t.overlap(t):
  if i>=j:continue
  if set(f[i]).isdisjoint(set(f[j])):overlap.append([i,j])
 out[n]={'pairs':len(overlap),'first':overlap[:10]};print(n,len(overlap),flush=True)
(P/'bvh-result.json').write_text(json.dumps(out,indent=2))
