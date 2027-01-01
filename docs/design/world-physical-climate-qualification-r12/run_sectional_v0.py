import json,numpy as np
from sectional_v0 import simulate,F
rows=[];arr={}
# Baseline 8 fixtures at independently varied physical and size resolutions.
jobs=[(c,n,B,dt,0,True,False,'gamma',True) for c in F['cases'] for n,B,dt in [(40,32,5),(80,48,2.5),(80,64,2.5),(160,48,2.5),(80,48,1.25)]]
# Matched toggles: no collision, no riming, no breakup; initial spectrum and diffusion switch.
jobs += [(c,80,48,2.5,mode,br,ib,shape,diff) for c in ['warm_cloud','mixed_seeded','cold_snow','warm_nose_snow'] for mode,br,ib,shape,diff in [(3,False,False,'gamma',True),(1,True,False,'gamma',True),(0,False,False,'gamma',True),(0,True,True,'gamma',True),(0,True,False,'mono',True),(0,True,False,'gamma',False)]]
for j,job in enumerate(jobs):
 r,pr,h,g,m,D,N,ov=simulate(*job);k=f'case-{j:03}';r['key']=k;rows.append(r)
 # Record number spectrum at 0,5,15,30 min and final + all minute integrated ledgers.
 ii=sorted(set([0,min(5,len(pr)-1),min(15,len(pr)-1),len(pr)-1]))
 arr[k+'-prof']=pr[ii];arr[k+'-profile_indices']=np.array(ii);arr[k+'-hist']=h;arr[k+'-ground']=g;arr[k+'-mass']=m;arr[k+'-diam']=D;arr[k+'-overflow']=ov
 print(k,r['case'],r['n'],r['B'],r['dtcap'],r['mode'],r['completed'],r['ground_total'],r['water_relative'],r['energy_relative'],r['number_relative'],r['overflow_kg'],flush=True)
 json.dump(rows,open('sectional-results.json','w'),indent=2);np.savez_compressed('sectional-profiles.npz',**arr)
