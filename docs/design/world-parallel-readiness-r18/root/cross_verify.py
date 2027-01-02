"""Independent native trace reconciliation: all 3 actual moving bodies, input-only solver, time, grant receipts."""
from pathlib import Path
import csv,json,math,hashlib
from fractions import Fraction
from civil_oracle import local,instant,Q
P=Path(__file__).resolve().parent; B=P.parent
checks=[];fail=[]
def ck(n,b,detail=None):
 checks.append(dict(name=n,passed=bool(b),detail=detail))
 if not b:fail.append(n);print('FAIL',n,detail)
def load(p):return json.loads(p.read_text())
def rnd(v):return math.floor(v+.5) if v>=0 else math.ceil(v-.5)
def civil(q,offset):
 p=local(q,offset//60);s=Fraction(p[5]);i=int(s);return p[:5]+[i,int((s-i)*Q)]
cols=('x_mm','y_mm','z_mm','qx','qy','qz','qw')
pc=('pa_added','pa_persisted','pb_added','pb_persisted','ab_added','ab_persisted')
p={(r['case'],int(r['tick']),int(r['body'])):r for r in csv.DictReader((B/'cpu-physics/results/native-pose.csv').open()) if r['phase']=='continuous'}
pose=lambda n,t,b:tuple(float(p[n,t,b][k]) for k in cols)
dist=lambda a,b:math.hypot(a[0]-b[0],a[2]-b[2])
spec=load(P/'NATIVE-INPUT-CASES.json');result={};trace_by={}
for x in spec:
 n=x['name'];d=B/'contract/evidence'/n
 tr=[json.loads(s) for s in (d/'trace.jsonl').read_text().splitlines() if s.strip()]
 trace_by[n]=tr
 ledger=list(csv.DictReader((d/'render-ledger.tsv').open(),delimiter='\t'))
 end=x['ticks']
 adv=[];last=0
 for r in tr:
  if r['tick']!=last:adv.append(r);last=r['tick']
 ck(n+' actual advancing tick sequence',[r['tick'] for r in adv]==list(range(1,end+1)),end)
 pre={r['tick']:r for r in adv}
 ck(n+' independent input and all 3 poses exact per tick',all((float(p[n,r['tick'],0]['cmd_vx']),float(p[n,r['tick'],0]['cmd_vz']))==(r['cmd_vx'],r['cmd_vz']) and all(tuple(r['bodies'][i+2]['pose'])==pose(n,r['tick'],i) for i in range(3)) for r in adv),end*3)
 ck(n+' all 3 contact pair counts exact',all(tuple(r['pair_contacts'])==tuple(int(p[n,r['tick'],0][k]) for k in pc) for r in adv),end)
 ck(n+' ledger all 3 poses exact',all(tuple(float(r[f'body{b+2}_{k}']) for k in cols)==pose(n,int(r['tick']),b) for r in ledger for b in range(3)),len(ledger)*3)
 ck(n+' no-tick command zero',all(r['cmd_vx']==r['cmd_vz']==0 for i,r in enumerate(tr) if i and r['tick']==tr[i-1]['tick']))
 ck(n+' same entity & object identities',all(r['same_entity_player'] and r['physical_player_id']==r['bodies'][2]['id']=='liv:w131-aya' and r['bodies'][3]['id']=='object:r11-diagnostic-box' and r['bodies'][4]['id']=='object:r18-household-B' for r in tr))
 ck(n+' body projection exact',all(r['player']==[rnd(r['bodies'][2]['pose'][0]),rnd(r['bodies'][2]['pose'][2])] for r in tr))
 origin=tr[0]['clock'][3]
 ck(n+' exact common-clock ticks',all(r['clock']==[1,r['tick'],origin+24*r['tick'],origin] for r in tr))
 ck(n+' ledger exact local clocks',all(int(r['world_q'])==origin+24*int(r['tick']) and json.loads(r['venue_civil'])==civil(int(r['world_q']),int(r['venue_offset_minutes'])) and json.loads(r['viewer_civil'])==civil(int(r['world_q']),int(r['viewer_offset_minutes'])) for r in ledger))
 ck(n+' one physical hold',all(sum(bool(a['binding'][4]) for a in r['tasks'])<=1 and r['hold']==next((a['id'] for a in r['tasks'] if a['binding'][4]),0) for r in tr))
 ck(n+' immutable object/grant/lease/occurrence',all(all(a['binding'][:3]==z['binding'][:3] and a['occurrence'][:7]==z['occurrence'][:7] for z in tr[-1]['tasks'] if z['id']==a['id']) for r in tr for a in r['tasks']))
 events=[]
 for r in tr:
  if r['action'] not in ('begin','commit','release','booking'):continue
  t=r['tick'];a=next(z for z in r['tasks'] if z['id']==r['task_id']);b=a['binding'];ob=1 if b[0]==101 else 2
  events.append(dict(tick=t,action=r['action'],result=r['result'],task=a['id'],object=b[0],hold=r['hold'],receipt=r['receipt']))
  if r['action']=='begin' and r['result']=='object_bound':
   ck(n+' measured start pose '+str(t),tuple(a['baseline_pose'])==pose(n,t-1,ob) and a['start_pose_mm']==[rnd(v) for v in pose(n,t-1,ob)[:3]] and b[3]==r['baseline_receipt'] and b[4]==1)
  if r['action']=='commit' and r['result']=='effect_committed':
   ck(n+' real target proof '+str(t),b[5]==1 and b[6]==r['receipt'] and b[3]==r['baseline_receipt'] and a['target_contact_steps']>0 and a['force_steps']>0 and dist(pose(n,t-1,ob),a['baseline_pose'])>=100 and a['window'][6]>=a['window'][2])
   ck(n+' direct target contact since begin '+str(t),any(z['task_id']==a['id'] and z['action']=='effect_step' and z['result']=='physical_effect_step' and sum(z['pair_contacts'][(ob-1)*2:ob*2])>0 for z in adv if b[7]<z['tick']<t))
  if r['action']=='begin' and r['result']=='denied_existing_hold':
   ck(n+' no foreign hold or new baseline '+str(t),r['hold']!=a['id'] and not b[4] and not b[3])
  if r['action']=='commit' and r['result']!='effect_committed':
   ck(n+' denied did not create receipt '+str(t),not b[5] or b[6]!=r['receipt'] or b==next((v['binding'] for v in pre[t-1]['tasks'] if v['id']==a['id']),b))
  if r['action']=='release' and r['result']=='release_denied' and t>1:
   ck(n+' denied release leaves hold '+str(t),pre[t-1]['hold']==r['hold'])
 result[n]=dict(ticks=end,events=events,final_positions=[pose(n,end,b) for b in range(3)],bookings=sum(e['result']=='calendar_booked' for e in events),receipts=[e for e in events if e['result']=='effect_committed'])
# Paired independent contract checks, not inferred from success labels alone.
a=trace_by['A-main'];inc=trace_by['A-incidental'];blocked=trace_by['A-blocked-staging'];other=trace_by['B-other']
at={r['tick']:r for r in a}
ck('A main/incidental/blocked exact physical prefix through release',all(pose('A-main',t,b)==pose('A-incidental',t,b)==pose('A-blocked-staging',t,b) for t in range(419) for b in range(3)),419*3)
ck('calendar adjacent successor and independent B bookings while original A holds',at[351]['hold']==at[352]['hold']==18001 and all(at[t]['result']=='calendar_booked' for t in (351,352)))
ck('prior action final receipt does not itself release hold',at[415]['hold']==18001 and at[416]['hold']==18001 and at[417]['hold']==18001 and at[418]['hold']==0)
ck('incidental B actually moved but never contacted directly by body',dist(pose('A-incidental',0,2),pose('A-incidental',418,2))>500 and sum(sum(r['pair_contacts'][2:4]) for r in inc)==0 and sum(sum(r['pair_contacts'][4:6]) for r in inc)>0)
ck('incidental B no receipt; explicit false B commit rejected',all(r['object']!=102 for r in result['A-incidental']['receipts']) and at[414]['result']=='denied_binding_grant_or_baseline')
ck('exact B action start from moved pose, not initial placement',dist(pose('A-main',0,2),pose('A-main',1007,2))>500 and tuple(next(z for z in at[1008]['tasks'] if z['id']==18003)['baseline_pose'])==pose('A-main',1007,2))
ck('B authentic direct contact and further displacement',dist(pose('A-main',1007,2),pose('A-main',1128,2))>800 and sum(sum(r['pair_contacts'][2:4]) for r in a if 1008<r['tick']<1129)>0)
ck('main exactly receipts A and B only',[e['task'] for e in result['A-main']['receipts']]==[18001,18003])
ck('blocked staging retains actual A and denies both successor/B',len(result['A-blocked-staging']['receipts'])==1 and not any(e['result']=='object_bound' and e['task'] in (18002,18003) for e in result['A-blocked-staging']['events']))
ck('other world no receipt nor action input',not result['B-other']['receipts'] and all(r['cmd_vx']==r['cmd_vz']==0 for r in other))
# No-tick stale calls must retain hold, exact authority hash and physical state.
st=[(i,r) for i,r in enumerate(a) if r['action']=='stale_bound']
ck('six stale release/receipt/baseline attempts are state-invariant',len(st)==6 and all(r['tick']==a[i-1]['tick'] and r['hold']==a[i-1]['hold'] and r['hold'] in (18002,18003) and r['scheduler_before']==r['scheduler_after'] and r['bodies']==a[i-1]['bodies'] and r['tasks']==a[i-1]['tasks'] and r['api_rc']!=0 for i,r in st))
out=dict(checks_pass=len(checks)-len(fail),checks_fail=len(fail),failures=fail,checks=checks,scenes=result,production_authorization=False)
(P/'CROSS-VERIFY.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print(out['checks_pass'],out['checks_fail']);assert not fail
