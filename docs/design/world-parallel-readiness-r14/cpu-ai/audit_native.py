"""Independent D trace: C ABI replay, task lifecycle, temporal evidence, geometry audit."""
import argparse,json,pathlib
import numpy as np
from verify_frontier_r14 import API,sha,jwrite,oracle,TemporalOracle,plus,idx,md
from geometry_observation import fixture,observe
from task_oracle import TaskOracle
HERE=pathlib.Path(__file__).resolve().parent
def audit(directory,manifest,command,lib):
 raw=(directory/'trace.jsonl').read_bytes();rows=[json.loads(x) for x in raw.splitlines() if x]
 gd=directory/'grids';meta=json.load(open(gd/'meta.json'));w=meta['width'];d=meta['depth'];origin=(meta['origin_x'],meta['origin_z'])
 command_rows=[x.split() for x in command.read_text().splitlines() if x.strip() and not x.startswith('#')]
 configs=[list(map(int,x[6:])) for x in command_rows if x[0]=='task' and x[1]=='liv:w131-aya']
 perms=[list(map(int,x[6:])) for x in command_rows if x[0]=='permission' and x[1]=='liv:w131-aya']
 assert len(configs)==1
 config=configs[0];task=TaskOracle(config);task_ready=False
 fix=fixture(manifest);a=API(lib);s=a.state();lastmodel=sha(s.save());previous=None;prior=None;temporal=TemporalOracle(w,d);mem=[2]*(w*d);grids={};checks=0;fail=[];steps=[]
 totalcells=0;geometry_mismatches=0;decisions=0;moves=0;blocked=0;wait=0;targets=set();opt=0;oracle_kinds={};memrev=0;visible=[];transitions=[];resume_events=[];denied_requests=0;perm_i=0
 def ck(ok,name,t,detail=None):
  nonlocal checks
  checks+=1
  if not ok:fail.append({'tick':t,'name':name,'detail':detail})
 def cell(p):return ((p[0]-origin[0])//50,(p[1]-origin[1])//50)
 for row in rows:
  e=row.get('route')
  if not e:
   if row['action']=='task':
    ck(not task_ready,'one configured task event',row['tick']);task_ready=True
    id,px,pz,fx,fz,allow,deadline,me,mw=config
    ck(s.set_task(id,(px,pz),(fx,fz),allow,deadline,me,mw)==0,'configured original task receipt',row['tick']);lastmodel=sha(s.save())
    ck(s.task()==task.status()==row['task'],'task initialization state',row['tick'])
   elif row['action']=='permission':
    id,rev,allow=perms[perm_i];perm_i+=1
    ck(s.permission(id,rev,allow)==0,'authorized permission event',row['tick']);task.permission(rev,allow);lastmodel=sha(s.save())
    ck(s.task()==task.status()==row['task'],'permission state',row['tick'])
   elif row['action'] in ('task-request','route-request','permission-request','proxy-request') and row['result'].startswith('denied'):
    denied_requests+=1
    ck(prior is not None and prior['tick']==row['tick'] and prior['player']==row['player'] and prior['task']==row['task'],'denied request no clock/state effect',row['tick'])
   previous=row['player'];prior=row;continue
  tick=e['tick'];goal=e['target'];primary=e['primary_target'];cur=row['player'];dr=tuple(e['direction']);commit=e['committed'];progress=e['progress_mm'];key=e['grid_hash'];decisions+=1;targets.add(tuple(primary))
  if previous is None or prior is None or not task_ready:raise ValueError('trace lacks prior configured state')
  if key not in grids:grids[key]=(gd/(key+'.bin')).read_bytes()
  obs=grids[key];totalcells+=len(obs)
  ck(len(obs)==w*d and sha(obs)==key and max(obs)<=2,'grid length/hash/value',tick)
  ck(e['observer']==previous,'observer prior authoritative position',tick)
  expected,occ,candidates=observe(meta,fix,prior,e['observer'],e['heading']);g=np.frombuffer(obs,dtype=np.uint8)
  mism=np.flatnonzero(expected!=g);geometry_mismatches+=len(mism)
  ck(len(mism)==0,'independent analytic LOS AND occupancy grid',tick,{'count':len(mism),'examples':[[int(j),int(expected[j]),int(g[j])] for j in mism[:8]]} if len(mism) else None)
  ck(int(np.sum(g!=2))==e['known'] and int(np.sum(g==2))==e['unknown'] and occ==e['occluded'],'visible/unknown/occluded counts',tick)
  old=mem.copy();mem,failed=temporal.observe(tick,obs);memrev+=int(mem!=old);known=sum(v!=2 for v in mem)
  ck(lastmodel==sha(s.save())==e['model_before'],'before checkpoint SHA',tick)
  prior_task=task.status()
  expected_goal,kind=task.before(tick,tuple(previous),obs,mem,failed,cell,w,d)
  rc,p=s.decide(tick,previous,primary,w,d,obs,origin,meta['resolution_mm'])
  ck(rc==0 and p==dr,'actual C ABI proposal',tick)
  ck(tuple(primary)==task.primary and tuple(goal)==expected_goal==s.active(),'immutable primary and authorized active goal',tick,{'expected':expected_goal,'actual':goal})
  if kind=='paused':accepted=dr==(0,0);okind='task_pause'
  else:accepted,okind=oracle(w,d,mem,cell(previous),cell(goal),failed,dr)
  ck(accepted,'independent route/paused-control rationale',tick,okind);opt+=accepted;oracle_kinds[okind]=oracle_kinds.get(okind,0)+1
  task.proposal(dr,expected_goal,tuple(previous),obs,mem,cell,w,d)
  ck(s.task()==task.status(),'task mode/intent/permission/budget before actual feedback',tick,{'actual':s.task(),'expected':task.status()})
  st=s.ostats();ck(st[0]==memrev and st[1]==known and st[2]==w*d-known and st[7]==e['known'],'epistemic memory only from raw observation',tick)
  ck(row['tick']==tick+1==row['physics_tick'],'shared physics/authority tick',tick)
  ck(progress==md(previous,goal)-md(cur,goal),'independent progress to active goal',tick)
  ck(commit==int(dr==(0,0) or cur!=previous),'physical displacement receipt',tick)
  ck(md(previous,cur)<=50,'max50mm step',tick)
  temporal.proposal(cell(previous),dr)
  if dr==(0,0):wait+=1
  elif commit:moves+=1
  else:blocked+=1
  ck(s.feedback(tick,dr,commit,progress)==0,'actual feedback replay',tick)
  temporal.feedback(tick,cell(previous),dr,commit)
  tm=s.tstats();et=[len(temporal.records),sum(v['eligible'] for v in temporal.records.values()),temporal.retry_proposals,temporal.retry_success,temporal.retry_denials,temporal.transition_releases]
  ck(tm[:6]==et,'independent temporal edge evidence',tick)
  task.feedback(tick,tuple(previous),tuple(cur),dr,commit,progress,expected_goal,kind,obs,mem,cell,w,d)
  ck(s.task()==task.status()==row['task'],'same task confirmed state after feedback',tick,{'actual':s.task(),'expected':task.status(),'native':row['task']})
  after=sha(s.save());ck(after==e['model_after'],'after checkpoint SHA',tick);lastmodel=after
  if prior_task[1:3]!=task.status()[1:3]:transitions.append({'tick':tick,'before':prior_task,'after':task.status(),'raw_primary':obs[idx(w,d,cell(task.primary))],'goal':goal,'position':cur})
  if task.status()[5]>prior_task[5]:resume_events.append({'tick':tick,'raw_primary':obs[idx(w,d,cell(task.primary))],'task':task.status()})
  steps.append({'tick':tick,'before':previous,'after':cur,'direction':dr,'commit':commit,'primary':primary,'active_goal':goal,'task':task.status(),'raw_primary':obs[idx(w,d,cell(task.primary))],'kind':okind,'grid_hash':key,'known_memory':known,'raw_visible':e['known'],'revision':memrev,'temporal_stats':tm})
  visible.append(e['known']);previous=cur;prior=row
 ck(s.save()==(directory/'route.bin').read_bytes(),'final route checkpoint exact',-1)
 ck(len(targets)==1 and next(iter(targets))==task.primary,'single original intent preserved',-1)
 ck(totalcells==w*d*decisions,'all raw cells counted',-1)
 ck(task.status()==rows[-1]['task'],'final same task state',-1)
 return {'scope':'actual W142 local observed geometry + independent task/temporal/frontier oracle; not product','trace_sha256':sha(raw),'route_sha256':sha((directory/'route.bin').read_bytes()),'manifest_sha256':sha(manifest.read_bytes()),'command_sha256':sha(command.read_bytes()),'meta':meta,'grid_versions':len(grids),'decisions':decisions,'moves':moves,'blocked':blocked,'wait':wait,'primary':list(task.primary),'fallback':list(task.fallback),'final_player':rows[-1]['player'],'final_task_status':task.status(),'native_arrival_tick':rows[-1]['arrival_tick'],'transitions':transitions,'resume_events':resume_events,'denied_requests_no_effect':denied_requests,'stats':s.stats(),'observation_stats':s.ostats(),'temporal_stats':s.tstats(),'oracle_accepted':opt,'oracle_kinds':oracle_kinds,'geometry_cells_compared':totalcells,'geometry_cell_mismatches':geometry_mismatches,'visible_minmax':[min(visible),max(visible)],'checks':checks,'failures':fail,'steps':steps}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--directory',type=pathlib.Path,required=True);p.add_argument('--manifest',type=pathlib.Path,required=True);p.add_argument('--command',type=pathlib.Path,required=True);p.add_argument('--lib',type=pathlib.Path,default=HERE/'liblivs_route_r14.so');p.add_argument('--out',type=pathlib.Path,required=True);a=p.parse_args()
 r=audit(a.directory,a.manifest,a.command,a.lib);jwrite(a.out,r);print(json.dumps({k:v for k,v in r.items() if k not in ('steps','transitions')},ensure_ascii=False));raise SystemExit(bool(r['failures']))
