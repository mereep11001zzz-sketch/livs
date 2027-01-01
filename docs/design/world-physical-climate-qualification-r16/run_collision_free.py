import concurrent.futures,multiprocessing,json,time,numpy as np,pathlib
import run_joint as first
base=first.base;start_index=len(base.jobs)
for dt in (1.25,.625):base.add('mixed_seeded',2,dt,temporal=2,collision=3)
for dt in (2.5,1.25,.625):base.add('dry_snow',2,dt,temporal=2,collision=3)
if __name__=='__main__':
 json.dump([dict(key=f'case-{i:03}',**j) for i,j in enumerate(base.jobs)],open('matrix-complete.json','w'),indent=2)
 first.simulate('mixed_seeded',4,12,2.5,1,duration=2.5,cohorts=2,temporal_mode=2)
 print('compiled',len(base.jobs)-start_index,flush=True)
 dest=pathlib.Path('collision-free-parts');dest.mkdir(exist_ok=True)
 ids=[i for i in range(start_index,len(base.jobs)) if not (dest/f'case-{i:03}.json').exists()]
 start=time.monotonic()
 with concurrent.futures.ProcessPoolExecutor(max_workers=1,mp_context=multiprocessing.get_context('fork')) as ex:
  fs={ex.submit(base.task,i):i for i in ids}
  for f in concurrent.futures.as_completed(fs):
   i=fs[f];key=f'case-{i:03}'
   try:r,a=f.result()
   except Exception as e:print('EXCEPTION',key,repr(e),flush=True);continue
   np.savez_compressed(dest/(key+'.npz'),**a);(dest/(key+'.json')).write_text(json.dumps(r,indent=2)+'\n')
   print(key,r['case'],r['cohorts'],r['dtcap'],r['time_s'],r['ground_total'],r['reason'],r['jointstats'],'elapsed',round(time.monotonic()-start,1),flush=True)
 print('DONE',len(list(dest.glob('*.json'))),len(base.jobs)-start_index,flush=True)
