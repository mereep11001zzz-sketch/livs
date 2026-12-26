"""Negative controls demonstrate integrity checks catch deliberately broken synthetic in-memory deltas."""
import pathlib,json,numpy as np
P=pathlib.Path(__file__).resolve().parent
s=np.load(P.parent/'w132-body/parallel/field-local.npz')
v=s['pelvis_3_v']; e=s['exterior_v']; f=np.vstack([s['pelvis_3_f'],s['pelvis_3_cap']])
d=np.load(P/'candidate-D.npz'); ix=d['exterior_changed_indices']; q=d['pelvis_3_v']; qq=d['exterior_changed_v']
fix=np.any(np.isclose(v[:,2,None],[.95,1.015,1.08],atol=1e-9,rtol=0),axis=1)
def volume(v):
 t=v[f];return abs(np.einsum('ni,ni->n',t[:,0],np.cross(t[:,1],t[:,2])).sum()/6)
def fixed_anchor(t):return np.array_equal(v[fix],t[fix])
def valid_sparse(ii,x):
 return len(set(ii))==len(ii) and len(ii)==len(x) and np.all(np.isfinite(x)) and np.all(e[ii,2]>.950000001) and np.all(e[ii,2]<1.079999999) and np.all(abs(e[ii,2]-1.015)>1e-9) and np.array_equal(x[:,2],e[ii,2])
def same_volume(x):return abs(volume(v)-volume(x))<1e-9
cases={}
r=q.copy();r[np.flatnonzero(fix)[0],0]+=.001;cases['anchor_shift_1mm_rejected']=not fixed_anchor(r)
cases['duplicate_sparse_id_rejected']=not valid_sparse(np.append(ix,ix[0]),np.vstack([qq,qq[0]]))
r=qq.copy();r[0,2]+=.001;cases['axial_shift_rejected']=not valid_sparse(ix,r)
r=q.copy();r[:,0]*=1.1;cases['volume_inflation_rejected']=not same_volume(r)
other_idx=np.where(e[:,2]>.109*10)[0][0];cases['nonpelvis_sparse_edit_rejected']=not valid_sparse(np.append(ix,other_idx),np.vstack([qq,e[other_idx]]))
r=qq.copy();r[0,0]=np.nan;cases['nan_rejected']=not valid_sparse(ix,r)
cases['baseline_D_integrity']=fixed_anchor(q) and same_volume(q) and valid_sparse(ix,qq)
assert all(cases.values()),cases
(P/'negative-results.json').write_text(json.dumps(cases,indent=2)+'\n')
