import concurrent.futures,multiprocessing,json,time,numpy as np,pathlib
from moving_column import simulate
jobs=[]
def add(case,s=2,dt=2.5,K=1,cdt=0.,B=48,n=80,collision=0):
 shape='bounded' if case in ('cold_snow','warm_nose_snow','dry_snow') else 'gamma'
 j=dict(case=case,n=n,B=B,dtcap=dt,mode=1,shape=shape,collision_mode=collision,vapor_mode=5,settle_mode=-1,cohorts=K,temporal_mode=2,collision_scheme=s,collision_dt=cdt)
 if j not in jobs:jobs.append(j)
# R16 replay and raw heat-order diagnostic, then matched 3-way time refinements.
add('mixed_seeded',0);add('mixed_seeded',1)
for s in (2,3,4):
 for dt in (2.5,1.25,.625):add('mixed_seeded',s,dt)
# Recalculate products/geometry during a fixed inner collision step.
for dt in (2.5,1.25):add('mixed_seeded',4,dt,cdt=.625)
# Retain R16 two-cohort sensitivity at manageable cost.
for s in (2,4):add('mixed_seeded',s,K=2)
# Physical cases, same kernel and reference boundaries, no fitting.
for c in ('dry_snow','cold_snow','warm_nose_snow','warm_cloud','supercooled_unseeded','homogeneous_cold'):
 add(c,4)
add('dry_snow',2);add('dry_snow',4,.625)
def task(i):
 key=f'case-{i:03}';st=time.monotonic();r,h,p,X,ov,b,ch=simulate(**jobs[i]);r['key']=key;r['wall_s']=time.monotonic()-st
 return r,{key+'-hist':h,key+'-profile':p,key+'-state':X,key+'-overflow':ov,key+'-interval_edges':b,key+'-collision-ledgers':ch}
if __name__=='__main__':
 json.dump([dict(key=f'case-{i:03}',**j) for i,j in enumerate(jobs)],open('matrix.json','w'),indent=2)
 for s in (0,2,4):simulate('mixed_seeded',4,12,2.5,1,duration=2.5,collision_scheme=s)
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
   print(key,r['case'],r['collision_scheme'],r['cohorts'],r['dtcap'],r['collision_dt'],r['time_s'],r['ground_total'],r['reason'],'elapsed',round(time.monotonic()-start,1),flush=True)
 rows=[json.load(open(f)) for f in sorted(dest.glob('*.json'))]
 json.dump(rows,open('column-results.json','w'),indent=2)
 arr={}
 for f in sorted(dest.glob('*.npz')):
  with np.load(f) as z:arr.update({k:z[k] for k in z.files})
 np.savez_compressed('column-profiles.npz',**arr)
 print('DONE',len(rows),len(jobs),flush=True)
