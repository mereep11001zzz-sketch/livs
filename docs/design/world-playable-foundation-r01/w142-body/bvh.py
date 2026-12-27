import pathlib,json,numpy as np
from mathutils.bvhtree import BVHTree
P=pathlib.Path(__file__).parent;d=np.load(P/'candidate-E.npz');v=d['exterior_v'];f=d['exterior_f'];tr=BVHTree.FromPolygons(v.tolist(),f.tolist(),all_triangles=True,epsilon=0);pairs=np.asarray([(a,b) for a,b in tr.overlap(tr) if a<b],dtype=np.int32).reshape(-1,2);pp=pairs[(f[pairs[:,0]][:,:,None]!=f[pairs[:,1]][:,None,:]).all((1,2))];(P/'bvh.json').write_text(json.dumps({'nonadjacent_self_BVH_pairs':len(pp)},indent=2)+'\n')
