import concurrent.futures,multiprocessing,json,time,pathlib,sys,numpy as np
from moving_column import simulate
jobs=[]
def add(case,rep=1,n=80,B=48,duration=1800.,dt=2.5,cdt=.625,cm=0):
 jobs.append(dict(case=case,n=n,B=B,dtcap=dt,mode=1,shape='bounded' if case=='dry_snow' else 'gamma',collision_mode=cm,duration=duration,vapor_mode=5,settle_mode=-1,cohorts=2,temporal_mode=2,collision_scheme=2,collision_dt=cdt,adaptive_tol=0.,representation=rep))
# Full-size matched R19 two-cohort physical column, fixed Euler only.
add('mixed_seeded')
add('mixed_seeded',cdt=.3125)
# Short representative physical controls: same grids, times, kernel and count.
for c in ('mixed_seeded','dry_snow','warm_cloud','homogeneous_cold'):
 for rep in (0,1):add(c,rep,n=40,B=32,duration=600.)
# No-collision in mixed cloud: compression still applies to growth/settling.
for rep in (0,1):add('mixed_seeded',rep,n=40,B=32,duration=600.,cm=3)
def task(i):
 key=f'case-{i:03}';t=time.monotonic()
 r,h,p,X,ov,b,ch,ah,cl=simulate(**jobs[i]);r['key']=key;r['wall_s']=time.monotonic()-t
 return r,{key+'-hist':h,key+'-profile':p,key+'-state':X,key+'-overflow':ov,key+'-interval_edges':b,key+'-collision-ledgers':ch,key+'-adaptive-hist':ah,key+'-closure-hist':cl}
if __name__=='__main__':
 json.dump([dict(key=f'case-{i:03}',**j) for i,j in enumerate(jobs)],open('matrix.json','w'),indent=2)
 for rep in (0,1):
  r,*_=simulate('mixed_seeded',8,12,2.5,1,shape='gamma',duration=2.5,collision_scheme=2,collision_dt=.625,cohorts=2,representation=rep)
  print('compiled',rep,r['completed'],r['reason'],flush=True)
 dest=pathlib.Path('parts');dest.mkdir(exist_ok=True)
 ids=[i for i in range(len(jobs)) if not (dest/f'case-{i:03}.json').exists()];start=time.monotonic()
 if len(sys.argv)>1:ids=[int(i) for i in sys.argv[1:] if int(i) in ids]
 with concurrent.futures.ProcessPoolExecutor(max_workers=6,mp_context=multiprocessing.get_context('fork')) as ex:
  fs={ex.submit(task,i):i for i in ids}
  for f in concurrent.futures.as_completed(fs):
   i=fs[f];key=f'case-{i:03}'
   try:r,a=f.result()
   except Exception as e: print('EXCEPTION',key,repr(e),flush=True);continue
   np.savez_compressed(dest/(key+'.npz'),**a);(dest/(key+'.json')).write_text(json.dumps(r,indent=2)+'\n')
   print(key,r['case'],r['representation'],r['dtcap'],r['collision_dt'],r['time_s'],r['ground_total'],r['reason'],'elapsed',round(time.monotonic()-start,1),flush=True)
 rows=[json.load(open(f)) for f in sorted(dest.glob('*.json'))];json.dump(rows,open('column-results.json','w'),indent=2)
 print('DONE',len(rows),len(jobs),flush=True)
