import time,json,concurrent.futures,multiprocessing,pathlib, numpy as np,os,sys
from moving_column import simulate
jobs=[]
def add(case,dt=2.5,tol=.02,cdt=0.,scheme=3,cm=0,K=1):
 shape='bounded' if case in ('cold_snow','warm_nose_snow','dry_snow') else 'gamma'
 jobs.append(dict(case=case,n=80,B=48,dtcap=dt,mode=1,shape=shape,collision_mode=cm,vapor_mode=5,settle_mode=-1,cohorts=K,temporal_mode=2,collision_scheme=scheme,collision_dt=cdt,adaptive_tol=tol))
# precommitted matched comparisons; unchanged reference, two budgets, no-collision control
for dt in (2.5,1.25):
 for tol in (.02,.005,.00125):add('mixed_seeded',dt,tol)
add('mixed_seeded',2.5,0.,.3125)
add('mixed_seeded',2.5,0.,.15625)
add('mixed_seeded',2.5,0.,0.,cm=3)
add('mixed_seeded',2.5,.005,cm=3)
for c in ('dry_snow','cold_snow','warm_nose_snow','warm_cloud','supercooled_unseeded','homogeneous_cold'):
 add(c,2.5,.005)
for c in ('dry_snow','warm_cloud'):add(c,2.5,.00125)
add('mixed_seeded',2.5,.005,scheme=4)
def task(i):
 key=f'case-{i:03}';st=time.monotonic();r,h,p,X,ov,b,ch,ah=simulate(**jobs[i]);r['key']=key;r['wall_s']=time.monotonic()-st
 return r,{key+'-hist':h,key+'-profile':p,key+'-state':X,key+'-overflow':ov,key+'-interval_edges':b,key+'-collision-ledgers':ch,key+'-adaptive-hist':ah}
if __name__=='__main__':
 json.dump([dict(key=f'case-{i:03}',**j) for i,j in enumerate(jobs)],open('matrix.json','w'),indent=2)
 for tol in (0.,.02):simulate('mixed_seeded',4,12,2.5,1,duration=2.5,collision_scheme=3,adaptive_tol=tol)
 print('compiled',len(jobs),flush=True)
 dest=pathlib.Path('parts');dest.mkdir(exist_ok=True)
 ids=[i for i in range(len(jobs)) if not (dest/f'case-{i:03}.json').exists()]
 if len(sys.argv)>1:ids=[int(x) for x in sys.argv[1:] if int(x) in ids]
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
