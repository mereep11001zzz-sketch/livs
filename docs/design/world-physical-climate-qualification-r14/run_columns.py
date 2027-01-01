import multiprocessing,concurrent.futures,json,sys,os,time,numpy as np, pathlib
from moving_column import simulate
cases=['clear','warm_cloud','supercooled_unseeded','mixed_seeded','cold_snow','warm_nose_snow','dry_snow','homogeneous_cold']
snow=['cold_snow','warm_nose_snow','dry_snow']
jobs=[]
def add(case,n,B,dt,mode,shape,habit='column_8elements',collision_mode=0):
 job=(case,n,B,dt,mode,shape,habit,collision_mode)
 if job not in jobs:jobs.append(job)
# Strict initial spectrum replay, plus bounded R12 alternative (same initial mass & N target).
for c in cases:
 for mode in (0,1):add(c,80,48,2.5,mode,'gamma')
for c in snow:
 for mode in (0,1,2):add(c,80,48,2.5,mode,'bounded')
# Chipping sensitivity and resolution/time checks (not calibrated).
for c in ['mixed_seeded','homogeneous_cold']:add(c,80,48,2.5,2,'gamma')
for c in ['cold_snow','warm_nose_snow','dry_snow','mixed_seeded']:
 shape='bounded' if c in snow else 'gamma'
 for n,B,dt in ((40,48,2.5),(160,48,2.5),(80,32,2.5),(80,64,2.5),(80,96,2.5),(80,48,1.25)):
  add(c,n,B,dt,1,shape)
for c in ['cold_snow','mixed_seeded']:add(c,80,48,2.5,1,'bounded' if c in snow else 'gamma','plate_10elements')
for c in ['cold_snow','warm_nose_snow','dry_snow','mixed_seeded']:
 add(c,80,48,2.5,1,'bounded' if c in snow else 'gamma',collision_mode=3)
def task(i):
 key=f'case-{i:03}';r,h,p,X,ov,b=simulate(*jobs[i]);r['key']=key
 # Full height/time profiles, final detailed states, all history ledgers.
 return r,{key+'-hist':h,key+'-profile':p,key+'-state':X,key+'-overflow':ov,key+'-interval_edges':b}
if __name__=='__main__':
 json.dump([dict(key=f'case-{i:03}',case=x[0],n=x[1],B=x[2],dt=x[3],mode=x[4],shape=x[5],habit=x[6],collision_mode=x[7]) for i,x in enumerate(jobs)],open('matrix.json','w'),indent=2)
 # JIT warmup across types before fork. Do not count these as matrix cases.
 for mode in (0,1,2):simulate('mixed_seeded',4,12,2.5,mode,duration=2.5)
 print('compiled',len(jobs),flush=True)
 dest=pathlib.Path('column-parts');dest.mkdir(exist_ok=True)
 for f in dest.glob('*.json'):assert (dest/(f.stem+'.npz')).exists()
 ids=[i for i in range(len(jobs)) if not (dest/f'case-{i:03}.json').exists()]
 start=time.monotonic()
 with concurrent.futures.ProcessPoolExecutor(max_workers=6,mp_context=multiprocessing.get_context('fork')) as ex:
  fs={ex.submit(task,i):i for i in ids}
  for f in concurrent.futures.as_completed(fs):
   i=fs[f];key=f'case-{i:03}'
   try:r,a=f.result()
   except Exception as e: print('EXCEPTION',key,repr(e),flush=True);continue
   np.savez_compressed(dest/(key+'.npz'),**a);(dest/(key+'.json')).write_text(json.dumps(r,indent=2)+'\n')
   print(key,r['case'],r['mode'],r['shape'],r['n'],r['B'],r['dtcap'],r['time_s'],r['ground_total'],r['reason'],'elapsed',round(time.monotonic()-start,1),flush=True)
 rows=[json.load(open(f)) for f in sorted(dest.glob('*.json'))]
 json.dump(rows,open('column-results.json','w'),indent=2)
 arr={}
 for f in sorted(dest.glob('*.npz')):
  with np.load(f) as z:arr.update({k:z[k] for k in z.files})
 np.savez_compressed('column-profiles.npz',**arr)
 print('DONE',len(rows),len(jobs),flush=True)
