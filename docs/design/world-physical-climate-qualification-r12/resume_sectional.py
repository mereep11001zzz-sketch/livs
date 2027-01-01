"""Resume fixed 64 jobs without rerunning saved cases; per-case checkpoint,
CPU workers (not new physical variants). Retains outputs from first sequential batch."""
import json,numpy as np,concurrent.futures,multiprocessing,os
from sectional import simulate,F
jobs=[(c,n,B,dt,0,True,False,'gamma',True) for c in F['cases'] for n,B,dt in [(40,32,5),(80,48,2.5),(80,64,2.5),(160,48,2.5),(80,48,1.25)]]
jobs += [(c,80,48,2.5,mode,br,ib,shape,diff) for c in ['warm_cloud','mixed_seeded','cold_snow','warm_nose_snow'] for mode,br,ib,shape,diff in [(3,False,False,'gamma',True),(1,True,False,'gamma',True),(0,False,False,'gamma',True),(0,True,True,'gamma',True),(0,True,False,'mono',True),(0,True,False,'gamma',False)]]
def run(j):
 r,pr,h,g,m,D,N,ov=simulate(*jobs[j]);k=f'case-{j:03}';r['key']=k
 ii=sorted(set([0,min(5,len(pr)-1),min(15,len(pr)-1),len(pr)-1]))
 a={k+'-prof':pr[ii],k+'-profile_indices':np.array(ii),k+'-hist':h,k+'-ground':g,k+'-mass':m,k+'-diam':D,k+'-overflow':ov}
 return r,a
if __name__=='__main__':
 rows=json.load(open('sectional-results.json'));A=np.load('sectional-profiles.npz');arr={k:A[k] for k in A.files};A.close();done={x['key'] for x in rows}
 assert all(k+'-prof' in arr for k in done)
 print('retained',len(rows),'remaining',len(jobs)-len(rows),flush=True)
 # Prime numba code in a trivial separate warmup (not a physical result).
 simulate('clear',1,8,1800.)
 with concurrent.futures.ProcessPoolExecutor(max_workers=4,mp_context=multiprocessing.get_context('fork')) as ex:
  fs={ex.submit(run,j):j for j in range(len(jobs)) if f'case-{j:03}' not in done}
  for f in concurrent.futures.as_completed(fs):
   j=fs[f]
   try:r,a=f.result()
   except Exception as e:
    print('exception',j,repr(e),flush=True);continue
   rows.append(r);arr.update(a);rows.sort(key=lambda x:x['key'])
   print(r['key'],r['case'],r['n'],r['B'],r['dtcap'],r['mode'],r['completed'],r['ground_total'],r['water_relative'],r['energy_relative'],r['number_relative'],r['overflow_kg'],flush=True)
   # Atomic checkpoint paths (process interrupted during write won't corrupt saved data).
   np.savez_compressed('sectional-tmp.npz',**arr);os.replace('sectional-tmp.npz','sectional-profiles.npz')
   with open('sectional-tmp.json','w') as g:json.dump(rows,g,indent=2)
   os.replace('sectional-tmp.json','sectional-results.json')
