"""R17 native multi-physical-tick replay, independent clock/visibility and quantized intent receipt."""
import argparse,json,pathlib,math,ctypes as c
import numpy as np
from verify_frontier_r17 import API,sha,jwrite,TemporalOracle,oracle,md,U,I
from verify_scheduler import task,effect,sched
from verify_clock import clock,window
from verify_occurrence import occ,setocc,expected_q,civil,MONTHS
from geometry_observation import fixture,observe
HERE=pathlib.Path(__file__).resolve().parent
QDAY=86400*185
def independent_civil(q,offset):
 day,inside=divmod(q+offset*60*185,QDAY)
 yr,ordinal=divmod(day,365);m=1
 while ordinal>=MONTHS[m-1]:ordinal-=MONTHS[m-1];m+=1
 sec,sub=divmod(inside,185);h,rem=divmod(sec,3600);mi,se=divmod(rem,60)
 return [2301+yr,m,ordinal+1,h,mi,se,sub]
def audit(directory,manifest,command,lib):
 rows=[json.loads(x) for x in (directory/'trace.jsonl').read_text().splitlines()];QORIGIN=rows[0]['clock'][3]
 meta=json.loads((directory/'grids/meta.json').read_text());w,d=meta['width'],meta['depth'];origin=(meta['origin_x'],meta['origin_z']);fix=fixture(manifest)
 cmds=[line.split() for line in command.read_text().splitlines() if line.strip() and not line.startswith('#')]
 a=API(lib);s=a.state();assert a.clock_bind(s.p,0,QORIGIN)==0
 configs={};perms={}
 for t in cmds:
  if t[0]=='auth' and t[6]=='T':configs.setdefault(int(t[5]),list(map(int,t[7:])))
  if t[0]=='auth' and t[6]=='G':perms.setdefault(int(t[5]),list(map(int,t[7:])))
 prev=None;checks=0;fail=[];decisions=feedbacks=moves=wait=blocks=cells=mismatch=0;grids={};mem=TemporalOracle(w,d);steps=[];effects=[];id=0;goal=None;pending=None;max_step_mm=0.0;credited_q=0;reserved=False;permission=False;close_q=0;open_q=0;completion_q=0;policy=0;admitted=False;boundary_ticks=[];civil_boundaries=[];late_denials=0
 def ck(ok,label,t,detail=None):
  nonlocal checks
  checks+=1
  if not ok:fail.append({'tick':t,'check':label,'detail':detail})
 def cell(p):return ((p[0]-origin[0])//50,(p[1]-origin[1])//50)
 for r in rows:
  tick=r['tick'];pre=tick-1;action=r['action'];result=r['result'];e=r.get('route')
  dup=prev is not None and tick==prev['tick']
  q=QORIGIN+24*tick
  ck(r['venue_civil']==independent_civil(q,r['venue_offset_minutes']) and r['viewer_civil']==independent_civil(q,r['viewer_offset_minutes']),'independent local venue/viewer display',tick)
  ck(civil(a,q,r['venue_offset_minutes'])==(0,r['venue_civil']) and civil(a,q,r['viewer_offset_minutes'])==(0,r['viewer_civil']),'C ABI local civil conversion',tick)
  if prev is not None and not dup and prev['venue_civil'][:3]!=r['venue_civil'][:3]:civil_boundaries.append({'tick':tick,'before':prev['venue_civil'],'after':r['venue_civil'],'viewer':r['viewer_civil']})
  if dup:
   ck(r['clock']==clock(s) and r['schedule']==sched(s) and r['player']==prev['player'],'denied/duplicate no authority clock or pose change',tick)
   ck(r['task']==prev['task'] and r['effect']==prev['effect'] and r['window']==prev['window'] and r['occurrence']==prev['occurrence'],'denied/duplicate no task/occurrence mutation',tick)
   if result=='late_begin_denied_existing_only':
    b=s.save();ck(q>=close_q and reserved and a.begin_effect(s.p,id,tick)!=0 and s.save()==b,'existing admitted reservation not a new admission',tick);late_denials+=1
   prev=r;continue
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
   id,oid,gx,gz,future,policy,duration,grace=configs[pre];goal=(gx,gz)
   ck(s.set_task(id,goal,goal,0,9000,500,100)==0,'immutable task',tick)
   ck(a.set_priority(s.p,id,1,50,1)==0 and a.set_effect(s.p,id,1)==0,'priority/effect setup',tick)
   op=[2302,1,1,0,0,0] if future else [2301,12,31,23,58,0];cl=[2302,1,1,0,2 if future else 0,0]
   open_q=expected_q(op,120);close_q=expected_q(cl,120);completion_q=close_q+24*grace
   ck(setocc(s,id,oid,op,cl,policy,24*duration,24*grace)==0,'immutable civil occurrence and resource',tick)
   ck(occ(s,id)==[oid,1,1,open_q,close_q,policy,24*grace,0],'independent civil->absolute q',tick)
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
    expected,occluded,_=observe(meta,fix,prev,e['eye'],e['heading']);ar=np.frombuffer(obs,dtype=np.uint8)
    mm=int(np.sum(expected!=ar));mismatch+=mm;ck(mm==0,'independent continuous eye LOS geometry',tick,mm)
    ck(int(np.sum(ar!=2))==e['known'] and occluded==e['occluded'],'observed counts',tick)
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
   if result=='reserved':
    ck(open_q<=QORIGIN+24*pre<close_q and a.begin_effect(s.p,id,pre)==0,'actual reservation only in admission window',tick);reserved=True;admitted=True
   else:
    ck(r['window'][4]==window(s,id)[4],'denied begin no reservation mutation',tick)
    if QORIGIN+24*pre>=close_q:
     b=s.save();ck(a.begin_effect(s.p,id,pre)!=0 and s.save()==b,'new late reservation refused',tick);late_denials+=1
  elif action=='effect_step':
   if result=='physical_effect_step':
    qpre=QORIGIN+24*pre
    ck(reserved and permission and (qpre<close_q or (policy==1 and admitted and qpre<completion_q)),'existing-only authorized physical effect time',tick)
    credit=int(r['cmd_vz']!=0 and math.hypot(pose[0]-prev['bodies'][2]['pose'][0],pose[2]-prev['bodies'][2]['pose'][2])>0.001)
    ck(credit==r['effect_credit'],'independent actual displacement duration credit',tick)
    ck(a.effect_step(s.p,id,pre,credit)==0,'effect duration actual committed step',tick);credited_q+=24*credit
   else:ck(r['cmd_vz']==0 and r['effect_credit']==0,'denied effect no input or duration',tick)
  elif action=='effect_commit':
   if result=='effect_committed':
    qpre=QORIGIN+24*pre
    ck(reserved and admitted and permission and (qpre<close_q or (policy==1 and qpre<completion_q)),'existing-only final receipt time',tick)
    delta=prev['bodies'][3]['pose'][2]-prev['effect_baseline_z']
    ck(prev['contact_steps']>0 and prev['force_steps']>0 and delta>=100 and prev['window'][6]>=prev['window'][2],'physical contact+duration proof',tick,delta)
    ck(a.commit_effect(s.p,id,pre,r['receipt'])==0,'effect unique receipt',tick);reserved=False;effects.append({'tick':tick,'id':id,'receipt':r['receipt'],'delta_mm':delta,'duration_q':prev['window'][6]})
   elif result=='denied_duration':ck(window(s,id)[6]<window(s,id)[2],'insufficient duration independent denial',tick)
  if not advanced:ck(a.clock_sync(s.p,tick)==0,'clock sync once physical tick',tick)
  ck(r['clock']==clock(s)==[1,tick,QORIGIN+24*tick,QORIGIN],'clock exact',tick)
  ck(r['schedule']==sched(s),'scheduler state exact',tick)
  if close_q and QORIGIN+24*tick>=(completion_q if policy and admitted and reserved else close_q):reserved=False
  if (QORIGIN+24*pre)//QDAY!=(QORIGIN+24*tick)//QDAY:boundary_ticks.append(tick)
  if id:
   ck(r['task']==task(s,id) and r['effect']==effect(s,id) and r['window']==window(s,id) and r['occurrence']==occ(s,id),'task/window/effect/occurrence exact',tick)
   ck(r['window'][6]==credited_q and r['window'][4]==int(reserved) and r['occurrence'][7]==int(admitted),'independent duration/reservation/admission ledger',tick,{'q':credited_q,'reserved':reserved})
  ck(r['scheduler_after']==sha(s.save()),'after scheduler SHA',tick)
  prev=r
 final=(directory/'route.bin').read_bytes();ck(s.save()==final,'final exact scheduler checkpoint',-1)
 q=a.state();ck(q.load(final)==0 and q.save()==final,'independent checkpoint reopen',-1)
 return {'checks':checks,'failures':fail,'decisions':decisions,'feedbacks':feedbacks,'moves':moves,'wait':wait,'blocked':blocks,'geometry_cells':cells,'geometry_mismatches':mismatch,'max_physical_step_mm':max_step_mm,'independent_duration_q':credited_q,'day_boundary_ticks':boundary_ticks,'venue_boundary':civil_boundaries,'late_begin_denials':late_denials,'final_occurrence':occ(s,id) if id else [],'final_clock':clock(s),'final_task':task(s,id) if id else [],'final_window':window(s,id) if id else [],'final_effect':effect(s,id) if id else [],'effect_commits':effects,'trace_sha256':sha((directory/'trace.jsonl').read_bytes()),'route_sha256':sha(final),'steps':steps}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--directory',type=pathlib.Path,required=True);p.add_argument('--manifest',type=pathlib.Path,required=True);p.add_argument('--command',type=pathlib.Path,required=True);p.add_argument('--lib',type=pathlib.Path,default=HERE/'liblivs_route_r17.so');p.add_argument('--out',type=pathlib.Path,required=True);a=p.parse_args()
 r=audit(a.directory,a.manifest,a.command,a.lib);jwrite(a.out,r);print(json.dumps({k:v for k,v in r.items() if k!='steps'},ensure_ascii=False));raise SystemExit(bool(r['failures']))
