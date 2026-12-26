#!/usr/bin/env python3
"""Re-run the chosen WORLD56 candidate with conservation-neutral directional flux instrumentation."""
from pathlib import Path
import sys,json,hashlib
import numpy as np
P=Path(__file__).resolve().parent;D=P.parent
source=(D/'world-climate-cause-r01/run-cause.py').read_text()
marker='src=src.replace(needle,inject+"\\n"+needle)'
assert source.count(marker)==1
extra=r'''
replace("def transfer(q,f):\n    e,w,n,s=q*f","def transfer(q,f):\n    e,w,n,s=q*f\n    if yr==2:\n        diagflux[j,0]+=e;diagflux[j,1]+=w;diagflux[j,2]+=n;diagflux[j,3]+=s")
replace("for yr in range(3):","diagflux=np.zeros((4,4,*L.shape),dtype=np.float64);diagstart=np.zeros((4,*L.shape));diagend=np.zeros_like(diagstart)\nfor yr in range(3):")
replace("        ini_at=float(vapor.sum());ini_ls=float((soil+snow).sum())","        ini_at=float(vapor.sum());ini_ls=float((soil+snow).sum())\n        if yr==2:diagstart[j]=vapor")
replace("        if yr==2:results.append","        if yr==2:diagend[j]=vapor\n        if yr==2:results.append")
'''
source=source.replace(marker,"inject += "+repr(extra)+"\n"+marker)
sys.argv=[str(P/'trace-moisture.py'),'temperature,snowmix']
outer={'__file__':str(P/'trace-wrapper.py'),'__name__':'__main__'}
exec(compile(source,'instrumented-WORLD56','exec'),outer)
inner=outer['ns']['ns'];res=inner['results'];f=inner['diagflux'];start=inner['diagstart'];end=inner['diagend']
e=np.stack([a['ocean_E'] for a in res]);l=np.stack([a['land_E'] for a in res]);p=np.stack([a['P'] for a in res])
# Each seasonal cell ledger must close, not merely global total.
incoming=np.zeros_like(start);incoming+=np.roll(f[:,0],1,2)+np.roll(f[:,1],-1,2);incoming[:,:-1]+=f[:,2,1:];incoming[:,1:]+=f[:,3,:-1]
err=start+e+l+incoming-end-p-f.sum(axis=1)
assert np.max(np.abs(err))<1e-8, np.max(np.abs(err))
orig=np.load(D/'world-climate-cause-r01/temperature-snowmix/climate-candidate.npz');now=np.load(P/'temperature-snowmix/climate-candidate.npz')
assert np.array_equal(now['temperature'],orig['temperature']) and np.array_equal(now['precip'],orig['precip']) and np.array_equal(now['runoff_land_mm'],orig['runoff_land_mm'])
assert np.array_equal(now['land_fraction'],orig['land_fraction'])
np.savez_compressed(P/'moisture-flux-ledger.npz',flow=f,start=start,end=end,ocean_evap=e,land_evap=l,precip=p,land_fraction=orig['land_fraction'],ocean_fraction=orig['ocean_fraction'],temperature=orig['temperature'])
print(json.dumps({'four_season_cells_max_absolute_residual':float(np.max(np.abs(err))),'instrumented_fields_equal':True}))

