import json,pathlib,concurrent.futures,multiprocessing,time,numpy as np
from moving_column import simulate
m=json.load(open('matrix-complete.json'))
D=[pathlib.Path(x) for x in ['column-parts','joint-parts','collision-free-parts']]
have={x.stem for d in D for x in d.glob('*.json')}
todo=[r for r in m if r['key'] not in have]
# Finish collision-free and ordinary symmetric tasks early, then high-cost K4.
todo.sort(key=lambda x:(x['collision_mode']!=3,x['cohorts'],x['dtcap']))
def task(j):
 key=j['key'];args={k:v for k,v in j.items() if k!='key'};r,h,p,X,ov,b=simulate(**args);r['key']=key
 return r,{key+'-hist':h,key+'-profile':p,key+'-state':X,key+'-overflow':ov,key+'-interval_edges':b}
if __name__=='__main__':
 json.dump(dict(saved=sorted(have),interrupted_or_not_started=todo,reason='cloud executor disconnected; exact existing checkpoints retained'),open('disconnect-checkpoint.json','w'),indent=2)
 print('resume',len(todo),flush=True)
 for K,tm in [(2,0),(2,2)]:simulate('mixed_seeded',4,12,2.5,1,duration=2.5,cohorts=K,temporal_mode=tm)
 st=time.monotonic()
 with concurrent.futures.ProcessPoolExecutor(max_workers=6,mp_context=multiprocessing.get_context('fork')) as ex:
  fs={ex.submit(task,j):j for j in todo}
  for f in concurrent.futures.as_completed(fs):
   j=fs[f];key=j['key']
   try:r,a=f.result()
   except Exception as e:print('EXCEPTION',key,repr(e),flush=True);continue
   dest=D[0] if int(key[-3:])<51 else D[1] if int(key[-3:])<61 else D[2];dest.mkdir(exist_ok=True)
   np.savez_compressed(dest/(key+'.npz'),**a);(dest/(key+'.json')).write_text(json.dumps(r,indent=2)+'\n')
   print(key,r['case'],r['cohorts'],r['temporal_mode'],r['dtcap'],r['collision_mode'],r['time_s'],r['ground_total'],r['reason'],'elapsed',round(time.monotonic()-st,1),flush=True)
 print('DONE',sum(len(list(d.glob('*.json'))) for d in D),len(m),flush=True)
