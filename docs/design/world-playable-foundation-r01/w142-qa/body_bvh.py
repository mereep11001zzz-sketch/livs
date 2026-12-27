from pathlib import Path
import sys,numpy as np,json
from mathutils.bvhtree import BVHTree
p=Path(sys.argv[-1]);z=np.load(p);v=z['exterior_v'];f=z['exterior_f'];m=BVHTree.FromPolygons(v.tolist(),f.tolist(),all_triangles=True,epsilon=0)
# Blender overlap reports adjacency. Retain distinct no-shared-vertex pair candidates only.
pairs=[(a,b) for a,b in m.overlap(m) if a<b and set(f[a]).isdisjoint(f[b])]
out=dict(vertices=len(v),triangles=len(f),nonadjacent_BVH_pairs=len(pairs),first=pairs[:20])
print(out);p.parent.parent.joinpath('w142-qa/body-bvh.json').write_text(json.dumps(out,indent=2)+'\n')
