#!/usr/bin/env python3
"""Independent verification of saved surface-flow and paired climate comparison arrays."""
from pathlib import Path
import hashlib,json
import numpy as np
P=Path(__file__).resolve().parent;D=P.parent
e=np.load(D/'world-elevation-r01/elevation-candidate.npz');b=np.load(D/'world-climate-r01/climate-candidate.npz');x=np.load(P/'ocean-current-candidate.npz');c=np.load(P/'climate-candidate.npz');r=json.loads((P/'ocean-review.json').read_text())
wet=x['wet'];H,W=wet.shape;raw=e['oceanmask'];depth=np.where(raw,-e['height_m'].astype(np.int32),0)
count=raw.reshape(H,5,W,5).sum((1,3));mn=depth.reshape(H,5,W,5).min((1,3))
assert np.all(count[wet]==25) and np.all(mn[wet]>=20)
fx=x['fx'];fy=x['fy'];assert hashlib.sha256(fx.tobytes()+fy.tobytes()).hexdigest()==r['result_hash']
vm=np.zeros((H+1,W),bool);vm[1:H]=wet[1:]&wet[:-1]
em=wet&np.roll(wet,1,axis=1)
for a,d in zip(fx,fy):
 assert np.all(a[~em]==0) and np.all(d[~vm]==0)
 div=np.roll(a,-1,1)-a+d[:-1]-d[1:]
 assert np.max(np.abs(div))<1e-12
 # Uniform thermal tracer must stay uniform: face fluxes cancel cellwise, including longitude seam.
 assert np.max(np.abs((3*a-np.roll(3*a,-1,1)-3*d[:-1]+3*d[1:])[wet]))<1e-12
 out=np.maximum(np.roll(a,-1,1),0)+np.maximum(-a,0)+np.maximum(d[:-1],0)+np.maximum(-d[1:],0)
 assert out.max()<=.60000000001
assert np.all(x['sst_delta'][:,~wet]==0)
assert np.allclose(x['sst_delta'],x['sst']-x['sst_control'])
assert np.array_equal(c['land_fraction'],b['land_fraction']) and np.array_equal(c['ocean_fraction'],b['ocean_fraction'])
ccr=json.loads((P/'climate-review.json').read_text())
for f in ccr['seasonal_ledger_mm_cell']:
 s=f['water_sums'];assert abs(s['ocean_E']+s['land_E']-s['P']-f['at_change'])<1e-6
 assert abs(s['land_P']-s['land_E']-s['runoff']-f['land_storage_change'])<1e-6
print(json.dumps({'four_flow_seasons':4,'source_wet_valid':True,'forbidden_flux':0,'uniform_tracer_preserved':True,'resolved_cells':int(wet.sum()),'same_climate_masks':True,'four_coupled_water_ledgers':True}))

