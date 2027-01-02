"""Independent all-tick world/pose checks and actual receipt evidence from R19 native traces."""
import csv,json,math
from pathlib import Path
from fractions import Fraction
from civil_oracle import local,Q
P=Path(__file__).resolve().parent;B=P.parent
def civil(q,offset):
 p=local(q,offset//60);s=Fraction(p[5]);i=int(s);return p[:5]+[i,int((s-i)*Q)]
checks=[];metrics={}; traces={}
def ck(n,c,d=None):checks.append(dict(name=n,passed=bool(c),detail=d))
cols=('x_mm','y_mm','z_mm','qx','qy','qz','qw')
ps={(r['case'],int(r['tick']),int(r['body'])):r for r in csv.DictReader((B/'cpu-physics/results/native-pose.csv').open()) if r['phase']=='continuous'}
def pose(n,t,b):return tuple(float(ps[n,t,b][k])for k in cols)
design=json.loads((B/'contract/input/R19-instance-design.json').read_text())
ck('explicit design-to-instance mapping',design['design_id']=='design:household-box:v1' and design['version']==1 and [x['id']for x in design['instances']]==[101,102] and len({x['entity_id']for x in design['instances']})==2 and all(x['design']==design['design_id'] and x['slot']==1 for x in design['instances']) and design['slot']['policy']=='exclusive')
ids=['liv:w131-aya','liv:w131-ren','object:r11-diagnostic-box','object:r18-household-B'];idx=[2,5,3,4]
for s in json.loads((P/'NATIVE-INPUT-CASES.json').read_text()):
 n=s['name'];d=B/'contract/evidence'/n
 tr=[json.loads(x)for x in (d/'trace.jsonl').read_text().splitlines()]
 traces[n]=tr
 ledger=list(csv.DictReader((d/'render-ledger.tsv').open(),delimiter='\t'))
 origin=tr[0]['clock'][3];end=s['ticks']
 ck(n+' exact shared world clock',all(r['clock']==[1,r['tick'],origin+24*r['tick'],origin]for r in tr))
 ck(n+' ledger pose and same entity projections',all(tuple(float(r[f'body{i}_{k}'])for k in cols)==pose(n,int(r['tick']),b)for b,i in enumerate(idx)for r in ledger),len(ledger)*4)
 ck(n+' ledger world/local clock',all(int(r['world_q'])==origin+24*int(r['tick']) and json.loads(r['venue_civil'])==civil(int(r['world_q']),int(r['venue_offset_minutes'])) and json.loads(r['viewer_civil'])==civil(int(r['world_q']),int(r['viewer_offset_minutes'])) for r in ledger))
 ck(n+' distinct body and instance identities',all([r['bodies'][i]['id']for i in idx]==ids for r in tr))
 ck(n+' actual same version design reference',all(r['design']=='design:household-box:v1'for r in tr))
 ck(n+' denied inactive command leaves physical clock',all(r['tick']==tr[k-1]['tick'] and r['bodies']==tr[k-1]['bodies'] for k,r in enumerate(tr) if k and not r.get('advanced')))
 ck(n+' one exclusive slot per instance, distinct actor token',all(len({p[4]for p in r['slots'] if p[4]})==sum(bool(p[4])for p in r['slots']) and len({p[0]for p in r['slots'] if p[4]})==sum(bool(p[4])for p in r['slots']) for r in tr))
 # Independent credit: A single actor must have driven and actually contacted its own target under the matching token.
 earned={};receipts=[]
 for j,r in enumerate(tr):
  if r.get('advanced') and r['action']=='F':
   before=tr[j-1] if j else None
   if before:
    t=r['tick'];a=ps[n,t,0]
    for actor in (1,2):
     if not math.hypot(*r['cmd'][(actor-1)*2:actor*2]):continue
     for ob,bound in enumerate(before['slots']):
      if bound[0]!=actor or not bound[4]:continue
      p=r['pair_contacts'];k=(2 if actor==1 else 6)+2*ob
      force=float(a[('aya','ren')[actor-1]+'_drive_N'])
      if (p[k] or p[k+1]) and force>0:earned[bound[4]]=earned.get(bound[4],0)+1
  if r.get('result')=='committed':
   receipt=r['receipt'];matches=[p for p in r['proofs']if p['receipt']==receipt]
   ck(n+' unique receipt '+str(receipt),len(matches)==1 and receipt not in [x['receipt']for x in receipts])
   if len(matches)!=1:continue
   p=matches[0];slot=r['slots'][p['object']-101]
   ck(n+' actor/task/grant/lease/token bound '+str(receipt),slot[:5]==[p['actor'],p['task'],p['grant'],p['lease'],p['token']])
   ck(n+' actual contact and applied drive '+str(receipt),earned.get(p['token'],0)>0,earned.get(p['token'],0))
   cur=pose(n,r['tick'],p['object']-99);disp=math.hypot(cur[0]-p['baseline'][0],cur[2]-p['baseline'][2])
   ck(n+' target displacement >=100mm '+str(receipt),disp>=100,disp)
   receipts.append(dict(receipt=receipt,actor=p['actor'],object=p['object'],token=p['token'],tick=r['tick'],contact_drive_ticks=earned.get(p['token'],0),delta_mm=disp))
 metrics[n]=dict(ticks=end,receipts=receipts,token_contact_drive_ticks=earned,design='design:household-box:v1')
# Main independent receipt commitment on distinct same-model instances.
a=metrics['A-main19']['receipts'];ck('both actor-specific receipts for distinct instances same model',len(a)>=2 and {x['actor']for x in a}=={1,2} and {x['object']for x in a}=={101,102},a)
con=traces['A-contention19'];imp=traces['A-important19'];main=traces['A-main19']
ck('same instance and slot batch only one claim',any(r['action']=='Q' and sorted(r['codes'])==[0,1] and sum(bool(x[4])for x in r['slots'])==1 for r in con))
ck('routine alternate no prompt',any(r['action']=='A' and r['actor']==2 and r['plans'][1][1]==102 and r['plans'][1][9]==0 for r in con))
ck('stale release cannot remove Ren successor',any(r['action']=='R' and r['actor']==1 and r['rc']<0 and r['slots'][0][:4]==[2,19004,1004,3]for r in con))
ck('important only one consultation even repeated request',max(r['plans'][0][9]for r in imp)==1)
pending=[r for r in imp if r['advanced'] and r['plans'][0][7] and r['action']=='F' and r['slots'][1][0]==2 and float(ps['A-important19',r['tick'],0]['ren_drive_N'])>0]
ck('Ren drives while Aya pending and clock advances',len(pending)>0,len(pending))
ck('late approval denied preserves original plan without grant',any(r['action']=='V' and r['actor']==1 and r['rc']<0 and r['plans'][0][0]==19001 and r['plans'][0][7]==0 and not any(x[0]==1 for x in r['slots'])for r in imp))
ck('Ren actual receipt after consultation expiry',len(metrics['A-important19']['receipts'])==1 and metrics['A-important19']['receipts'][0]['actor']==2)
ck('different authority same physical state at all common main/contention ticks',all(pose('A-main19',t,b)==pose('A-contention19',t,b)for t in range(271)for b in range(4)))
out=dict(scope='Independent native clock/ledger/physical trace reconciliation. Design reference is synthetic registered fixture only; cooperation and production capacity not qualified.',checks_pass=sum(x['passed']for x in checks),checks_fail=sum(not x['passed']for x in checks),checks=checks,metrics=metrics,production_authorization=False)
(P/'CROSS-VERIFY.json').write_text(json.dumps(out,indent=2)+'\n')
print(out['checks_pass'],out['checks_fail'])
for c in checks:
 if not c['passed']:print('FAIL',c)
assert not out['checks_fail']
