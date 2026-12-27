import pathlib,json,numpy as np
from mathutils.bvhtree import BVHTree
P=pathlib.Path(__file__).resolve().parent
d=np.load(P/'D-skin-preview.npz');v=d['exterior_v'];f=d['exterior_f'];t=BVHTree.FromPolygons(v.tolist(),f.tolist(),all_triangles=True,epsilon=0)
pairs=np.asarray([(i,j) for i,j in t.overlap(t) if i<j],int).reshape(-1,2);a=f[pairs[:,0]];b=f[pairs[:,1]];non=(a[:,:,None]!=b[:,None,:]).all(axis=(1,2));out={'nonadjacent_self_BVH_pairs':int(non.sum())}
(P/'D-preview-check.json').write_text(json.dumps(out)+'\n');print(out)
