import time,json,concurrent.futures,multiprocessing,pathlib, numpy as np,sys
from moving_column import simulate
jobs=[]
def add(case,dt=2.5,tol=0.,cdt=0.,scheme=5,K=1,cm=0):
 shape='bounded' if case in ('cold_snow','warm_nose_snow','dry_snow') else 'gamma'
 jobs.append(dict(case=case,n=80,B=48,dtcap=dt,mode=1,shape=shape,collision_mode=cm,vapor_mode=5,settle_mode=-1,cohorts=K,temporal_mode=2,collision_scheme=scheme,collision_dt=cdt,adaptive_tol=tol))
# Matched fixed-stage controls with exactly the same Euler cap.
add('mixed_seeded',cdt=.625,scheme=2)
add('mixed_seeded',cdt=.625)
add('mixed_seeded',cdt=.3125)
add('mixed_seeded',cdt=.15625)
# Adaptive with two tolerances plus splitting comparison.
add('mixed_seeded',tol=.005)
add('mixed_seeded',tol=.00125)
add('mixed_seeded',dt=1.25,tol=.00125)
# Physical case cross-checks (not tuning)
add('dry_snow',tol=.005)
add('warm_cloud',tol=.005)
add('homogeneous_cold',tol=.005)
def task(i):
 key=f'case-{i:03}';st=time.monotonic();r,h,p,X,ov,b,ch,ah=simulate(**jobs[i]);r['key']=key;r['wall_s']=time.monotonic()-st
 return r,{key+'-hist':h,key+'-profile':p,key+'-state':X,key+'-overflow':ov,key+'-interval_edges':b,key+'-collision-ledgers':ch,key+'-adaptive-hist':ah}
if __name__=='__main__':
 json.dump([dict(key=f'case-{i:03}',**j) for i,j in enumerate(jobs)],open('matrix.json','w'),indent=2)
 for tol in (0.,.005):simulate('mixed_seeded',4,12,2.5,1,duration=2.5,collision_scheme=5,adaptive_tol=tol)
 print('compiled',len(jobs),flush=True)
 dest=pathlib.Path('parts');dest.mkdir(exist_ok=True)
 ids=[i for i in range(len(jobs)) if not (dest/f'case-{i:03}.json').exists()]
 start=time.monotonic()
 with concurrent.futures.ProcessPoolExecutor(max_workers=6,mp_context=multiprocessing.get_context('fork')) as ex:
  fs={ex.submit(task,i):i for i in ids}
  for f in concurrent.futures.as_completed(fs):
   i=fs[f];key=f'case-{i:03}'
   try:r,a=f.result()
   except Exception as e:print('EXCEPTION',key,repr(e),flush=True);continue
   np.savez_compressed(dest/(key+'.npz'),**a);(dest/(key+'.json')).write_text(json.dumps(r,indent=2)+'\n')
   s=np.array(r['adaptive_stats'])
   print(key,r['case'],r['dtcap'],r['adaptive_tol'],r['collision_dt'],r['time_s'],r['ground_total'],r['reason'],'trials',s[:,0].sum(),'reject',s[:,2].sum(),'elapsed',round(time.monotonic()-start,1),flush=True)
 rows=[json.load(open(f)) for f in sorted(dest.glob('*.json'))]
 json.dump(rows,open('column-results.json','w'),indent=2)
 print('DONE',len(rows),len(jobs),flush=True)
