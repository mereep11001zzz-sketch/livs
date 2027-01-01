import json,numpy as np
from rain_column_r09_donor import *
rows=[];hist={};profiles={}
for n in [20,40,80]:
 for dt in [10.,5.,2.5]:
  for case in ['cloud_dry','cloud_humid','rain_dry','rain_humid','clear','supersat']:
   a,h,p=simulate(n,case,dt);tag=f'{case}-{n}-{dt:g}';rows.append(a);hist[tag]=h;profiles[tag]=p
   print(tag,a['ground_rain_kgm2'],a['rain_evap'],a['water_relmax'],a['energy_relmax'],flush=True)
# Matched negative: no fall cannot reach ground; no evaporation distinguishes sink.
for case,flag in [('rain_dry','no_evap'),('rain_dry','no_sed'),('cloud_humid','no_sed')]:
 a,h,p=simulate(40,case,5.,disable_evap=flag=='no_evap',disable_sed=flag=='no_sed');tag=case+'-'+flag;rows.append(a);hist[tag]=h;profiles[tag]=p
# Exact constant terminal-speed translation of a top-hat independent of variable Kessler.
# Conservative upwind diagnostic with matched exact finite-volume cell averages.
for n in [40,80,160,320]:
 dz=2400/n;edges=np.arange(n+1)*dz;v=4.;dt=.4*dz/v;dur=240.;steps=int(np.ceil(dur/dt));dt=dur/steps
 init=np.maximum(0,np.minimum(edges[1:],1880)-np.maximum(edges[:-1],1480));r=init.copy();ground=0.
 for _ in range(steps):
  out=v*dt/dz*r;r-=out;r[:-1]+=out[1:];ground+=out[0]
 exact=np.maximum(0,np.minimum(edges[1:],1880-v*dur)-np.maximum(edges[:-1],1480-v*dur));err=float(np.sum(abs(r-exact))/init.sum())
 rows.append({'category':'constant_velocity','n':n,'steps':steps,'mass_error':float(abs(r.sum()+ground-init.sum())),'L1_relative':err,'ground':float(ground),'expected_ground':float(max(0,min(400,v*dur-1480)))})
np.savez_compressed('rain-history.npz',**hist);np.savez_compressed('rain-profiles.npz',**profiles)
checks={}
for a in rows:
 if a.get('category')=='constant_velocity':checks[f"constant_{a['n']}"]=a['mass_error']<1e-10
 else:
  tag=f"{a['case']}-{a['n']}-{a['dtcap']}-{a['disable_evap']}-{a['disable_sed']}"
  checks[tag]=a['water_relmax']<1e-10 and a['energy_relmax']<1e-10 and a['min_mass']>=-1e-10 and a['max_cfl']<=.450000001 and a['ground_rain_kgm2']>=0.
  if a['case']=='clear' or a['disable_sed']:checks[tag+'_no_ground']=abs(a['ground_rain_kgm2'])<1e-12
for n in [20,40,80]:
 for dt in [10.,5.,2.5]:
  for cloud in ['cloud','rain']:
   dry=next(a for a in rows if a.get('case')==cloud+'_dry' and a['n']==n and a['dtcap']==dt and not a['disable_evap'] and not a['disable_sed'])
   humid=next(a for a in rows if a.get('case')==cloud+'_humid' and a['n']==n and a['dtcap']==dt and not a['disable_evap'] and not a['disable_sed'])
   checks[f'dry_evap_{cloud}_{n}_{dt}']=dry['rain_evap']>humid['rain_evap']
out={'rows':rows,'checks':{k:bool(v) for k,v in checks.items()},'passed':sum(bool(v) for v in checks.values()),'failed':[k for k,v in checks.items() if not v]}
open('rain-results.json','w').write(json.dumps(out,indent=2)+'\n');print('rows',len(rows),'checks',out['passed'],'failed',out['failed'])
