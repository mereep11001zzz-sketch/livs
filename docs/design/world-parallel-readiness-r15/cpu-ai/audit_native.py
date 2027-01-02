"""Independent command replay, observation geometry and physical receipt audit (CPU)."""
import argparse,pathlib,json,ctypes as c
import numpy as np
from verify_frontier_r15 import API,sha,jwrite,TemporalOracle,oracle,md,U,I
from geometry_observation import fixture,observe
from verify_scheduler import task,effect,sched
HERE=pathlib.Path(__file__).resolve().parent
def audit(directory,manifest,command,lib):
 rows=[json.loads(x) for x in (directory/'trace.jsonl').read_text().splitlines()]
 meta=json.loads((directory/'grids/meta.json').read_text());w,d=meta['width'],meta['depth'];origin=(meta['origin_x'],meta['origin_z']);fix=fixture(manifest)
 cmds=[line.split() for line in command.read_text().splitlines() if line.strip() and not line.startswith('#')]
 # Match all command groups by explicit accepted action tick; rejected authority events have no clock.
 config={int(t[7]):list(map(int,t[7:])) for t in cmds if t[0]=='auth' and t[6]=='T'}
 q={};g={}
 for t in cmds:
  if t[0]=='auth' and t[6]=='Q':q.setdefault(int(t[5]),list(map(int,t[7:])))
  if t[0]=='auth' and t[6]=='G':g.setdefault(int(t[5]),list(map(int,t[7:])))
 a=API(lib);s=a.state();prev=None;checks=0;fails=[];decisions=moves=wait=blocks=cells=mismatch=0;grids={};mem=TemporalOracle(w,d);steps=[];consults=[];effects=[];current_ids=[];resolution=None;consulted=set();last_effect_receipts=set()
 def ck(cond,label,t,detail=None):
  nonlocal checks
  checks+=1
  if not cond:fails.append({'tick':t,'check':label,'detail':detail})
 def cell(p):return ((p[0]-origin[0])//50,(p[1]-origin[1])//50)
 for r in rows:
  tick=r['tick'];pre=tick-1;action=r['action'];result=r['result'];prior=sched(s)
  denied=prev is not None and tick==prev['tick'];before=sha(s.save())
  if denied:
   ck(r['schedule']==prior and r['player']==prev['player'],'duplicate/denied no state or movement',tick)
   ck(r['tasks']==prev['tasks'],'denied no intent/effect mutation',tick)
   prev=r;continue
  ck(r['scheduler_before']==before,'before scheduler SHA',tick)
  if action=='task':
   ids=[x['id'] for x in r['tasks']];iid=next(i for i in ids if i not in current_ids);_,px,pz,deadline,ex,wa,priority,important,req=config[iid]
   ck(s.set_task(iid,(px,pz),(px,pz),0,deadline,ex,wa)==0,'task configure',tick)
   ck(a.set_priority(s.p,iid,1,priority,important)==0 and a.set_effect(s.p,iid,req)==0,'task policy and effect independent',tick)
   current_ids.append(iid)
  elif action=='consult':
   epoch,approve=q[pre];resolution=approve;ck(a.resolve_consult(s.p,epoch,approve)==0,'consult resolver',tick);consults.append((tick,epoch,approve))
  elif action=='effect_permission':
   iid,rev,allow=g[pre];ck(a.set_effect_permission(s.p,iid,rev,allow)==0,'effect permission event',tick)
  elif action=='schedule':
   # Independent rank computation from immutable command policy and previous state.
   def alive(i):
    nav=task(s,i);ef=effect(s,i);deadline=config[i][3]
    return nav[1]!=5 and not(nav[1]==4 and (not ef[0] or ef[3])) and (not deadline or pre<deadline)
   def eligible(i):
    nav=task(s,i);ef=effect(s,i)
    return alive(i) and not(nav[1]==4 and ef[0] and not ef[1])
   rank=lambda i:(-config[i][6],config[i][3] or 2**64,i)
   ranked=sorted((i for i in current_ids if eligible(i)),key=rank)
   current=prior[0];expected=ranked[0] if ranked else current
   if prior[2] and resolution is not None:
    if resolution and current==prior[2] and eligible(prior[3]):expected=prior[3]
    elif current and alive(current):expected=current
   elif current and alive(current) and config[current][7] and expected!=current:expected=current
   ck(a.select(s.p,pre)==0,'select against actual authority tick',tick)
   selected=sched(s)
   ck(selected[0]==r['selected']==expected,'independent rank/protected promise selected ID',tick,{'expected':expected,'actual':selected})
   if selected[5]>prior[5]:
    pair=(selected[2],selected[3]);ck(pair not in consulted and selected[5]==prior[5]+1 and bool(config[pair[0]][7]),'one consultation for immutable important promise',tick)
    consulted.add(pair)
   if resolution is not None and not selected[2]:resolution=None
   if selected[2]:
    ck(result=='consultation_wait' and r['route'] is None and r['player']==prev['player'],'one pending consultation pauses native movement',tick)
   if r['route']:
    e=r['route'];dr=tuple(e['direction']);key=e['grid_hash']
    if key not in grids:grids[key]=(directory/'grids'/(key+'.bin')).read_bytes()
    obs=grids[key];cells+=len(obs);decisions+=1
    ck(len(obs)==w*d and sha(obs)==key,'raw observation length and SHA',tick)
    expected,occ,candidates=observe(meta,fix,prev,e['observer'],e['heading']);ar=np.frombuffer(obs,dtype=np.uint8)
    n=int(np.sum(expected!=ar));mismatch+=n;ck(n==0,'independent LOS+geometry',tick,n)
    ck(int(np.sum(ar!=2))==e['known'] and occ==e['occluded'],'observation counts',tick)
    ck(e['observer']==prev['player'],'observer actual prior pose',tick)
    m,failed=mem.observe(pre,obs)
    primary=(I*2)();assert a.active_primary(s.p,primary)==0
    ck(tuple(primary)==tuple(e['primary_target']),'active original goal unchanged',tick)
    rc,p=s.decide(pre,prev['player'],tuple(primary),w,d,obs,origin,meta['resolution_mm'])
    ck(rc==0 and p==dr,'actual C ABI action',tick)
    goal=s.active();ck(goal==tuple(e['target']),'active route goal',tick)
    status=s.task()
    ok,kind=oracle(w,d,m,cell(prev['player']),cell(goal),failed,dr)
    if status[1] in (2,4,5):ok=dr==(0,0)
    ck(ok,'independent frontier/goal oracle',tick,kind)
    progress=md(prev['player'],goal)-md(r['player'],goal)
    commit=int(dr==(0,0) or prev['player']!=r['player'])
    ck(progress==e['progress_mm'] and commit==e['committed'] and md(prev['player'],r['player'])<=50,'physical route outcome',tick)
    mem.proposal(cell(prev['player']),dr);mem.feedback(pre,cell(prev['player']),dr,commit)
    ck(s.feedback(pre,dr,commit,progress)==0,'actual C ABI feedback',tick)
    if dr==(0,0):wait+=1
    elif commit:moves+=1
    else:blocks+=1
    steps.append({'tick':tick,'task':selected[0],'position':r['player'],'move':dr,'grid_hash':key})
  elif action=='effect_step':
   iid=r['effect_id'];allow=a.can_effect(s.p,iid,pre)==0
   ck(allow==(result=='physical_step'),'effect eligibility independently replayed',tick)
   ck(allow or r['applied_vz']==0,'revoked effect cannot apply velocity',tick)
   if allow:ck(prev['player']==r['player'],'effect cannot move player via navigation',tick)
  elif action=='effect_commit':
   iid=r['effect_id'];receipt=r['receipt'];allow=a.can_effect(s.p,iid,pre)==0
   if result=='effect_committed':
    # Native rule uses actual pre-state, nonzero force and >=100 mm displacement, not target arrival alone.
    delta=prev['bodies'][3]['pose'][2]-prev['effect_baseline_z']
    ck(allow and prev['force_steps']>0 and delta>=100,'physical proof before receipt',tick,delta)
    ck(a.commit_effect(s.p,iid,pre,receipt)==0,'effect receipt committed once',tick)
    ck(receipt not in last_effect_receipts,'unique physical receipt across tasks',tick);last_effect_receipts.add(receipt)
    effects.append({'tick':tick,'id':iid,'receipt':receipt,'delta_mm':delta})
   elif result=='denied_permission_or_arrival':ck(not allow,'effect permission denied',tick)
   elif result=='denied_physical_proof':
    delta=prev['bodies'][3]['pose'][2]-prev['effect_baseline_z']
    ck(allow and (prev['force_steps']==0 or delta<100),'effect insufficient physical proof',tick,delta)
  ck(r['schedule']==sched(s),'scheduler exact state',tick,{'actual':sched(s),'native':r['schedule']})
  for tr in r['tasks']:
   ck(tr['navigation']==task(s,tr['id']) and tr['effect']==effect(s,tr['id']),'same task navigation+effect state',tick)
  ck(r['scheduler_after']==sha(s.save()),'after scheduler SHA',tick)
  prev=r
 final=(directory/'route.bin').read_bytes()
 ck(s.save()==final,'final exact scheduler checkpoint',-1)
 reopened=a.state();ck(reopened.load(final)==0 and reopened.save()==final,'separate native checkpoint reopen',-1)
 return {'scope':'actual W142 D independent C ABI replay + analytic observed-only geometry and receipt physics, no production claim','checks':checks,'failures':fails,'decisions':decisions,'moves':moves,'wait':wait,'blocked':blocks,'geometry_cells':cells,'geometry_mismatches':mismatch,'final_schedule':sched(s),'final_tasks':rows[-1]['tasks'],'consultations':consults,'effect_commits':effects,'trace_sha256':sha((directory/'trace.jsonl').read_bytes()),'route_sha256':sha(final),'grid_count':len(grids),'steps':steps}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--directory',type=pathlib.Path,required=True);p.add_argument('--manifest',type=pathlib.Path,required=True);p.add_argument('--command',type=pathlib.Path,required=True);p.add_argument('--lib',type=pathlib.Path,default=HERE/'liblivs_route_r15.so');p.add_argument('--out',type=pathlib.Path,required=True);args=p.parse_args()
 r=audit(args.directory,args.manifest,args.command,args.lib);jwrite(args.out,r);print(json.dumps({k:v for k,v in r.items() if k!='steps'},ensure_ascii=False));raise SystemExit(bool(r['failures']))
