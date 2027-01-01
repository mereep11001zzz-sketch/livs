import concurrent.futures,multiprocessing,json,time,numpy as np,pathlib
from moving_column import simulate
jobs=[]
def add(case,K=1,dt=2.5,B=48,n=80,temporal=0,collision=0,shape=None):
 if shape is None:shape='bounded' if case in ['cold_snow','warm_nose_snow','dry_snow'] else 'gamma'
 j=dict(case=case,n=n,B=B,dtcap=dt,mode=1,shape=shape,collision_mode=collision,vapor_mode=5,settle_mode=-1,cohorts=K,temporal_mode=temporal)
 if j not in jobs:jobs.append(j)
for c in ['clear','warm_cloud','supercooled_unseeded','mixed_seeded','cold_snow','warm_nose_snow','dry_snow','homogeneous_cold']:
 add(c);add(c,2)
for c in ['mixed_seeded','dry_snow']:
 add(c,4)
 for K in (1,2,4):
  add(c,K,dt=1.25)
 for K in (1,2):
  add(c,K,dt=.625)
 for K in (1,2,4,8):add(c,K,collision=3)
 for B in (32,64):add(c,2,B=B,collision=3)
 # same capacity grid comparison: B96 K1 vs B48 K2; B192 K1 vs B48 K4 (collision-free)
 for B in (96,192):add(c,1,B=B,collision=3)
for K in (1,2):
 for dt in (2.5,1.25,.625):add('mixed_seeded',K,dt,temporal=1)
# original unbounded genuine tail: must stop, not silently lose particles.
add('dry_snow',2,shape='gamma',collision=3)
def task(i):
 key=f'case-{i:03}';r,h,p,X,ov,b=simulate(**jobs[i]);r['key']=key
 # exact final-state cohort budgets plus hist and vertical time series
 return r,{key+'-hist':h,key+'-profile':p,key+'-state':X,key+'-overflow':ov,key+'-interval_edges':b}
if __name__=='__main__':
 json.dump([dict(key=f'case-{i:03}',**j) for i,j in enumerate(jobs)],open('matrix.json','w'),indent=2)
 for K in (1,2):simulate('mixed_seeded',4,12,2.5,1,duration=2.5,cohorts=K)
 print('compiled',len(jobs),flush=True)
 dest=pathlib.Path('column-parts');dest.mkdir(exist_ok=True)
 ids=[i for i in range(len(jobs)) if not (dest/f'case-{i:03}.json').exists()]
 start=time.monotonic()
 with concurrent.futures.ProcessPoolExecutor(max_workers=6,mp_context=multiprocessing.get_context('fork')) as ex:
  fs={ex.submit(task,i):i for i in ids}
  for f in concurrent.futures.as_completed(fs):
   i=fs[f];key=f'case-{i:03}'
   try:r,a=f.result()
   except Exception as e:print('EXCEPTION',key,repr(e),flush=True);continue
   np.savez_compressed(dest/(key+'.npz'),**a);(dest/(key+'.json')).write_text(json.dumps(r,indent=2)+'\n')
   print(key,r['case'],r['cohorts'],r['temporal_mode'],r['collision_mode'],r['n'],r['B'],r['dtcap'],r['time_s'],r['ground_total'],r['reason'],'elapsed',round(time.monotonic()-start,1),flush=True)
 rows=[json.load(open(f)) for f in sorted(dest.glob('*.json'))]
 json.dump(rows,open('column-results.json','w'),indent=2)
 arr={}
 for f in sorted(dest.glob('*.npz')):
  with np.load(f) as z:arr.update({k:z[k] for k in z.files})
 np.savez_compressed('column-profiles.npz',**arr)
 print('DONE',len(rows),len(jobs),flush=True)
