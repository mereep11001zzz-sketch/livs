#!/usr/bin/env python3
"""Independent water, source-mass, retained temperature and 17-region regression checks."""
from pathlib import Path
import json,math
import numpy as np
P=Path(__file__).resolve().parent;D=P.parent
a=np.load(P/'moisture-flux-ledger.npz');f=a['flow'];S=a['start'];E=a['end'];p=a['precip'];eo=a['ocean_evap'];el=a['land_evap']
incoming=np.roll(f[:,0],1,2)+np.roll(f[:,1],-1,2);incoming[:,:-1]+=f[:,2,1:];incoming[:,1:]+=f[:,3,:-1]
res=S+eo+el+incoming-E-p-f.sum(1);assert np.max(np.abs(res))<1e-8
r=json.loads((P/'corridor-review.json').read_text())
for v in r['targets']:
 for j in ['annual','peak']:
    q=v[j];assert abs(q['ocean_last_evap_share']+q['land_last_evap_share']+q['season_initial_storage_share']+q['unresolved_share']-1)<1e-8
b=np.load(D/'world-climate-cause-r01/temperature-snowmix/climate-candidate.npz');c=np.load(P/'adjusted/climate-candidate.npz');assert np.array_equal(b['temperature'],c['temperature'])
L=b['land_fraction'];H,W=L.shape;assert np.array_equal(L,c['land_fraction']) and np.array_equal(b['ocean_fraction'],c['ocean_fraction'])
lat=np.arcsin(1-2*(np.arange(H)+.5)/H);lon=np.radians((np.arange(W)+.5)*360/W-180)
review=json.loads((P/'adjustment-review.json').read_text());base={a['id']:a for a in review['baseline']};cand={a['id']:a for a in review['candidate']}
for data,rows in [(b,base),(c,cand)]:
 for k,v in rows.items():
    lo,la=np.radians(v['lon_lat']);d=1250*np.arccos(np.clip(np.sin(lat[:,None])*math.sin(la)+np.cos(lat[:,None])*math.cos(la)*np.cos(lon[None,:]-lo),-1,1));sel=(d<=v['radius_km'])&(L>=.5)
    ts=[float(np.average(x[sel],weights=L[sel])) for x in data['temperature']];ps=[float(np.average(x[sel],weights=L[sel])) for x in data['precip']]
    assert np.allclose(ts,v['T_seasons_C']) and np.allclose(ps,v['P_seasons_mm'])
    q={'p':sum(ps),'p_min':min(ps),'warm':max(ts),'cold':min(ts),'summer_winter_ratio':ps[1]/max(ps[3],.1)}
    assert {k:bool(lo<=q[k]<=hi) for k,(lo,hi) in v['criteria'].items()}==v['checks']
cr=json.loads((P/'adjusted/climate-review.json').read_text())
for f in cr['seasonal_ledger_mm_cell']:
 s=f['water_sums'];assert abs(s['ocean_E']+s['land_E']-s['P']-f['at_change'])<1e-6
 assert abs(s['land_P']-s['land_E']-s['runoff']-f['land_storage_change'])<1e-6
assert [k for k in base if base[k]['pass'] and not cand[k]['pass']]==review['regressions']
print(json.dumps({'max_cell_flux_residual':float(np.max(np.abs(res))),'source_partition_cases':8,'region_comparisons':34,'thermal_and_coast_unchanged':True,'four_season_water_ledgers':True,'before':review['baseline_count'],'after':review['candidate_count'],'regressions':review['regressions']}))

