from moving_column import simulate
import json,numpy as np,time,pathlib,concurrent.futures,multiprocessing
jobs=[]
def add(n,B,duration,cdt):
 jobs.append(dict(case='mixed_seeded',n=n,B=B,dtcap=2.5,mode=1,shape='gamma',collision_mode=0,duration=duration,vapor_mode=5,cohorts=2,collision_scheme=2,collision_dt=cdt,representation=2))
add(40,32,600.,.625);add(80,48,1800.,.625);add(80,48,1800.,.3125)
def work(i):
 k=f'batch-{i:03}';t=time.monotonic();r,h,p,X,ov,b,ch,ah,cl=simulate(**jobs[i]);r['key']=k;r['wall_s']=time.monotonic()-t
 return r,{k+'-hist':h,k+'-profile':p,k+'-state':X,k+'-overflow':ov,k+'-interval_edges':b,k+'-collision-ledgers':ch,k+'-adaptive-hist':ah,k+'-closure-hist':cl}
if __name__=='__main__':
 json.dump([dict(key=f'batch-{i:03}',**j) for i,j in enumerate(jobs)],open('batch-matrix.json','w'),indent=2)
 r,*_=simulate('mixed_seeded',8,12,2.5,1,shape='gamma',duration=2.5,cohorts=2,collision_scheme=2,collision_dt=.625,representation=2)
 print('preflight',r['completed'],r['reason'],r['closure_aux'],flush=True)
 if not r['completed']:raise RuntimeError(r['reason'])
 p=pathlib.Path('parts');p.mkdir(exist_ok=True)
 with concurrent.futures.ProcessPoolExecutor(max_workers=3,mp_context=multiprocessing.get_context('fork')) as ex:
  fs={ex.submit(work,i):i for i in range(len(jobs))}
  for f in concurrent.futures.as_completed(fs):
   i=fs[f];k=f'batch-{i:03}'
   try:r,a=f.result()
   except Exception as e:print('EXCEPTION',k,repr(e),flush=True);continue
   np.savez_compressed(p/(k+'.npz'),**a);(p/(k+'.json')).write_text(json.dumps(r,indent=2)+'\n')
   print(k,r['completed'],r['reason'],r['time_s'],r['ground_total'],r['wall_s'],flush=True)
