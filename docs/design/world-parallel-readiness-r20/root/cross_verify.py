"""Independent native pose/clock and actor-owned physical evidence reconciliation."""
import csv,json,math
from pathlib import Path
from fractions import Fraction
from civil_oracle import local,Q
P=Path(__file__).resolve().parent;B=P.parent
def civil(q,offset):
 p=local(q,offset//60);s=Fraction(p[5]);i=int(s);return p[:5]+[i,int((s-i)*Q)]
checks=[];metrics={};traces={}
def ck(n,c,d=None):checks.append(dict(name=n,passed=bool(c),detail=d))
cols=('x_mm','y_mm','z_mm','qx','qy','qz','qw')
ps={(r['case'],int(r['tick']),int(r['body'])):r for r in csv.DictReader((B/'cpu-physics/results/native-pose.csv').open())if r['phase']=='continuous'}
def pose(n,t,b):return tuple(float(ps[n,t,b][k])for k in cols)
ids=['liv:w131-aya','liv:w131-ren','object:r11-diagnostic-box','object:r18-household-B'];idx=[2,5,3,4]
for s in json.loads((P/'NATIVE-INPUT-CASES.json').read_text()):
 n=s['name'];d=B/'contract/evidence'/n;tr=[json.loads(x)for x in (d/'trace.jsonl').read_text().splitlines()];traces[n]=tr
 ledger=list(csv.DictReader((d/'render-ledger.tsv').open(),delimiter='\t'));origin=tr[0]['clock'][3];end=s['ticks']
 ck(n+' exact shared world clock',all(r['clock']==[1,r['tick'],origin+24*r['tick'],origin]for r in tr))
 ck(n+' exact ledger independently replayed 4 bodies',all(tuple(float(r[f'body{i}_{k}'])for k in cols)==pose(n,int(r['tick']),b)for b,i in enumerate(idx)for r in ledger),len(ledger)*4)
 ck(n+' ledger absolute/local clock exact',all(int(r['world_q'])==origin+24*int(r['tick']) and json.loads(r['venue_civil'])==civil(int(r['world_q']),int(r['venue_offset_minutes'])) and json.loads(r['viewer_civil'])==civil(int(r['world_q']),int(r['viewer_offset_minutes']))for r in ledger))
 ck(n+' physical identity distinct',all([r['bodies'][i]['id']for i in idx]==ids for r in tr))
 ck(n+' non-physics events preserve actual bodies and clock',all(r['tick']==tr[k-1]['tick'] and r['bodies']==tr[k-1]['bodies']for k,r in enumerate(tr)if k and not r.get('advanced')))
 earned={};receipts=[];contrib=[0,0];joint_overlap=0;new_baseline={}
 for j,r in enumerate(tr):
  if r.get('advanced') and r['action']=='F' and j:
   before=tr[j-1];t=r['tick'];a=ps[n,t,0]
   for actor in (1,2):
    if not math.hypot(*r['cmd'][(actor-1)*2:actor*2]):continue
    for ob,bound in enumerate(before['slots']):
     if bound[0]!=actor or not bound[4]:continue
     p=r['pair_contacts'];k=(2 if actor==1 else 6)+2*ob
     if bound[4]not in new_baseline:new_baseline[bound[4]]=list(pose(n,t-1,ob+2)[:3])
     force=float(a[('aya','ren')[actor-1]+'_drive_N'])
     if (p[k]or p[k+1])and force>0:earned[bound[4]]=earned.get(bound[4],0)+1
  if r.get('advanced') and r['action']=='E':
   a=ps[n,r['tick'],0];p=r['pair_contacts'];v=[]
   for actor in (1,2):
    k=2 if actor==1 else 6;cmd=r['cmd'][(actor-1)*2:actor*2]
    credit=int(bool(math.hypot(*cmd))and bool(p[k]or p[k+1])and float(a[('aya','ren')[actor-1]+'_drive_N'])>0)
    v.append(credit);contrib[actor-1]+=credit
   ck(n+' cooperative credit matches physical '+str(r['tick']),v==r['credit'])
   joint_overlap+=int(all(v))
  if r.get('result')=='committed':
   q=[p for p in r['proofs']if p['receipt']==r['receipt']]
   ck(n+' unique receipt '+str(r['receipt']),len(q)==1 and r['receipt']not in [x['receipt']for x in receipts])
   if len(q)!=1:continue
   p=q[0];slot=r['slots'][p['object']-101];cur=pose(n,r['tick'],p['object']-99)
   disp=math.hypot(cur[0]-p['baseline'][0],cur[2]-p['baseline'][2])
   ck(n+' receipt exactly bound '+str(r['receipt']),slot[:5]==[p['actor'],p['task'],p['grant'],p['lease'],p['token']])
   ck(n+' fresh baseline actual pre-drive pose '+str(r['receipt']),p['baseline']==new_baseline.get(p['token']))
   ck(n+' own actual drive+direct contact+new displacement '+str(r['receipt']),earned.get(p['token'],0)>0 and disp>=100,disp)
   receipts.append(dict(actor=p['actor'],object=p['object'],token=p['token'],receipt=p['receipt'],delta_mm=disp,contact_drive_ticks=earned.get(p['token'],0)))
 final=tr[-1];memb=final['members'];group=final['coop']
 if n.startswith('A-coop'):
  ck(n+' separate contribution counts match actual contact/drive',contrib==[x[7]for x in memb],contrib)
  ck(n+' exclusive policy not simultaneously held',all(not any(x[4]for x in r['slots'])for r in tr))
  if group[9]:
   ck(n+' outcome requires both distinct contributions',len({x[8]for x in memb})==2 and all(x[8]>0 and x[7]>0 for x in memb)and group[7]==2 and group[9]not in {x[8]for x in memb})
   new=[r for j,r in enumerate(tr)if r['coop'][9] and (j==0 or not tr[j-1]['coop'][9])]
   ck(n+' exactly one shared outcome rise',len(new)==1)
   r=new[0];cur=pose(n,r['tick'],2);b=r['coop_baseline'];disp=math.hypot(cur[0]-b[0],cur[2]-b[2]);ck(n+' one shared displacement >=100mm',disp>=100,disp)
 metrics[n]=dict(ticks=end,exclusive_receipts=receipts,coop_contributions=contrib,coop_outcome=group[9],coop_member_receipts=[x[8]for x in memb],coop_overlap_ticks=joint_overlap)
# Native handoff positive vs no-drive same prefix and separate new Ren-A result.
pn='A-handoff20';nn='A-handoff-nodrive20';p=metrics[pn];negative=metrics[nn]
own=[r for r in p['exclusive_receipts']if r['actor']==2 and r['object']==101]
ck('handoff new Ren A receipt actual',len(own)==1,own)
ck('no fresh Ren A receipt in no-drive negative',not any(r['actor']==2 and r['object']==101 for r in negative['exclusive_receipts']))
# Compare prefix until positive first authorized F with new hold token.
first=next(r['tick']for r in traces[pn]if r['action']=='F' and r['slots'][0][0]==2 and math.hypot(*r['cmd'][2:])>0)
ck('matched positive/negative prefix to first drive',all(pose(pn,t,b)==pose(nn,t,b)for t in range(first)for b in range(4)),first)
ck('co-op actual distinct contributor receipts and one outcome',metrics['A-coop20']['coop_outcome']>0 and metrics['A-coop20']['coop_overlap_ticks']>0)
for n in ['A-coop-one20','A-coop-no-consent20']:ck(n+' shared outcome denied',metrics[n]['coop_outcome']==0)
auto=traces['A-auto-cross20'];control=traces['A-cross-control20']
pc=lambda r:sum(r['pair_contacts'][:2])
ck('local route chooses alternative direction',any(r['action']=='J' and r['sidestep_side']!=0 and r['cmd'][3]!=0 and r['requested']!=r['cmd']for r in auto))
ck('local route actual collision-free vs uncontrolled',sum(pc(r)for r in auto)==0 and sum(pc(r)for r in control)>0)
ck('both pass opposite sides using local policy',auto[-1]['bodies'][2]['pose'][0]>0 and auto[-1]['bodies'][5]['pose'][0]<0)
metrics['A-auto-cross20'].update(contact_callbacks=sum(pc(r)for r in auto),min_actor_gap_mm=min(r['actual_gap_mm']for r in auto),side_values=sorted(set(r['sidestep_side']for r in auto)))
metrics['A-cross-control20'].update(contact_callbacks=sum(pc(r)for r in control),min_actor_gap_mm=min(r['actual_gap_mm']for r in control))
out=dict(scope='Independent physically replayed pose/drive evidence, actor bound and cooperative outcome checks. Local route policy in D and E1; no production authority.',checks=checks,checks_pass=sum(x['passed']for x in checks),checks_fail=sum(not x['passed']for x in checks),metrics=metrics,production_authorization=False)
(P/'CROSS-VERIFY.json').write_text(json.dumps(out,indent=2)+'\n');print(out['checks_pass'],out['checks_fail'])
for c in checks:
 if not c['passed']:print('FAIL',c)
assert not out['checks_fail']
