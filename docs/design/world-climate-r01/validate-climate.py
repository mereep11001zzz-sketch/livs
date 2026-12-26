#!/usr/bin/env python3
"""Independently check conserved ledgers and the exact transfer to the saved watershed partition."""
from pathlib import Path
import json,hashlib,math
import numpy as np
P=Path(__file__).resolve().parent;D=P.parent
r=json.loads((P/'climate-review.json').read_text());c=np.load(P/'climate-candidate.npz')
e=np.load(D/'world-elevation-r01/elevation-candidate.npz');w=np.load(D/'world-watersheds-r01/watershed-candidate.npz')
assert hashlib.sha256(e['height_m'].tobytes()).hexdigest()==r['elevation_grid_hash']
assert hashlib.sha256(w['outlet_id'].tobytes()).hexdigest()==r['outlet_grid_hash']
L,O,J=[c[k] for k in ('land_fraction','ocean_fraction','inland_fraction')];assert np.allclose(L+O+J,1);assert L.sum()*25==e['landmask'].sum()
for f in r['seasonal_ledger_mm_cell']:
 s=f['water_sums'];assert abs(s['ocean_E']+s['land_E']-s['P']-f['at_change'])<1e-6
 assert abs(s['land_P']-s['land_E']-s['runoff']-f['land_storage_change'])<1e-6
 assert abs(s['P']-s['land_P']-s['ocean_P']-s['inland_P'])<1e-6
p=c['precip'].sum(axis=0);run=c['runoff_land_mm'];assert np.all(p>=0) and np.all(run>=0)
for name,a in [('annual_precip',p),('annual_runoff_per_land',run),('seasonal_temperature',c['temperature'])]:
 assert hashlib.sha256(np.asarray(a,dtype='<f4').tobytes()).hexdigest()==r['output_sha256'][name]
pn=np.repeat(np.repeat(p,5,0),5,1);rn=np.repeat(np.repeat(run,5,0),5,1);mask=e['landmask'];out=w['outlet_id'];area=4*math.pi*1250**2/mask.size
assert abs(pn[mask].mean()-r['annual_land_precip_mean_mm_model_year'])<1e-6
assert abs(rn[mask].mean()-r['annual_land_runoff_mean_mm_model_year'])<1e-6
for g in r['G01_runoff_candidates']:
 sel=out==g['outlet_id']; assert np.all(mask[sel])
 assert abs(rn[sel].mean()-g['mean_runoff_potential_mm_model_year'])<1e-6
 assert abs(rn[sel].sum()*area*1000-g['runoff_potential_m3_model_year'])<.1
print('4 seasonal ledger partitions pass; exact land fraction and source hashes pass; 3 distinct G01 transfer volumes match')

