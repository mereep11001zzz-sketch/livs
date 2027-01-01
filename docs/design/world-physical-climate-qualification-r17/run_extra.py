import concurrent.futures,multiprocessing,json,time,numpy as np,pathlib
import run_columns as base
start=len(base.jobs)
for cdt in (.625,.3125):
 for dt in (2.5,1.25):base.add('mixed_seeded',3,dt,cdt=cdt)
base.add('dry_snow',3);base.add('warm_cloud',3)
if __name__=='__main__':
 json.dump([dict(key=f'case-{i:03}',**j) for i,j in enumerate(base.jobs)],open('matrix-final.json','w'),indent=2)
 base.simulate('mixed_seeded',4,12,2.5,1,duration=2.5,collision_scheme=3)
 print('compiled',len(base.jobs)-start,flush=True)
 dest=pathlib.Path('extra-parts');dest.mkdir(exist_ok=True);st=time.monotonic()
 ids=[i for i in range(start,len(base.jobs)) if not (dest/f'case-{i:03}.json').exists()]
 with concurrent.futures.ProcessPoolExecutor(max_workers=2,mp_context=multiprocessing.get_context('fork')) as ex:
  fs={ex.submit(base.task,i):i for i in ids}
  for f in concurrent.futures.as_completed(fs):
   i=fs[f];key=f'case-{i:03}'
   try:r,a=f.result()
   except Exception as e:print('EXCEPTION',key,repr(e),flush=True);continue
   np.savez_compressed(dest/(key+'.npz'),**a);(dest/(key+'.json')).write_text(json.dumps(r,indent=2)+'\n')
   print(key,r['case'],r['collision_scheme'],r['dtcap'],r['collision_dt'],r['ground_total'],r['reason'],'elapsed',round(time.monotonic()-st,1),flush=True)
 print('DONE',len(list(dest.glob('*.json'))),len(base.jobs)-start,flush=True)
