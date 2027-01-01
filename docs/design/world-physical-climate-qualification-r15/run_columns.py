import concurrent.futures,multiprocessing,json,time,numpy as np,pathlib
from moving_column import simulate
jobs=[]
def add(case,vap=2,collision=0,settle=-1,n=80,B=48,dt=2.5):
 shape='bounded' if case in ['cold_snow','warm_nose_snow','dry_snow'] else 'gamma'
 job=dict(case=case,n=n,B=B,dtcap=dt,mode=1,shape=shape,collision_mode=collision,vapor_mode=vap,settle_mode=settle)
 if job not in jobs:jobs.append(job)
# Matched collision-free dry factorial. Settling variation leaves exchange speed unchanged.
for vap in (0,1,2,3):
 for settle in (-1,0):add('dry_snow',vap,3,settle)
# all original cases with physical exchange and old collisions
for c in ['clear','warm_cloud','supercooled_unseeded','mixed_seeded','cold_snow','warm_nose_snow','dry_snow','homogeneous_cold']:
 add(c,2)
# cold/mixed controls, unventilated vs ventilated, collision-free
for c in ['cold_snow','mixed_seeded','warm_cloud']:
 for vap in (0,1,2,3):add(c,vap,3)
# convergence: all matched 80-layer/B48 with half dt; dry & mixed spatial/section grids
for c in ['dry_snow','mixed_seeded','warm_cloud','cold_snow']:
 add(c,2,dt=1.25)
for c in ['dry_snow','mixed_seeded']:
 add(c,2,n=40);add(c,2,n=160);add(c,2,B=96)
# Additional observationally anchored aggregate proxy, not a fitted column.
for settle in (-1,0):add('dry_snow',4,3,settle)
for c in ['dry_snow','cold_snow','warm_nose_snow','mixed_seeded','homogeneous_cold']:
 add(c,4)
for c in ['dry_snow','mixed_seeded']:
 add(c,4,dt=1.25);add(c,4,B=96)
# Phase-wide processing avoids small->large double growth in same step.
for c in ['warm_cloud','mixed_seeded','dry_snow','cold_snow','warm_nose_snow','homogeneous_cold']:
 add(c,5)
for c in ['dry_snow','mixed_seeded']:
 add(c,5,dt=1.25);add(c,5,collision=3)
def task(i):
 key=f'case-{i:03}';r,h,p,X,ov,b=simulate(**jobs[i]);r['key']=key
 return r,{key+'-hist':h,key+'-profile':p,key+'-state':X,key+'-overflow':ov,key+'-interval_edges':b}
if __name__=='__main__':
 json.dump([dict(key=f'case-{i:03}',**j) for i,j in enumerate(jobs)],open('matrix.json','w'),indent=2)
 for v in (0,2):simulate('mixed_seeded',4,12,2.5,1,duration=2.5,vapor_mode=v)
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
   print(key,r['case'],r['vapor_mode'],r['settle_mode'],r['collision_mode'],r['n'],r['B'],r['dtcap'],r['time_s'],r['ground_total'],r['reason'],'elapsed',round(time.monotonic()-start,1),flush=True)
 rows=[json.load(open(f)) for f in sorted(dest.glob('*.json'))]
 json.dump(rows,open('column-results.json','w'),indent=2)
 arr={}
 for f in sorted(dest.glob('*.npz')):
  with np.load(f) as z:arr.update({k:z[k] for k in z.files})
 np.savez_compressed('column-profiles.npz',**arr)
 print('DONE',len(rows),len(jobs),flush=True)
