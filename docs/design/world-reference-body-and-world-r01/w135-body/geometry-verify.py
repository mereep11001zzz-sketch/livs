"""Actual polygon checks with Blender BVH, not only signed field proxy."""
import numpy as np,json,pathlib
from mathutils.bvhtree import BVHTree
from mathutils import Vector
P=pathlib.Path(__file__).resolve().parent
s=np.load(P.parent/'w132-body/parallel/field-local.npz')
out={}
def tree(v,f):return BVHTree.FromPolygons(v.tolist(),f.tolist(),all_triangles=True,epsilon=0)
for label in ['F','G']:
 d=np.load(P/f'candidate-{label}.npz');v=d['exterior_v'];f=d['exterior_f'];t=tree(v,f)
 # actual candidate triangles with inner source surfaces, and every 7th inner vertex parity
 inner={}
 for p in ['waist','pelvis','thigh.R','thigh.L']:
  for j in range(3):
   a=s[f'{p}_{j}_v'];b=s[f'{p}_{j}_f'];tt=tree(a,b)
   hits=t.overlap(tt);q=a[(a[:,2]>.521)&(a[:,2]<1.259)][::7];outcount=0
   for pt in q:
    vv=Vector(pt);direction=Vector((.934,.215,.287)).normalized();count=0
    for k in range(20):
     loc,_,_,_=t.ray_cast(vv,direction,3.)
     if loc is None:break
     count+=1;vv=loc+direction*1e-6
    outcount+=count%2==0
   inner[f'{p}:{j}']={'triangle_overlap_pairs':len(hits),'sample_rays':len(q),'outside_parity':outcount}
 raw=t.overlap(t); pairs=np.asarray([(i,j) for i,j in raw if i<j],int).reshape(-1,2)
 q=f[pairs[:,0]];r=f[pairs[:,1]]; unshared=(q[:,:,None]!=r[:,None,:]).all(axis=(1,2)).sum()
 out[label]={'nonadjacent_self_BVH_pairs':int(unshared),'inner_surface_actual':inner}
 print(label,out[label])
(P/'geometry-verify.json').write_text(json.dumps(out,indent=2)+'\n')
