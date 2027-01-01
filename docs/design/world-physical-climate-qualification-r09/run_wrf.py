"""Run the unmodified pinned WRF Kessler module in a fixed column wrapper.
No WRF dynamical core, surface or radiation simulation."""
import numpy as np,json,subprocess
from rain_column_r09_donor import fixture
rows=[];hist={};prof={}
for n in [20,40,80]:
 for dt in [10.,5.,2.5]:
  for case in ['cloud_dry','cloud_humid','rain_dry','rain_humid','clear','supersat']:
   f=fixture(n,case);inp=np.stack([f['z'],f['T'],f['p'],f['rho'],f['V']/f['md'],f['C']/f['md'],f['R']/f['md']],axis=1)
   text=f'{n} {dt} 1800\n'+'\n'.join(' '.join(f'{q:.17g}' for q in row) for row in inp)+'\n'
   for mode in (['double','single'] if n==40 and dt==5 else ['double']):
    r=subprocess.run(['wrf-build/wrf-kessler-'+mode],input=text,text=True,capture_output=True,check=True,timeout=30)
    h=[];p=[]
    for ln in r.stdout.splitlines():
     a=ln.split()
     if not a:continue
     if a[0]=='H':h.append([float(v) for v in a[1:]])
     if a[0]=='P':p.append([float(v) for v in a[1:]])
    h=np.array(h);p=np.array(p);assert h.shape==(30,7) and p.shape==(n,5)
    name=f'{case}-{n}-{dt:g}-{mode}';hist[name]=h;prof[name]=p
    rows.append({'case':case,'n':n,'dt':dt,'precision':mode,'ground_rain_kgm2':float(h[-1,4]),'final_vapor':float(h[-1,1]),'final_cloud':float(h[-1,2]),'final_rain':float(h[-1,3]),'max_water_error_rel':float(np.max(abs(h[:,6]))),'bottom_T_K':float(h[-1,5]),'min_water_mixing_ratio':float(p[:,1:4].min()),'finite':bool(np.isfinite(h).all() and np.isfinite(p).all())})
    print(name,rows[-1]['ground_rain_kgm2'],rows[-1]['max_water_error_rel'],flush=True)
np.savez_compressed('wrf-history.npz',**hist);np.savez_compressed('wrf-final-profiles.npz',**prof)
out={'source':'WRF v4.7.1 module_mp_kessler.F, unmodified, standalone wrapper; compiled double/standard real precision; no WRF atmosphere/LES','rows':rows}
open('wrf-results.json','w').write(json.dumps(out,indent=2)+'\n');print('WRF runs',len(rows))
