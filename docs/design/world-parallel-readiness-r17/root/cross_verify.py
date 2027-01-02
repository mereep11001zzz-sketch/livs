"""Independent comparison actual native trace against command-only Jolt and exact civil time."""
from pathlib import Path
import csv,json,math,hashlib,sys
from fractions import Fraction
P=Path(__file__).resolve().parent;B=P.parent
from civil_oracle import local,instant,TICK,Q,DAY
def load(p):return json.loads(p.read_text())
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
checks=[];fail=[]
def ck(n,b,d=None):
 checks.append(dict(name=n,passed=bool(b),detail=d))
 if not b:fail.append(n);print('FAIL',n,d)
def cxxround(v):return math.floor(v+.5) if v>=0 else math.ceil(v-.5)
def civil(q,offset_min):
 assert offset_min%60==0
 p=local(q,offset_min//60);sec=Fraction(p[5]);s=int(sec)
 return p[:5]+[s,int((sec-s)*Q)]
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
 ck(n+' measured capsule projection',all(tuple(r['player'])==(cxxround(r['bodies'][2]['pose'][0]),cxxround(r['bodies'][2]['pose'][2])) for r in tr))
 ck(n+' planner cell is projection',all(tuple(r['planned_cell'])==(50*cxxround(r['bodies'][2]['pose'][0]/50),50*cxxround(r['bodies'][2]['pose'][2]/50)) for r in tr))
 ck(n+' independent two bodies seven pose components exact (trace)',all(tuple(r['bodies'][2+b]['pose'])==pose(n,r['tick'],b) for r in tr for b in (0,1)),len(tr)*2)
 ck(n+' independent two bodies seven pose components exact (ledger)',all(tuple(float(r[f'body{2+b}_{k}']) for k in cols)==pose(n,int(r['tick']),b) for r in ledger for b in (0,1)),len(ledger)*2)
 origin=tr[0]['clock'][3]
 ck(n+' exact common clock',all(r['clock'][0]==1 and r['clock'][1]==r['tick'] and r['clock'][2]==origin+24*r['tick'] and r['clock'][3]==origin for r in tr),origin)
 ck(n+' ledger exact clock',all(int(r['world_q'])==origin+24*int(r['tick']) for r in ledger))
 ck(n+' trace both regional civil date exact',all(r['venue_civil']==civil(r['clock'][2],r['venue_offset_minutes']) and r['viewer_civil']==civil(r['clock'][2],r['viewer_offset_minutes']) for r in tr))
 ck(n+' ledger both regional civil dates exact',all(json.loads(r['venue_civil'])==civil(int(r['world_q']),int(r['venue_offset_minutes'])) and json.loads(r['viewer_civil'])==civil(int(r['world_q']),int(r['viewer_offset_minutes'])) for r in ledger))
 last=0
 for r in tr:
  if r['tick']!=last:
   ck(n+' actual tick '+str(r['tick']),r['tick']==last+1 and (pv(n,r['tick'],0,'cmd_vx'),pv(n,r['tick'],0,'cmd_vz'))==(r['cmd_vx'],r['cmd_vz']));last=r['tick']
  else:ck(n+' no-tick no command '+str(last),r['cmd_vx']==r['cmd_vz']==0)
 decisions=[r for r in tr if r.get('route') and r['route'].get('decision')]
 feedback=[r for r in tr if r.get('route') and r['route'].get('feedback')]
 for r in decisions:
  a=r['route'];g=(d/'grids'/f"{a['grid_hash']}.bin").read_bytes()
  ck(n+' observed input hash '+str(a['decision_tick']),hashlib.sha256(g).hexdigest()==a['grid_hash'] and g.count(2)==a['unknown'] and len(g)-g.count(2)==a['known'])
 for r in feedback:
  a=r['route']
  if a['committed']:ck(n+' actual cell feedback '+str(a['decision_tick']),tuple(r['planned_cell'])==tuple(a['to']))
 ck(n+' route counts',len(decisions)==tr[-1]['decisions'] and len(feedback)==tr[-1]['feedbacks'])
 occasions=[r['occurrence'] for r in tr if r['occurrence'][0]]
 if occasions:ck(n+' immutable occurrence',all(o[:7]==occasions[0][:7] for o in occasions),occasions[0])
 effects=[r for r in tr if r['action']=='effect_commit' and r['result']=='effect_committed']
 for r in effects:
  ck(n+' receipt proof actual movement and contact',r['effect'][3]==1 and r['receipt']==r['effect'][4] and r['contact_steps']>0 and r['force_steps']>0 and r['bodies'][3]['pose'][2]-r['effect_baseline_z']>=100)
  ck(n+' duration',r['window'][6]>=r['window'][2])
 results[n]=dict(ticks=end,decisions=len(decisions),feedbacks=len(feedback),arrival_tick=tr[-1]['arrival_tick'],world_q=tr[-1]['clock'][2],committed=len(effects),force_steps=tr[-1]['force_steps'],final_effect=tr[-1]['effect'],final_window=tr[-1]['window'],final_task=tr[-1]['task'],final_capsule=pose(n,end,0),final_box=pose(n,end,1))
# Independent paired controls, not inferred from the scheduler output.
close=instant(2302,1,1,zone=2)
a=traces['A-finish'];strict=traces['A-strict'];rev=traces['A-revoke']
ck('finish only exactly one receipt',results['A-finish']['committed']==1 and all(results[n]['committed']==0 for n in results if n!='A-finish'))
ck('finish existing closes at tick350 exact',a[0]['clock'][3]+350*24==close)
ck('actual finish receipt after venue midnight',any(r['action']=='effect_commit' and r['result']=='effect_committed' and r['clock'][2]>close and r['viewer_civil'][0]==2301 and r['venue_civil'][0]==2302 for r in a))
ck('strict/finish same poses through t350',all(pose('A-fin'+'ish',t,b)==pose('A-strict',t,b) for t in range(351) for b in (0,1)))
ck('strict and revoked no drive after boundary',all(r['cmd_vz']==0 for tr in (strict,rev) for r in tr if r['tick']>350))
ck('strict expires but momentum moves object',pose('A-strict',351,1)[2]>pose('A-strict',350,1)[2])
ck('strict no rollback',pose('A-strict',results['A-strict']['ticks'],1)[2]>pose('A-strict',350,1)[2])
ck('finish continues actual input after boundary',any(r['tick']>350 and r['cmd_vz']!=0 for r in a))
ck('new late start no effect force',all(r['cmd_vz']==0 for r in traces['A-late-start']))
f=traces['A-future'];ck('future nonaligned boundary 38/39',f[0]['clock'][3]+38*24<close<f[0]['clock'][3]+39*24)
ck('future no force at all before actual opening',all(r['cmd_vx']==r['cmd_vz']==0 for r in f if r['tick']<=39))
ck('different world no effect',results['B-other']['committed']==0 and all(r['cmd_vx']==r['cmd_vz']==0 for r in traces['B-other']))
# Same real trace from alternative rendering policies and different viewer local date.
base=B/'contract/evidence/A-finish'
def normalized(r):return {k:v for k,v in r.items() if k not in ('viewer_civil','viewer_offset_minutes')}
for name in ('validate-viewer-venue','validate-skipped','validate-continuous-two','validate-style','validate-low-switch','perf-reference-observation'):
 d=B/'contract/evidence'/name
 v=[json.loads(x) for x in (d/'trace.jsonl').read_text().splitlines() if x.strip()]
 ck(name+' same authority and physics every row, viewer excluded',list(map(normalized,v))==list(map(normalized,a)),len(v))
 ck(name+' local display exact',all(r['viewer_civil']==civil(r['clock'][2],r['viewer_offset_minutes']) for r in v))
 for fn in ('physics10.bin','physics12.bin','route.bin','state.txt'):
  ck(name+' exact final '+fn,digest(d/fn)==digest(base/fn))
ck('viewer venue differs on same clock at after boundary',json.loads((B/'contract/evidence/validate-viewer-venue/trace.jsonl').read_text().splitlines()[-1])['viewer_civil'][0]==2302 and a[-1]['viewer_civil'][0]==2301)
out=dict(checks_pass=sum(c['passed'] for c in checks),checks_fail=len(fail),checks=checks,failures=fail,scenes=results,production_authorization=False)
(P/'CROSS-VERIFY.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(out['checks_pass'],out['checks_fail']);assert not fail
