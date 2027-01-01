from moving_column import simulate
import json,numpy as np,time,pathlib,concurrent.futures,multiprocessing,sys
jobs=[]
def add(key,n,B,duration,cdt,sc,case='mixed_seeded',dt=2.5):
 jobs.append(dict(key=key,case=case,n=n,B=B,dtcap=dt,mode=1,shape='gamma',collision_mode=0,duration=duration,vapor_mode=5,cohorts=2,collision_scheme=sc,collision_dt=cdt,representation=2,progress=True))
for sc in [2,3,4,6,7]:
 for h in [1.25,.625]:
  add(f'short-{sc}-{h}',40,32,600.,h,sc)
for case in ['dry_snow','warm_cloud','homogeneous_cold']:
 for sc in [2,6]:
  add(f'control-{case}-{sc}',40,32,300.,.625,sc,case)
for h in [1.25,.625,.3125]:
 add(f'full-6-{h}',80,48,1800.,h,6)
for h in [1.25,.625]:
 add(f'rk-8-{h}',40,32,600.,h,8)
add('full-4-0.625',80,48,1800.,.625,4)
for case in ['dry_snow','warm_cloud','homogeneous_cold']:
 for sc in [2,6]:
  add(f'matched-{case}-{sc}',40,32,600.,.625,sc,case)
  if case=='dry_snow':jobs[-1]['shape']='bounded'
for h in [1.25,.625,.3125]:
 add(f'sweep-9-{h}',40,32,600.,h,9)
for h in [1.25,.625]:
 add(f'sweepfull-9-{h}',80,48,1800.,h,9)
for sc in [10,11]:
 add(f"ratio-{sc}-0.625",40,32,600.,.625,sc)
for sc in [2,6,8,9]:
 add(f'nocollision-{sc}',40,32,600.,.625,sc)
 jobs[-1]['collision_mode']=3
def work(j):
 k=j['key'];args={a:b for a,b in j.items() if a!='key'};t=time.monotonic()
 r,h,p,X,ov,b,ch,ah,cl=simulate(**args);r['key']=k;r['wall_s']=time.monotonic()-t
 folder=pathlib.Path('parts');folder.mkdir(exist_ok=True)
 np.savez_compressed(folder/(k+'.npz'),hist=h,profile=p,state=X,overflow=ov,interval_edges=b,collision_ledgers=ch,adaptive_hist=ah,closure_hist=cl)
 (folder/(k+'.json')).write_text(json.dumps(r,indent=2)+'\n')
 return r
if __name__=='__main__':
 pathlib.Path('parts').mkdir(exist_ok=True)
 json.dump(jobs,open('matrix.json','w'),indent=2)
 batch=sys.argv[1] if len(sys.argv)>1 else 'short'
 selected=[j for j in jobs if j['key'].startswith(batch) and not pathlib.Path('parts',j['key']+'.json').exists()]
 r,*_=simulate('mixed_seeded',8,12,2.5,1,shape='gamma',duration=2.5,cohorts=2,collision_scheme=6,collision_dt=.625,representation=2)
 print('preflight',r['completed'],r['reason'],r['closure_aux'],flush=True)
 assert r['completed']
 with concurrent.futures.ProcessPoolExecutor(max_workers=int(sys.argv[2]) if len(sys.argv)>2 else 3,mp_context=multiprocessing.get_context('fork')) as ex:
  for f in concurrent.futures.as_completed({ex.submit(work,j):j for j in selected}):
   r=f.result(); print('DONE',r['key'],r['completed'],r['reason'],r['time_s'],r['ground_total'],r['wall_s'],flush=True)
