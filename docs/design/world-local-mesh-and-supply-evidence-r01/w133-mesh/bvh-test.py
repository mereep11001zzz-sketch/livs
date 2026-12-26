"""Run Blender 4.3.2 background numpy/mathutils BVH. Candidate vs M, zero claim outside tested surfaces."""
import numpy as np, pathlib, json
from mathutils.bvhtree import BVHTree
from mathutils import Vector
P=pathlib.Path(__file__).resolve().parent
s=np.load(P.parent/'w132-body/parallel/field-local.npz')
f=s['pelvis_3_f'];v=s['pelvis_3_v'];cap=s['pelvis_3_cap']
def tree(v,f):return BVHTree.FromPolygons(v.tolist(),f.tolist(),all_triangles=True,epsilon=0)
def selfpairs(t,f,v):
 # Exclude shared vertices and exact coincident coordinate endpoints; BVH candidate overlap count
 p=t.overlap(t);a=np.asarray([(i,j) for i,j in p if i<j],int)
 if len(a)==0:return 0
 q=f[a[:,0]];r=f[a[:,1]]
 noadj=(q[:,:,None]!=r[:,None,:]).all(axis=(1,2))
 a=a[noadj]
 if not len(a):return 0
 # source sometimes duplicated seam vertex coords, do not misclassify exact adjacency
 q=v[f[a[:,0]]];r=v[f[a[:,1]]];adj=(np.linalg.norm(q[:,:,None,:]-r[:,None,:,:],axis=-1)<1e-10).any(axis=(1,2))
 return int(np.count_nonzero(~adj))
inner=s['pelvis_2_v'];innerf=s['pelvis_2_f']
itree=tree(inner,innerf)
other={}
for p in s['parts']:
 if p=='pelvis':continue
 other[p]=(s[f'{p}_3_v'],s[f'{p}_3_f'])
otrees={p:tree(a,b) for p,(a,b) in other.items()}
def sideoverlap(aa,bb,af,bf,at,bt):
 pairs=at.overlap(bt)
 if not pairs:return dict(hits=0,unshared_hits=0)
 pair=np.array(pairs)
 va=aa[af[pair[:,0]]];vb=bb[bf[pair[:,1]]]
 # reject shared geometric point only; any retained pair is suspicious not definitive
 shared=(np.linalg.norm(va[:,:,None,:]-vb[:,None,:,:],axis=-1)<1e-8).any(axis=(1,2))
 return dict(hits=len(pair),unshared_hits=int(np.count_nonzero(~shared)))
def verify(x):
 t=tree(x,f);closed=tree(x,np.vstack([f,cap]))
 ss=selfpairs(t,f,x)
 a=sideoverlap(x,inner,f,innerf,t,itree)
 b={p:sideoverlap(x,q,f,g,t,otrees[p]) for p,(q,g) in other.items()}
 # sample every 13th inner vertex excluding ports to evaluate ray parity. 2 directions, epsilon step.
 iv=inner[(inner[:,2]>.95001)&(inner[:,2]<1.07999)][::13]
 misses=0
 for pt in iv:
  for d in [Vector((1,.169,.011)).normalized(),Vector((-.217,1,.009)).normalized()]:
   p=Vector(pt);cnt=0
   for k in range(64):
    hit,_,_,_=closed.ray_cast(p,d,10)
    if hit is None:break
    cnt+=1;p=hit+d*1e-6
   if cnt%2!=1:misses+=1
 # Degeneracy and local normal flip relative M (not claim global)
 q=x[f];area=np.linalg.norm(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]),axis=1)
 return dict(self_unshared_hits=ss,outer_inner_overlap=a,other_outer_overlap=b,inside_sample_rays=len(iv)*2,inside_parity_misses=misses,min_double_area_m2=float(area.min()),degenerate_faces=int((area<1e-13).sum()))
r={'M':verify(v)}
for mode in 'ABC':r[mode]=verify(np.load(P/f'candidate-{mode}.npz')['pelvis_3_v'])
(P/'bvh-results.json').write_text(json.dumps(r,indent=2)+'\n')
print(r)
