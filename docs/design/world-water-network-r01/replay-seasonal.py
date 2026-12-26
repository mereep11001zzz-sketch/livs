#!/usr/bin/env python3
"""Reproduce WORLD58 trial 2 unchanged; retain seasonal water ledger for WORLD59."""
import json,hashlib
from pathlib import Path
import numpy as np
P=Path(__file__).resolve().parent;D=P.parent
B=D/'world-climate-fronts-r01'
s=(B/'test-fronts-balanced.py').read_text()
s=s.replace("folder=P/'balanced'","folder=P/'seasonal-replay'")
needle="exec(compile(s,'WORLD58-fronts','exec'),{'__file__':str(P/'test-fronts.py'),'__name__':'__main__'})"
assert s.count(needle)==1
s=s.replace(needle,"outer={'__file__':str(P/'test-fronts.py'),'__name__':'__main__'}\nexec(compile(s,'WORLD58-fronts','exec'),outer)")
context={'__file__':str(P/'replay-seasonal.py'),'__name__':'__main__'}
exec(compile(s,'WORLD59-exact-replay','exec'),context)
model=context['outer']['outer']['ns']['ns'];results=model['results']
old=np.load(B/'balanced/climate-candidate.npz');new=np.load(P/'seasonal-replay/climate-candidate.npz')
assert all(np.array_equal(old[k],new[k]) for k in old.files)
L=old['land_fraction']
keys=['land_P','land_E','runoff','snowfall','melt']
fields={k:np.stack([f[k] for f in results]) for k in keys}
fields['net_storage']=fields['land_P']-fields['land_E']-fields['runoff']
assert np.allclose(fields['net_storage'].sum((1,2)),[f['land_storage_change'] for f in results],rtol=0,atol=1e-6)
assert np.allclose(fields['runoff'].sum(0)/np.maximum(L,1e-12),old['runoff_land_mm'],rtol=0,atol=1e-9)
assert np.all(fields['runoff']>=0)
# These are mm-cell totals, divided by land fraction for per-land-depth values.
np.savez_compressed(P/'seasonal-water.npz',**fields,land_fraction=L)
audit={'status':'exact prior trial replay; seasonal land water budgets, not routed river flow','same_all_climate_arrays':True,'keys':keys+['net_storage'],'seasonal_hashes':{k:hashlib.sha256(v.astype('<f8').tobytes()).hexdigest() for k,v in fields.items()},'storage_net_mm_cell':[float(v.sum()) for v in fields['net_storage']]}
(P/'seasonal-audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2)+'\n')
print(audit)
