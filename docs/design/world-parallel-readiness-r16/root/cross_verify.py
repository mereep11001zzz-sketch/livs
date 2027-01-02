"""Independent comparison of physical inputs/state, same identity, exact clock, and authority decisions."""
from pathlib import Path
import csv,json,math,hashlib,sys
P=Path(__file__).resolve().parent;B=P.parent
def load(p):return json.loads(p.read_text())
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
checks=[];fail=[]
def ck(n,b,d=None):
 checks.append(dict(name=n,passed=bool(b),detail=d))
 if not b:fail.append(n);print('FAIL',n,d)
def cxxround(v):return math.floor(v+.5) if v>=0 else math.ceil(v-.5)
phys={(r['case'],int(r['tick']),int(r['body'])):r for r in csv.DictReader((B/'cpu-physics/results/native-pose.csv').open()) if r['phase']=='continuous'}
cols=('x_mm','y_mm','z_mm','qx','qy','qz','qw')
def pv(n,t,b,k):return float(phys[n,t,b][k])
def pose(n,t,b):return tuple(pv(n,t,b,k) for k in cols)
spec=load(P/'NATIVE-INPUT-CASES.json');results={};traces={}
for s in spec:
 n=s['name'];d=B/'contract/evidence'/n;tr=[json.loads(x) for x in (d/'trace.jsonl').read_text().splitlines() if x.strip()];traces[n]=tr
 ledger=list(csv.DictReader((d/'render-ledger.tsv').open(),delimiter='\t'));end=tr[-1]['tick']
 ck(n+' exact advancing ledger ticks',[int(r['tick']) for r in ledger]==list(range(end+1)),end)
 ck(n+' same authoritative player body identity',all(r['same_entity_player'] and r['physical_player_id']==r['bodies'][2]['id']=='liv:w131-aya' for r in tr))
 ck(n+' measured capsule projection; no separate visual/scene body',all(tuple(r['player'])==(cxxround(r['bodies'][2]['pose'][0]),cxxround(r['bodies'][2]['pose'][2])) for r in tr))
 ck(n+' planner cell is only projection, not body teleport',all(tuple(r['planned_cell'])==(50*cxxround(r['bodies'][2]['pose'][0]/50),50*cxxround(r['bodies'][2]['pose'][2]/50)) for r in tr))
 ck(n+' independent capsule + box seven pose components exact (trace)',all(tuple(r['bodies'][2+b]['pose'])==pose(n,r['tick'],b) for r in tr for b in (0,1)),len(tr)*2)
 ck(n+' independent capsule + box seven pose components exact (ledger)',all(tuple(float(r[f'body{2+b}_{k}']) for k in cols)==pose(n,int(r['tick']),b) for r in ledger for b in (0,1)),len(ledger)*2)
 origin=tr[0]['clock'][3]
 ck(n+' world rational 24q per advancing 60Hz tick',all(r['clock'][0]==1 and r['clock'][1]==r['tick'] and r['clock'][2]==origin+24*r['tick'] and r['clock'][3]==origin for r in tr),origin)
 ck(n+' ledger world clock exact',all(int(r['world_q'])==origin+24*int(r['tick']) for r in ledger))
 if end>=78:ck(n+' day boundary crossed without jump',origin<86400*185 and origin+24*end>=86400*185)
 last=0;adv=[]
 for r in tr:
  if r['tick']!=last:
   ck(n+' committed tick '+str(r['tick']),r['tick']==last+1 and (pv(n,r['tick'],0,'cmd_vx'),pv(n,r['tick'],0,'cmd_vz'))==(r['cmd_vx'],r['cmd_vz']));last=r['tick'];adv.append(r)
  elif r['tick']==last:
   ck(n+' no physical state change for repeated tick '+str(last),r['cmd_vx']==r['cmd_vz']==0)
 decisions=[r for r in tr if r.get('route') and r['route'].get('decision')]
 feedback=[r for r in tr if r.get('route') and r['route'].get('feedback')]
 for r in decisions:
  a=r['route'];g=(d/'grids'/f"{a['grid_hash']}.bin").read_bytes()
  ck(n+' observed input hash '+str(a['decision_tick']),hashlib.sha256(g).hexdigest()==a['grid_hash'] and g.count(2)==a['unknown'] and len(g)-g.count(2)==a['known'] and not(set(g)-{0,1,2}))
 for r in feedback:
  a=r['route']
  if a['committed']:ck(n+' actual cell feedback '+str(a['decision_tick']),tuple(r['planned_cell'])==tuple(a['to']))
 ck(n+' route decisions and feedback counts',len(decisions)==tr[-1]['decisions'] and len(feedback)==tr[-1]['feedbacks'])
 effects=[r for r in tr if r['action']=='effect_commit' and r['result']=='effect_committed']
 for r in effects:
  ck(n+' committed receipt has live physical displacement and contact',r['effect'][3]==1 and r['receipt']==r['effect'][4] and r['contact_steps']>0 and r['force_steps']>0 and r['bodies'][3]['pose'][2]-r['effect_baseline_z']>=100)
  ck(n+' committed effect duration met',r['window'][6]>=r['window'][2])
 results[n]=dict(ticks=end,decisions=len(decisions),feedbacks=len(feedback),same_body=True,arrival_tick=tr[-1]['arrival_tick'],world_q=tr[-1]['clock'][2],committed=len(effects),force_steps=tr[-1]['force_steps'],final_effect=tr[-1]['effect'],final_window=tr[-1]['window'],final_task=tr[-1]['task'],final_capsule=pose(n,end,0),final_box=pose(n,end,1))
# All actual controls expected from independent test input labels.
main=traces['A-main']
ck('main exactly one effect and no duplicate effect',results['A-main']['committed']==1 and sum(r['result']=='duplicate' and r['action']=='effect_commit' for r in main)>=1)
ck('main actual physical approach to declared goal near 500,1100',any(r['arrival_tick']>=0 and math.hypot(r['bodies'][2]['pose'][0]-500,r['bodies'][2]['pose'][2]-1100)<=25 for r in main))
for n in ('A-static','A-static-proof','A-stationary','A-expired','A-future','A-late-nav','A-far','B-other'):
 if n in results:ck(n+' no false completed receipt',results[n]['committed']==0)
ck('future window no physical drive until actual open',all(r['cmd_vx']==0 and r['cmd_vz']==0 for r in traces['A-future'] if r['tick']<=60) and results['A-future']['arrival_tick']==282)
ck('late navigation physically moved but not semantic arrival',results['A-late-nav']['arrival_tick']==-1 and results['A-late-nav']['final_task'][1:3]==[5,7] and results['A-late-nav']['final_capsule'][0]>-1000)
ck('far arrives, but measured distance exceeds action gate',results['A-far']['arrival_tick']>=0 and math.hypot(results['A-far']['final_capsule'][0]-results['A-far']['final_box'][0],results['A-far']['final_capsule'][2]-results['A-far']['final_box'][2])>600 and all(r['cmd_vz']==0 for r in traces['A-far']))
ck('expired action physically credited enough but no receipt',results['A-expired']['final_window'][6]>=results['A-expired']['final_window'][2] and results['A-expired']['final_window'][4]==0 and all(r['cmd_vz']==0 for r in traces['A-expired'] if r['tick']>350))
ck('static insufficient duration and no physical displacement',results['A-static']['final_window'][6]<results['A-static']['final_window'][2] and abs(results['A-static']['final_box'][2]-1600)<.1)
ck('static proof control has duration but zero object displacement',results['A-static-proof']['final_window'][6]>=results['A-static-proof']['final_window'][2] and abs(results['A-static-proof']['final_box'][2]-1600)<.1 and any(r['result']=='denied_effect_proof' for r in traces['A-static-proof']))
ck('stationary no effect duration accrual',results['A-stationary']['final_window'][6]==0)
ck('wrong-world authority refused before clock advance',traces['B-other'][0]['tick']==0 and traces['B-other'][0]['result']=='denied_authority' and all(r['task']==[0]*12 and r['effect']==[0]*6 and r['decisions']==0 for r in traces['B-other']))
ck('main no-force revoked and regrant alone does not complete',all(r['cmd_vz']==0 and r['effect'][3]==0 for r in main if 273<=r['tick']<=288))
ck('main exact same actor-body/contact/counted duration',results['A-main']['final_window'][6]==2880 and results['A-main']['final_effect'][4]==160031 and results['A-main']['arrival_tick']==224)
for name in [s['name'] for s in spec]:
 key={'A-main':'main','A-static':'static','A-static-proof':'static-proof','A-stationary':'stationary','A-expired':'expired','A-future':'future','A-late-nav':'late-nav','A-far':'far','B-other':'B-other'}[name]
 # Independent E1 detailed report names vary; use just matching trace hash, not file naming inference.
 candidates=[q for q in (B/'cpu-ai').glob('NATIVE-*.json') if load(q).get('trace_sha256')==digest(B/'contract/evidence'/name/'trace.jsonl')]
 if name=='B-other':candidates=[B/'cpu-ai/B-AUTH-NEGATIVE.json']
 ck(name+' separate E1 exact trace verification',bool(candidates) and all(load(q).get('trace_sha256')==digest(B/'contract/evidence'/name/'trace.jsonl') and not load(q).get('failures') for q in candidates))
res=dict(checks_pass=sum(c['passed'] for c in checks),checks_fail=len(fail),failures=fail,checks=checks,scenes=results,production_authorization=False)
(P/'CROSS-VERIFY.json').write_text(json.dumps(res,ensure_ascii=False,indent=2)+'\n');print(res['checks_pass'],res['checks_fail']);assert not fail
