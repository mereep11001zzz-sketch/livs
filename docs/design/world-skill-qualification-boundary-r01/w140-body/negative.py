"""Source immutability, reduced-risk geometric checks & artificial negative controls."""
import pathlib,json,hashlib,numpy as np
P=pathlib.Path(__file__).resolve().parent
src=P.parent/'w139-body/candidate-T.npz';fixed=P.parent/'w137-body/candidate-L.npz'
T=np.load(src);v=T['exterior_v'];f=T['exterior_f'];checks={}
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
checks['fixed_T_SHA']=sha(src)=='b08a64d79285f5d0d369a940229e4ce1e04c7dae2a554c946a15d5049247b5be'
checks['fixed_L_SHA']=sha(fixed)=='ea3e5a135e14a895b9287cf55b1bc0dd98ad0702a8365fe847d84525f1e31cbd'
def good(q,m,idx):
 outside=np.ones(len(v),bool);outside[idx]=False
 return np.array_equal(q[ outside ],v[outside]) and np.array_equal(q[:,[0,2]],v[:,[0,2]]) and np.array_equal(m,f) and np.isfinite(q).all() and np.all(q[:,1]>=v[:,1]-1e-12)
for m in 'UVW':
 d=np.load(P/f'candidate-{m}.npz');q=d['exterior_v'];idx=d['changed_indices'];checks[m+'_actual_scope']=bool(good(q,d['exterior_f'],idx))
 bad=q.copy();outside=np.setdiff1d(np.arange(len(v)),idx);bad[outside[0],1]+=.001;checks[m+'_outside_move_rejected']=not good(bad,d['exterior_f'],idx)
 bad=q.copy();bad[idx[0],2]+=.001;checks[m+'_height_move_rejected']=not good(bad,d['exterior_f'],idx)
 bad=q.copy();bad[idx[0],1]=v[idx[0],1]-.001;checks[m+'_shrink_rejected']=not good(bad,d['exterior_f'],idx)
 checks[m+'_topology_change_rejected']=not good(q,d['exterior_f'][1:],idx)
g=json.load(open(P/'geometry-check.json'));g.update(json.load(open(P/'geometry-check-W.json')))
checks['support_incompatibility_detected']=all(r['projection']['L']['material_outside_samples']>0 and r['projection']['L']['empty_inside_samples']>0 for r in g.values())
checks['BVH_nonadjacent_zero']=all(r['nonadjacent_BVH_self_pairs']==0 for r in g.values())
assert all(checks.values()),checks
(P/'negative-results.json').write_text(json.dumps(checks,indent=2)+'\n')
