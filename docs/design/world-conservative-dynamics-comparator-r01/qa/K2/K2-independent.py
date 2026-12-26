#!/usr/bin/env python3
"""K raw, exact patch, plateau/coastal guards and declared anchor independent audit."""
from pathlib import Path
import hashlib,json,numpy as np
from scipy.ndimage import maximum_filter
from scipy.spatial import cKDTree
P=Path('/tmp/livs-w117-terrain-k2');W=Path('/tmp/livs-w117-terrain-k2-work');O=Path(__file__).parent;H,Wd=1500,3000
D=np.fromfile('/tmp/livs-w111-terrain-work/D-height_m.bin','<i2').reshape(H,Wd);F=np.fromfile('/tmp/livs-w116-terrain-work/F.bin','<i2').reshape(H,Wd);K=np.fromfile(W/'K.bin','<i2').reshape(H,Wd)
def sha(x):return hashlib.sha256(Path(x).read_bytes()).hexdigest()
def hasharr(x):return hashlib.sha256(np.ascontiguousarray(x).tobytes()).hexdigest()
t=np.load('/tmp/livs-w110-shared/combined-land-topology.npz');land=t['landmask'];sea=t['largest_ocean_4near'];assert np.array_equal(K[~land],D[~land])
assert hasharr(K)=='02a00db1c28aa8f58ce86fe07560fb51f0918f7edd3a21cd5528821abd7fe911'
patch={}
for k,u in [('D',D),('F',F)]:
 fn=P/f'K-from-{k}-height-patch.npz'
 if fn.exists():
  v=np.load(fn);ids=v['cell_id'];x=u.copy();x.ravel()[ids]=v['height_m'];assert np.array_equal(x,K) and np.array_equal(ids,np.flatnonzero(u!=K));patch[k]={'cells':len(ids),'SHA256':sha(fn),'full_replay_exact':True}
 else:patch[k]={'status':'not yet materialized; actual K2 raw SHA checked'}
fn=P/'K2-from-K1-height-patch.npz'
if fn.exists():
 v=np.load(fn);base=np.fromfile('/tmp/livs-w117-terrain-work/K.bin','<i2').reshape(H,Wd);ids=v['cell_id'];rr=base.copy();rr.ravel()[ids]=v['height_m'];assert np.array_equal(rr,K) and np.array_equal(ids,np.flatnonzero(base!=K));patch['K1']={'cells':len(ids),'SHA256':sha(fn),'full_replay_exact':True}
lat=np.degrees(np.arcsin(1-2*(np.arange(H)+.5)/H));lon=(np.arange(Wd)+.5)*360/Wd-180
core=land&(D>=3000)&(lat[:,None]>=20)&(lat[:,None]<=45)&(lon[None,:]>=55)&(lon[None,:]<=110)
core0=np.fromfile(W/'core.bin','u1').astype(bool).reshape(H,Wd);assert np.array_equal(core,core0)
def xyz(r,c):
 lo=(c+.5)*2*np.pi/Wd-np.pi;la=np.arcsin(1-2*(r+.5)/H);return np.stack([np.cos(la)*np.cos(lo),np.cos(la)*np.sin(lo),np.sin(la)],axis=-1)
ee=sea&maximum_filter(land,size=3,mode=('nearest','wrap'));y,x=np.where(ee);tree=cKDTree(xyz(y,x));mask=land&(D<=300);y,x=np.where(mask);dist=2500*np.arcsin(np.clip(tree.query(xyz(y,x))[0]/2,0,1));coast=np.zeros_like(land);coast[y,x]=dist<=20
coast0=np.fromfile(W/'coastguard.bin','u1').astype(bool).reshape(H,Wd);assert np.array_equal(coast,coast0) and coast.sum()==234921
anchor=np.fromfile(W/'anchor.bin','u1').astype(bool).reshape(H,Wd);A=np.load('/tmp/livs-w116-terrain/protected-anchor-manifest.npz');polar=np.unpackbits(A['polar_mask_packed'])[:D.size].astype(bool).reshape(D.shape)
# Original producer default packbits. Check actual full binary anchor.
assert all(np.all(anchor.ravel()[A[k]]) for k in ['hub_cell_id','L_cell_id','D_cell_id','peak_cell_id']) and np.all(anchor[polar])
bound0=np.fromfile(W/'lower.bin','<i2').reshape(H,Wd);bound1=np.fromfile(W/'upper.bin','<i2').reshape(H,Wd)
lo=np.full(D.shape,1,np.int16);hi=np.full(D.shape,8500,np.int16);lo[core]=np.maximum(D[core]-100,3000);lo[core&(D>=4500)]=np.maximum(lo[core&(D>=4500)],4500);lo[core&(D>=6000)]=np.maximum(lo[core&(D>=6000)],6000);plain=land&(D<=300)&(lat[:,None]>=10)&(lat[:,None]<=30)&(lon[None,:]>=55)&(lon[None,:]<=110);assert np.array_equal(plain,np.fromfile(W/'plain.bin','u1').astype(bool).reshape(H,Wd));hi[plain]=300;hi[coast]=300;lo[anchor]=D[anchor];hi[anchor]=D[anchor];assert np.array_equal(lo,bound0) and np.array_equal(hi,bound1)
rv=np.load('/tmp/livs-w117-road-constraints.npz');q=np.load('/tmp/livs-w117-ecology/frozen-land-corridor-edges.npz');assert np.array_equal(rv['a'],q['cell_a']) and np.array_equal(rv['b'],q['cell_b']) and np.array_equal(rv['cap'],q['max_delta_m'])
def terrain(x):
 return {'global_land_height_ge_3000_4500_5000_6000':[int(np.sum(x[land]>=v)) for v in [3000,4500,5000,6000]],'plateau_core_height_ge_4500_5000_6000':[int(np.sum(x[core]>=v)) for v in [4500,5000,6000]],'plateau_core_q05_q50_q95_m':np.percentile(x[core],[5,50,95]).tolist(),'plateau_core_delta_vs_D_min_max_m':[int((x[core].astype(int)-D[core]).min()),int((x[core].astype(int)-D[core]).max())],'plain_le300':int(np.sum(x[plain]<=300)),'plain_elev_quantiles_m':np.percentile(x[plain],[5,50,95]).tolist(),'core_below_3000_class':int(np.sum(x[core]<3000)),'core_below_4500_class':int(np.sum(x[core&(D>=4500)]<4500)),'core_below_6000_class':int(np.sum(x[core&(D>=6000)]<6000)),'core_below_D_minus100':int(np.sum(x[core].astype(int)<D[core].astype(int)-100)),'coastal_guard_le300':int(np.sum(x[coast]<=300)),'coastal_guard_fraction_over300':float(np.mean(x[coast]>300)),'coastal_guard_elev_q05_q50_q95_m':np.percentile(x[coast],[5,50,95]).tolist(),'water_changed':int(np.count_nonzero(x[~land]!=D[~land])),'all_anchor_changed':int(np.count_nonzero(x[anchor]!=D[anchor])),'boundary_violation_land':int(np.count_nonzero((x[land]<lo[land])|(x[land]>hi[land])))}
out={'K_SHA256':hasharr(K),'patch':patch,'fixed_core_cells':int(core.sum()),'fixed_southern_plain_cells':int(plain.sum()),'fixed_coastal_guard_cells':int(coast.sum()),'anchor_count':int(anchor.sum()),'declared_polar_count':int(polar.sum()),'core_and_coast_mask_exact_reconstruction':True,'anchor_manifest_and_bounds_reconstructed_exact':True,'road_constraint_array_matches_frozen':True,'terrain':{k:terrain(z) for k,z in [('D',D),('F',F),('K',K)]},'scope':'Fixed hard constraints are verified against original D and original route edges, not climate targets, road construction or final terrain adoption. Global elevation thresholds and site roles separate.'}
(O/'K2-guard-audit.json').write_text(json.dumps(out,indent=2)+'\n');print(out)
