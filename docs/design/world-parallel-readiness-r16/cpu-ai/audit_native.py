"""R16 native multi-physical-tick replay, independent clock/visibility and quantized intent receipt."""
import argparse,json,pathlib,math,ctypes as c
import numpy as np
from verify_frontier_r16 import API,sha,jwrite,TemporalOracle,oracle,md,U,I
from verify_scheduler import task,effect,sched
from verify_clock import clock,window
from geometry_observation import fixture,observe
HERE=pathlib.Path(__file__).resolve().parent
QDAY=86400*185;QORIGIN=QDAY-1850
def audit(directory,manifest,command,lib):
 rows=[json.loads(x) for x in (directory/'trace.jsonl').read_text().splitlines()]
 meta=json.loads((directory/'grids/meta.json').read_text());w,d=meta['width'],meta['depth'];origin=(meta['origin_x'],meta['origin_z']);fix=fixture(manifest)
 cmds=[line.split() for line in command.read_text().splitlines() if line.strip() and not line.startswith('#')]
 a=API(lib);s=a.state();assert a.clock_bind(s.p,0,QORIGIN)==0
 configs={};perms={}
 for t in cmds:
  if t[0]=='auth' and t[6]=='T':configs.setdefault(int(t[5]),list(map(int,t[7:])))
  if t[0]=='auth' and t[6]=='G':perms.setdefault(int(t[5]),list(map(int,t[7:])))
 prev=None;checks=0;fail=[];decisions=feedbacks=moves=wait=blocks=cells=mismatch=0;grids={};mem=TemporalOracle(w,d);steps=[];effects=[];id=0;goal=None;pending=None;max_step_mm=0.0;credited_q=0;reserved=False;permission=False;close_q=0;boundary_ticks=[]
 def ck(ok,label,t,detail=None):
  nonlocal checks
  checks+=1
  if not ok:fail.append({'tick':t,'check':label,'detail':detail})
 def cell(p):return ((p[0]-origin[0])//50,(p[1]-origin[1])//50)
 for r in rows:
  tick=r['tick'];pre=tick-1;action=r['action'];result=r['result'];e=r.get('route')
  dup=prev is not None and tick==prev['tick']
  if dup:
   ck(r['clock']==clock(s) and r['schedule']==sched(s) and r['player']==prev['player'],'denied/duplicate no authority clock or pose change',tick)
   ck(r['task']==prev['task'] and r['effect']==prev['effect'] and r['window']==prev['window'],'denied/duplicate no task mutation',tick);prev=r;continue
  ck(r['scheduler_before']==sha(s.save()),'before state SHA',tick)
  ck(clock(s)[1]==pre and clock(s)[2]==QORIGIN+24*pre,'exact prior world quantum',tick)
  ck(r['physical_player_id']=='liv:w131-aya' and r['bodies'][2]['id']=='liv:w131-aya','same entity ID',tick)
  pose=r['bodies'][2]['pose']
  if prev is not None:
   displacement=math.hypot(pose[0]-prev['bodies'][2]['pose'][0],pose[2]-prev['bodies'][2]['pose'][2]);max_step_mm=max(max_step_mm,displacement)
   ck(displacement<=50,'finite per-tick physical displacement no grid teleport',tick,displacement)
  ck(abs(pose[0]-r['player'][0])<=.5 and abs(pose[2]-r['player'][1])<=.5,'actual body pose to authority display projection',tick)
  advanced=False
  if action=='task':
   id,gx,gz,op,cl,duration=configs[pre];goal=(gx,gz)
   ck(s.set_task(id,goal,goal,0,9000,500,100)==0,'immutable task',tick)
   ck(a.set_priority(s.p,id,1,50,1)==0 and a.set_effect(s.p,id,1)==0,'priority/effect setup',tick)
   close_q=QORIGIN+24*cl;ck(a.set_window(s.p,id,QORIGIN+24*op,close_q,24*duration,71)==0,'world time window and resource',tick)
  elif action=='permission':
   rev,allow=perms[pre];code=a.set_effect_permission(s.p,id,rev,allow)
   ck((code==0)==(result=='updated'),'permission revision outcome',tick)
   if code==0:
    permission=bool(allow)
    if not permission:reserved=False
  elif action=='schedule':
   if pending is None:
    ck(a.select(s.p,pre)==0,'world window scheduler',tick)
   if e and e['decision']:
    dc=e['decision_tick'];assert dc==pre
    dr=tuple(e['direction']);key=e['grid_hash'];decisions+=1
    if key not in grids:grids[key]=(directory/'grids'/(key+'.bin')).read_bytes()
    obs=grids[key];cells+=len(obs);ck(len(obs)==w*d and sha(obs)==key,'raw grid hash/length',tick)
    expected,occ,_=observe(meta,fix,prev,e['eye'],e['heading']);ar=np.frombuffer(obs,dtype=np.uint8)
    mm=int(np.sum(expected!=ar));mismatch+=mm;ck(mm==0,'independent continuous eye LOS geometry',tick,mm)
    ck(int(np.sum(ar!=2))==e['known'] and occ==e['occluded'],'observed counts',tick)
    ck(np.max(np.abs(np.asarray(e['eye'])-np.asarray(prev['bodies'][2]['pose'][:3])))<1e-8,'eye prior continuous authoritative body',tick)
    m,failed=mem.observe(dc,obs)
    rc,p=s.decide(dc,e['from'],goal,w,d,obs,origin,50);ck(rc==0 and p==dr,'actual C ABI proposal replay',tick)
    ok,kind=oracle(w,d,m,cell(e['from']),cell(goal),failed,dr);ck(ok,'independent known/frontier route optimality',tick,kind)
    mem.proposal(cell(e['from']),dr);pending=(dc,dr,tuple(e['from']))
   if e and e['feedback']:
    dc=e['decision_tick'];dr=tuple(e['direction']);commit=e['committed'];progress=e['progress_mm'];feedbacks+=1
    ck(pending==(dc,dr,tuple(e['from'])),'feedback same original pending intent',tick)
    # Moving feedback occurs after physical state clock_sync. Immediate WAIT receipt before physical tick.
    if dr!=(0,0):
     ck(a.clock_sync(s.p,tick)==0,'moving physical completion clock sync before feedback',tick);advanced=True
     ck(not commit or r['planned_cell']==e['to'],'actual physical cell, no teleport receipt',tick)
    ck(progress==(md(e['from'],goal)-md(e['to'],goal) if commit else 0),'actual route progress',tick)
    ck(s.feedback(dc,dr,commit,progress)==0,'actual C ABI feedback',tick)
    mem.feedback(dc,cell(e['from']),dr,commit);pending=None
    if dr==(0,0):wait+=1
    elif commit:moves+=1
    else:blocks+=1
    steps.append({'decision_tick':dc,'completion_tick':tick,'from':e['from'],'to':e['to'],'committed':commit,'direction':dr})
  elif action=='effect_begin':
   if result=='reserved':ck(a.begin_effect(s.p,id,pre)==0,'actual reservation',tick);reserved=True
   else:ck(r['window'][4]==window(s,id)[4],'denied begin no reservation mutation',tick)
  elif action=='effect_step':
   if result=='physical_effect_step':
    credit=int(r['cmd_vz']!=0 and math.hypot(pose[0]-prev['bodies'][2]['pose'][0],pose[2]-prev['bodies'][2]['pose'][2])>0.001)
    ck(credit==r['effect_credit'],'independent actual displacement duration credit',tick)
    ck(a.effect_step(s.p,id,pre,credit)==0,'effect duration actual committed step',tick);credited_q+=24*credit
   else:ck(r['cmd_vz']==0 and r['effect_credit']==0,'denied effect no input or duration',tick)
  elif action=='effect_commit':
   if result=='effect_committed':
    delta=prev['bodies'][3]['pose'][2]-prev['effect_baseline_z']
    ck(prev['contact_steps']>0 and prev['force_steps']>0 and delta>=100 and prev['window'][6]>=prev['window'][2],'physical contact+duration proof',tick,delta)
    ck(a.commit_effect(s.p,id,pre,r['receipt'])==0,'effect unique receipt',tick);reserved=False;effects.append({'tick':tick,'id':id,'receipt':r['receipt'],'delta_mm':delta,'duration_q':prev['window'][6]})
   elif result=='denied_duration':ck(window(s,id)[6]<window(s,id)[2],'insufficient duration independent denial',tick)
  if not advanced:ck(a.clock_sync(s.p,tick)==0,'clock sync once physical tick',tick)
  ck(r['clock']==clock(s)==[1,tick,QORIGIN+24*tick,QORIGIN],'clock exact',tick)
  ck(r['schedule']==sched(s),'scheduler state exact',tick)
  if close_q and QORIGIN+24*tick>=close_q:reserved=False
  if (QORIGIN+24*pre)//QDAY!=(QORIGIN+24*tick)//QDAY:boundary_ticks.append(tick)
  if id:
   ck(r['task']==task(s,id) and r['effect']==effect(s,id) and r['window']==window(s,id),'task/window/effect exact',tick)
   ck(r['window'][6]==credited_q and r['window'][4]==int(reserved),'independent executed duration and reservation ledger',tick,{'q':credited_q,'reserved':reserved})
  ck(r['scheduler_after']==sha(s.save()),'after scheduler SHA',tick)
  prev=r
 final=(directory/'route.bin').read_bytes();ck(s.save()==final,'final exact scheduler checkpoint',-1)
 q=a.state();ck(q.load(final)==0 and q.save()==final,'independent checkpoint reopen',-1)
 return {'checks':checks,'failures':fail,'decisions':decisions,'feedbacks':feedbacks,'moves':moves,'wait':wait,'blocked':blocks,'geometry_cells':cells,'geometry_mismatches':mismatch,'max_physical_step_mm':max_step_mm,'independent_duration_q':credited_q,'day_boundary_ticks':boundary_ticks,'final_clock':clock(s),'final_task':task(s,id) if id else [],'final_window':window(s,id) if id else [],'final_effect':effect(s,id) if id else [],'effect_commits':effects,'trace_sha256':sha((directory/'trace.jsonl').read_bytes()),'route_sha256':sha(final),'steps':steps}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--directory',type=pathlib.Path,required=True);p.add_argument('--manifest',type=pathlib.Path,required=True);p.add_argument('--command',type=pathlib.Path,required=True);p.add_argument('--lib',type=pathlib.Path,default=HERE/'liblivs_route_r16.so');p.add_argument('--out',type=pathlib.Path,required=True);a=p.parse_args()
 r=audit(a.directory,a.manifest,a.command,a.lib);jwrite(a.out,r);print(json.dumps({k:v for k,v in r.items() if k!='steps'},ensure_ascii=False));raise SystemExit(bool(r['failures']))
