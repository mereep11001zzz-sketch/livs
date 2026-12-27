"""Actual Blender mesh BVH check, nonadjacent overlaps and K/L label centers parity in same coordinates."""
import pathlib,json,numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
P=pathlib.Path(__file__).resolve().parent
def tree(v,f):return BVHTree.FromPolygons(v.tolist(),f.tolist(),all_triangles=True,epsilon=0)
# sample 1: cell centers with exact 3D stride2 ("every 2 cells per axis" stable)
sgrid={}
for m in 'KL':
 d=np.load(P.parent/'w137-body'/f'candidate-{m}.npz');lab=d['label_grid'];origin=d['grid_origin_m'];step=float(d['step_m']);idx=np.indices(lab[::2,::2,::2].shape).reshape(3,-1).T*2
 pts=origin+(idx+.5)*step;labs=lab[tuple(idx.T)];names=list(d['material_names']);sgrid[m]=(pts,labs,names,step)
out={}
for m in ['R2','S2','T']:
 file=P/f'candidate-{m}.npz'
 if not file.exists():continue
 d=np.load(file);v=d['exterior_v'];f=d['exterior_f'];t=tree(v,f)
 raw=t.overlap(t);pairs=np.asarray([(i,j) for i,j in raw if i<j],int).reshape(-1,2)
 q=f[pairs[:,0]];r=f[pairs[:,1]];s=(q[:,:,None]!=r[:,None,:]).all(axis=(1,2));pp=pairs[s]
 hits_bbox=(v[f[pp[:,0]]].mean(1).min(0)*1000).tolist()+(v[f[pp[:,0]]].mean(1).max(0)*1000).tolist() if len(pp) else None
 # Ray parity for unchanged K/L material centers. For self-intersecting outer surfaces this is a diagnostic not meaningful volume.
 proj={}
 for k,(pts,labs,names,step) in sgrid.items():
  # prune centers external to bounding box, except 5mm boundary margin; known exterior
  bb=(pts>=v.min(0)-1e-7).all(1)&(pts<=v.max(0)+1e-7).all(1)
  inside=np.zeros(len(pts),bool); direction=Vector((.929,.241,.281)).normalized()
  for ix in np.flatnonzero(bb):
   pt=Vector(pts[ix]);cnt=0
   for j in range(24):
    loc,_,_,_=t.ray_cast(pt,direction,3.)
    if loc is None:break
    cnt+=1;pt=loc+direction*1e-6
   inside[ix]=cnt%2==1
  per={n:{'sample_count':int((labs==j).sum()),'outside_sample_count':int(((labs==j)&~inside).sum())} for j,n in enumerate(names) if j}
  proj[k]={'total_grid_samples':len(pts),'inside_skin_samples':int(inside.sum()),'material_outside_samples':int(((labs>0)&~inside).sum()),'empty_inside_samples':int(((labs==0)&inside).sum()),'sample_cell_equiv_L':8*step**3*1000,'by_material':per,'warning':'center sampling, not exact triangle intersection or volumetric integration; any self-intersected skin parity not robust'}
 out[m]={'nonadjacent_BVH_self_pairs':int(len(pp)),'self_pair_center_bbox_mm':hits_bbox,'projection':proj}
 print(m,len(pp),[(k,x['material_outside_samples'],x['empty_inside_samples']) for k,x in proj.items()],flush=True)
(P/'geometry-check.json').write_text(json.dumps(out,indent=2)+'\n')
