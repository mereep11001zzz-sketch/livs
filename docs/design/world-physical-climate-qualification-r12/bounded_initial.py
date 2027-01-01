"""Additional R12 diagnosis after initial unbounded-spectrum overflow.
Only snow/rain starting diameter distribution changes, same q and target
N; independent baseline failures retained. Candidate bounded support,
not fitted to WRF and not canonical R10 original fixture."""
import numpy as np,json,concurrent.futures,multiprocessing,os
from sectional import setup,seed,fixture,simulate
jobs=[(c,n,B,dt,0,True,False,'bounded',True) for c in ['cold_snow','warm_nose_snow','dry_snow'] for n,B,dt in [(80,48,2.5),(80,64,2.5),(160,48,2.5)]]
def task(j):
 a,p,h,g,m,D,N,ov=simulate(*jobs[j]);key=f'bounded-{j:02}';a['key']=key;ii=sorted(set([0,min(5,len(p)-1),min(15,len(p)-1),len(p)-1]))
 return a,{key+'-prof':p[ii],key+'-profile_indices':np.array(ii),key+'-hist':h,key+'-ground':g,key+'-mass':m,key+'-diam':D,key+'-overflow':ov}
if __name__=='__main__':
 controls=[]
 for c in ['cold_snow','warm_nose_snow','dry_snow']:
  for n,B in [(40,32),(80,48),(80,64),(160,48)]:
   f=fixture(n,c);m,D,V=setup(B);A,O=seed(f,m,D,'gamma');X,Y=seed(f,m,D,'bounded')
   a=(A*m).sum()+O[:,:,0].sum();b=(X*m).sum()+Y[:,:,0].sum()
   controls.append(dict(case=c,n=n,B=B,unbounded_mass=a,bounded_mass=b,unbounded_N=A.sum()+O[:,:,1].sum(),bounded_N=X.sum()+Y[:,:,1].sum(),unbounded_initial_overflow=O[:,:,0].sum(),bounded_initial_overflow=Y[:,:,0].sum(),relative_mass_difference=abs(a-b)/a,relative_number_difference=abs((A.sum()+O[:,:,1].sum())-(X.sum()+Y[:,:,1].sum()))/max(A.sum()+O[:,:,1].sum(),1)))
 json.dump(controls,open('bounded-init-controls.json','w'),indent=2)
 print('initial controls',len(controls),'max mass diff',max(x['relative_mass_difference'] for x in controls),'max number diff',max(x['relative_number_difference'] for x in controls),flush=True)
 simulate('clear',1,8,1800.)
 rows=[];arr={}
 with concurrent.futures.ProcessPoolExecutor(max_workers=3,mp_context=multiprocessing.get_context('fork')) as ex:
  fs={ex.submit(task,j):j for j in range(len(jobs))}
  for f in concurrent.futures.as_completed(fs):
   try:r,a=f.result()
   except Exception as e:print('exception',fs[f],repr(e),flush=True);continue
   rows.append(r);arr.update(a);rows.sort(key=lambda x:x['key']);print(r,flush=True)
   np.savez_compressed('bounded-tmp.npz',**arr);os.replace('bounded-tmp.npz','bounded-profiles.npz')
   json.dump(rows,open('bounded-results.json','w'),indent=2)
