import json,numpy as np
from rain_column import simulate
rows=[];hist={};prof={}
for n in [40,80,160]:
 for case in ['cloud_dry','cloud_humid','rain_dry','rain_humid']:
  for scheme in ['donor','TVD']:
   a,h,p=simulate(n,case,2.5,sed_scheme=scheme);rows.append(a);key=f'{case}-{n}-{scheme}';hist[key]=h;prof[key]=p
   print(key,a['ground_rain_kgm2'],a['rain_evap'],a['water_relmax'],a['energy_relmax'],flush=True)
out={'rows':rows,'all_conservation':all(a['water_relmax']<1e-10 and a['energy_relmax']<1e-10 and a['min_mass']>=-1e-10 and a['max_cfl']<=.450000001 for a in rows)}
json.dump(out,open('tvd-rain-results.json','w'),indent=2);np.savez_compressed('tvd-rain-history.npz',**hist);np.savez_compressed('tvd-rain-profiles.npz',**prof)
print('cases',len(rows),'all conservation',out['all_conservation'])
