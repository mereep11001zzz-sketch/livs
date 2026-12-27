import numpy as np,json
from pathlib import Path
from mathutils.bvhtree import BVHTree
P=Path(__file__).resolve().parent;D=P.parent/'w141-body';r={}
for f0 in sorted(D.glob('candidate-*.npz')):
 z=np.load(f0);v=z['exterior_v'];f=z['exterior_f'];t=BVHTree.FromPolygons(v.tolist(),f.tolist(),all_triangles=True,epsilon=0);hit=[(i,j) for i,j in t.overlap(t) if i<j and set(f[i]).isdisjoint(f[j])];r[f0.stem]={'pairs':len(hit),'first':hit[:8]};print(f0.stem,len(hit),flush=True)
(P/'bvh-result.json').write_text(json.dumps(r,indent=2))
