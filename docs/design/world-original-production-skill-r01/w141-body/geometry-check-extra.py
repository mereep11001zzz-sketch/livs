"""Actual Blender BVH self-overlap and single-coordinate label occupancy vs smooth skin sampling."""
import pathlib,json,numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
P=pathlib.Path(__file__).resolve().parent
out={}
for m in ['A2','C']:
 d=np.load(P/f'candidate-{m}.npz');v=d['exterior_v'];f=d['exterior_f'];t=BVHTree.FromPolygons(v.tolist(),f.tolist(),all_triangles=True,epsilon=0)
 raw=t.overlap(t);pairs=np.asarray([(i,j) for i,j in raw if i<j],int).reshape(-1,2);q=f[pairs[:,0]];r=f[pairs[:,1]];sel=(q[:,:,None]!=r[:,None,:]).all(axis=(1,2));pp=pairs[sel]
 lab=d['label_grid'];org=d['grid_origin_m'];step=float(d['step_m']);idx=np.indices(lab[::2,::2,::2].shape).reshape(3,-1).T*2;pts=org+(idx+.5)*step;labels=lab[tuple(idx.T)];bb=(pts>=v.min(0)-1e-6).all(1)&(pts<=v.max(0)+1e-6).all(1);inside=np.zeros(len(pts),bool)
 direction=Vector((.929,.241,.281)).normalized()
 for i in np.flatnonzero(bb):
  pt=Vector(pts[i]);cnt=0
  for j in range(30):
   loc,_,_,_=t.ray_cast(pt,direction,3.)
   if loc is None:break
   cnt+=1;pt=loc+direction*1e-6
  inside[i]=cnt%2==1
 by={k:int(((labels==i)&~inside).sum()) for i,k in enumerate(d['material_names']) if i}
 out[m]={'nonadjacent_self_BVH_pairs':len(pp),'sample_count':len(pts),'assigned_material_outside_smooth_skin_samples':int(((labels>0)&~inside).sum()),'empty_inside_skin_samples':int(((labels==0)&inside).sum()),'outside_by_material':by,'warning':'grid centers sample; not full shape containment; actual self-intersections invalidate parity reliability'}
 print(m,out[m],flush=True)
(P/'geometry-check-extra.json').write_text(json.dumps(out,indent=2)+'\n')
