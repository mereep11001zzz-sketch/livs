"""Independent bound occurrence/clock/actual two-box D replay, CPU only."""
import argparse,pathlib,json,math,ctypes as c
import numpy as np
from verify_frontier_r18 import API,sha,jwrite,TemporalOracle,oracle,md,U,I
from verify_scheduler import task,effect,sched
from verify_clock import clock,window
from verify_occurrence import setocc,occ,expected_q,MONTHS
from verify_binding import binding,begin
from geometry_observation import fixture,observe
HERE=pathlib.Path(__file__).resolve().parent;QDAY=86400*185
def independent_civil(q,offset):
 day,inside=divmod(q+offset*60*185,QDAY);yr,ord=divmod(day,365);m=1
 while ord>=MONTHS[m-1]:ord-=MONTHS[m-1];m+=1
 sec,sub=divmod(inside,185);h,rem=divmod(sec,3600);mi,se=divmod(rem,60);return [2301+yr,m,ord+1,h,mi,se,sub]
def round_cpp(x):return math.floor(x+.5) if x>=0 else math.ceil(x-.5)
def audit(directory,manifest,command,lib):
 rows=[json.loads(x) for x in (directory/'trace.jsonl').read_text().splitlines()]
 origin_q=rows[0]['clock'][3];meta=json.loads((directory/'grids/meta.json').read_text());w,d=meta['width'],meta['depth'];origin=(meta['origin_x'],meta['origin_z']);fix=fixture(manifest)
 cmds=[line.split() for line in command.read_text().splitlines() if line.strip() and not line.startswith('#')]
 configs={};perms={}
 for t in cmds:
  if t[0]=='auth' and t[6]=='T':configs.setdefault(int(t[5]),list(map(int,t[7:])))
  if t[0]=='auth' and t[6]=='G':perms.setdefault(int(t[5]),list(map(int,t[7:])))
 a=API(lib);s=a.state();assert a.clock_bind(s.p,0,origin_q)==0
 prev=None;checks=0;fails=[];decisions=feedbacks=moves=wait=blocks=cells=mismatch=0;grids={};temporal=TemporalOracle(w,d);steps=[];commits=[];bookings=[];begins=[];releases=[];stales=[];records={};pending=None;max_step=0.;hold=0
 def ck(ok,label,t,detail=None):
  nonlocal checks
  checks+=1
  if not ok:fails.append({'tick':t,'check':label,'detail':detail})
 def cell(p):return ((p[0]-origin[0])//50,(p[1]-origin[1])//50)
 def body(row,obj):return row['bodies'][3 if obj==101 else 4]['pose']
 def distance(row,obj):
  b=body(row,obj);liv=row['bodies'][2]['pose'];return math.hypot(b[0]-liv[0],b[2]-liv[2])
 def tup(i):return records[i]['tuple']
 for r in rows:
  tick=r['tick'];pre=tick-1;action=r['action'];result=r['result'];iid=r['task_id'];e=r.get('route');q=origin_q+24*tick
  ck(r['venue_civil']==independent_civil(q,120) and r['viewer_civil']==independent_civil(q,-180),'local/calendar display independent',tick)
  dup=prev is not None and tick==prev['tick']
  if dup:
   before=sha(s.save())
   if action=='stale_bound':
    if r['receipt']:
     rc=a.commit_bound(s.p,iid,tick,*tup(iid),r['baseline_receipt'],r['receipt'])
    else:rc=a.release_bound(s.p,iid,tick,*tup(iid))
    ck(rc==r['api_rc'] and rc!=0 and sha(s.save())==before,'exact stale bound receipt/release API denial',tick);stales.append({'tick':tick,'id':iid,'receipt':r['receipt'],'rc':rc,'hold':hold})
   ck(r['clock']==clock(s) and r['schedule']==sched(s) and r['player']==prev['player'] and r['bodies']==prev['bodies'],'denied request no clock or physics mutation',tick)
   ck(r['tasks']==prev['tasks'] and r['hold']==hold,'denied request no binding/booking/hold mutation',tick)
   prev=r;continue
  ck(r['scheduler_before']==sha(s.save()),'before scheduler state SHA',tick)
  ck(clock(s)==[1,pre,origin_q+24*pre,origin_q],'prior clock exact',tick)
  pose=r['bodies'][2]['pose'];ck(r['physical_player_id']==r['bodies'][2]['id']=='liv:w131-aya' and abs(pose[0]-r['player'][0])<=.5 and abs(pose[2]-r['player'][1])<=.5,'same entity authoritative physical pose',tick)
  if prev:
   dist=math.hypot(pose[0]-prev['bodies'][2]['pose'][0],pose[2]-prev['bodies'][2]['pose'][2]);max_step=max(max_step,dist);ck(dist<=50,'finite actual physical displacement',tick,dist)
  advanced=False
  if action=='task':
   i,obj,grant,lease,gx,gz,priority,future,duration=configs[pre];target=(gx,gz);tt=(obj,grant,lease)
   ck(i==iid and (r['object_id'],r['grant_id'],r['lease_epoch'])==tt,'actual stable tuple input',tick)
   ck(s.set_task(i,target,target,0,9000,500,100)==0 and a.set_priority(s.p,i,1,priority,0)==0 and a.set_effect(s.p,i,1)==0,'task+priority configuration',tick)
   op=[2302,1,1,0,0,0] if future else [2301,12,31,23,58,0];cl=[2302,1,1,0,4 if future else 0,0]
   ck(setocc(s,i,i+100000,op,cl,0 if future else 1,24*duration,0 if future else 2880,resource=obj)==0 and a.set_binding(s.p,i,*tt)==0,'immutable civil occurrence and binding',tick)
   records[i]={'tuple':tt,'target':target,'priority':priority,'open':expected_q(op,120),'close':expected_q(cl,120),'grace':0 if future else 2880,'credit':0,'baseline':None,'booked':False,'permit':False,'completed':False,'contact':0,'force':0}
  elif action=='permission':
   i,rev,allow=perms[pre];assert i==iid;rc=a.set_effect_permission(s.p,i,rev,allow);ck(rc==r['api_rc'],'permission revision API replay',tick)
   if rc==0:records[i]['permit']=bool(allow)
  elif action=='booking':
   x=records[iid];rc=a.book_bound(s.p,iid,pre,*tup(iid));ck(rc==r['api_rc'],'calendar booking exact API replay',tick)
   if rc==0:
    ck(x['open']<=origin_q+24*pre<x['close'] and x['permit'],'booking independent absolute admission window',tick)
    x['booked']=True;bookings.append({'tick':tick,'id':iid,'hold_before':hold})
  elif action=='schedule':
   if pending is None:
    priorhold=hold;ck(a.select(s.p,pre)==0,'scheduler selection',tick)
    if priorhold:ck(sched(s)[0]==priorhold and result=='held_no_navigation','same Liv physical hold blocks navigation',tick)
   if e and e['decision']:
    dc=e['decision_tick'];dr=tuple(e['direction']);target=records[iid]['target'];key=e['grid_hash'];decisions+=1
    if key not in grids:grids[key]=(directory/'grids'/(key+'.bin')).read_bytes()
    obs=grids[key];cells+=len(obs);ck(len(obs)==w*d and sha(obs)==key,'raw grid SHA/shape',tick)
    expected,occluded,_=observe(meta,fix,prev,e['eye'],e['heading']);ar=np.frombuffer(obs,dtype=np.uint8);mm=int(np.sum(expected!=ar));mismatch+=mm
    ck(mm==0,'independent two-object LOS geometry',tick,mm);ck(int(np.sum(ar!=2))==e['known'] and occluded==e['occluded'],'visibility counts',tick)
    ck(np.max(np.abs(np.asarray(e['eye'])-np.asarray(prev['bodies'][2]['pose'][:3])))<1e-8,'actual previous eye pose',tick)
    m,failed=temporal.observe(dc,obs);rc,p=s.decide(dc,e['from'],target,w,d,obs,origin,50);ck(rc==0 and p==dr,'same CPU C ABI route proposal',tick)
    yes,kind=oracle(w,d,m,cell(e['from']),cell(target),failed,dr);ck(yes,'independent route shortest/frontier rationale',tick,kind)
    temporal.proposal(cell(e['from']),dr);pending=(iid,dc,dr,tuple(e['from']))
   if e and e['feedback']:
    dc=e['decision_tick'];dr=tuple(e['direction']);commit=e['committed'];progress=e['progress_mm'];target=records[iid]['target'];feedbacks+=1
    ck(pending==(iid,dc,dr,tuple(e['from'])),'same pending intent and task',tick)
    if dr!=(0,0):
     ck(a.clock_sync(s.p,tick)==0,'actual completion time before feedback',tick);advanced=True;ck(not commit or r['planned_cell']==e['to'],'actual physical cell receipt',tick)
    ck(progress==(md(e['from'],target)-md(e['to'],target) if commit else 0),'actual route progress',tick)
    ck(s.feedback(dc,dr,commit,progress)==0,'CPU feedback replay',tick)
    temporal.feedback(dc,cell(e['from']),dr,commit);pending=None
    if dr==(0,0):wait+=1
    elif commit:moves+=1
    else:blocks+=1
    steps.append({'task':iid,'decision_tick':dc,'completion_tick':tick,'from':e['from'],'to':e['to'],'committed':commit})
  elif action=='begin':
   x=records[iid];box=body(prev,tup(iid)[0]);pos=[round_cpp(z) for z in box[:3]];baseline=r['baseline_receipt']
   ready=pending is None and task(s,iid)[1]==4 and math.hypot(prev['bodies'][2]['pose'][0]-x['target'][0],prev['bodies'][2]['pose'][2]-x['target'][1])<=25.000001 and distance(prev,tup(iid)[0])<=600.000001 and prev['player_speed_mm_s']<=50.000001
   if result=='object_bound':
    ck(not hold and x['booked'] and x['permit'] and x['open']<=origin_q+24*pre<x['close'],'independent booked and physically free start',tick)
    ck(ready and begin(s,iid,pre,tup(iid),pos,baseline)==0,'actual measured baseline bound',tick)
    hold=iid;x['baseline']=box.copy();x['token']=baseline;x['contact']=x['force']=0
    begins.append({'tick':tick,'id':iid,'object':tup(iid)[0],'baseline':baseline,'pose':box})
   elif r['api_rc']!=-100:
    b=sha(s.save());rc=begin(s,iid,pre,tup(iid),pos,baseline);ck(rc==r['api_rc'] and rc!=0 and sha(s.save())==b,'blocked physical begin exact no mutation',tick)
   else:ck(result=='denied_readiness_or_grant' and not hold,'native physical readiness denial',tick)
  elif action=='effect_step':
   x=records[iid];rc=a.can_bound(s.p,iid,pre,*tup(iid));ck(rc==r['api_rc'],'bound prephysical grant check',tick)
   if result=='physical_effect_step':
    ck(hold==iid and rc==0 and distance(prev,tup(iid)[0])<=600.0001,'physical action owns exact Liv hold/object',tick)
    credit=int((r['cmd_vx']!=0 or r['cmd_vz']!=0) and math.hypot(pose[0]-prev['bodies'][2]['pose'][0],pose[2]-prev['bodies'][2]['pose'][2])>.001)
    ck(credit==r['effect_credit'],'actual displacement credit',tick)
    pair=0 if tup(iid)[0]==101 else 2
    x['contact']+=int(bool(r['pair_contacts'][pair] or r['pair_contacts'][pair+1]));x['force']+=int(bool(r['cmd_vx'] or r['cmd_vz']));x['credit']+=24*credit
    ck(a.bound_step(s.p,iid,pre,*tup(iid),credit)==0,'bound physical result replay',tick)
   else:ck(r['cmd_vx']==r['cmd_vz']==r['effect_credit']==0,'denied/unready no action input',tick)
  elif action=='commit':
   x=records[iid];rc=a.can_bound(s.p,iid,pre,*tup(iid));b=binding(s,iid)[0]
   if result=='effect_committed':
    old=x['baseline'];box=body(prev,tup(iid)[0]);delta=math.hypot(box[0]-old[0],box[2]-old[2]);ck(rc==0 and r['baseline_receipt']==x['token'] and x['contact']>0 and x['force']>0 and delta>=100 and distance(prev,tup(iid)[0])<=600.0001 and x['credit']>=window(s,iid)[2],'own-object postbaseline contact+duration physical proof',tick,delta)
    ck(a.commit_bound(s.p,iid,pre,*tup(iid),r['baseline_receipt'],r['receipt'])==0,'bound receipt once',tick)
    x['completed']=True;commits.append({'tick':tick,'id':iid,'object':tup(iid)[0],'receipt':r['receipt'],'baseline':x['token'],'postbaseline_delta_mm':delta,'contact_steps':x['contact'],'force_steps':x['force'],'credit':x['credit']})
   elif result=='denied_binding_grant_or_baseline':ck(rc!=0 or r['baseline_receipt']!=b[3],'wrong binding/old baseline denied',tick)
   elif result=='denied_duration':ck(x['credit']<window(s,iid)[2],'own-object insufficient duration',tick)
   elif result=='denied_physical_proof':
    if x['baseline']:
     box=body(prev,tup(iid)[0]);old=x['baseline'];delta=math.hypot(box[0]-old[0],box[2]-old[2])
     if x['force'] and x['contact'] and delta>=100 and distance(prev,tup(iid)[0])<=600.0001:
      before=sha(s.save());rr=a.commit_bound(s.p,iid,pre,*tup(iid),r['baseline_receipt'],r['receipt']);ck(rr!=0 and sha(s.save())==before,'physical proof supplied but receipt duplicate/refused',tick)
  elif action=='release':
   rc=a.release_bound(s.p,iid,pre,*tup(iid));ck(rc==r['api_rc'],'explicit exact release result',tick)
   if rc==0:ck(hold==iid,'release current object hold only',tick);hold=0;releases.append({'tick':tick,'id':iid})
  if not advanced:ck(a.clock_sync(s.p,tick)==0,'actual clock sync',tick)
  ck(r['clock']==clock(s)==[1,tick,q,origin_q],'clock exact integer quantum',tick)
  ck(r['schedule']==sched(s) and r['hold']==hold,'scheduler/physical hold state exact',tick)
  for p in r['tasks']:
   i=p['id'];x=records[i];bb,pp=binding(s,i)
   ck(p['navigation']==task(s,i) and p['effect']==effect(s,i) and p['window']==window(s,i) and p['occurrence']==occ(s,i) and p['binding']==bb and p['start_pose_mm']==pp,'all independent task+binding states exact',tick)
   ck(p['window'][6]==x['credit'] and p['binding'][8]==int(x['booked']) and p['binding'][4]==int(hold==i) and p['effect'][3]==int(x['completed']),'independent booked/hold/duration/completion ledger',tick)
   if x['baseline'] is not None:ck(p['baseline_pose']==x['baseline'] and p['force_steps']==x['force'] and p['target_contact_steps']==x['contact'],'measured exact baseline/own contact counters',tick)
  ck(r['scheduler_after']==sha(s.save()),'after scheduler state SHA',tick);prev=r
 final=(directory/'route.bin').read_bytes();ck(s.save()==final,'actual save exact',-1);q=a.state();ck(q.load(final)==0 and q.save()==final,'independent checkpoint reopen',-1)
 return {'checks':checks,'failures':fails,'decisions':decisions,'feedbacks':feedbacks,'moves':moves,'wait':wait,'blocked':blocks,'geometry_cells':cells,'geometry_mismatches':mismatch,'max_physical_step_mm':max_step,'bookings':bookings,'begins':begins,'commits':commits,'releases':releases,'stale_denials':stales,'final_clock':clock(s),'final_hold':hold,'final_tasks':rows[-1]['tasks'],'route_sha256':sha(final),'trace_sha256':sha((directory/'trace.jsonl').read_bytes()),'steps':steps}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--directory',type=pathlib.Path,required=True);p.add_argument('--manifest',type=pathlib.Path,required=True);p.add_argument('--command',type=pathlib.Path,required=True);p.add_argument('--lib',type=pathlib.Path,default=HERE/'liblivs_route_r18.so');p.add_argument('--out',type=pathlib.Path,required=True);args=p.parse_args()
 r=audit(args.directory,args.manifest,args.command,args.lib);jwrite(args.out,r);print(json.dumps({k:v for k,v in r.items() if k not in ('steps','final_tasks')},ensure_ascii=False));raise SystemExit(bool(r['failures']))
