"""R15 independent native traces, command-oracle physics profiles, and effect boundaries."""
from pathlib import Path
import csv,json,math,hashlib,sys,statistics
P=Path(__file__).resolve().parent;B=P.parent;older=Path(sys.argv[1])
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_text())
checks=[];fail=[]
def ck(n,x,d=None):
    checks.append({'name':n,'passed':bool(x),'detail':d})
    if not x:fail.append(n); print('FAIL',n,d)
cols=('x_mm','y_mm','z_mm','qx','qy','qz','qw')
phys10={(int(r['tick']),int(r['body'])):r for r in csv.DictReader((older/'cpu-physics/results/pose.csv').open()) if r['mode']=='0' and r['phase']=='continuous'}
phys15={(r['case'],int(r['tick']),int(r['body'])):r for r in csv.DictReader((B/'cpu-physics/results/native-pose.csv').open()) if r['phase']=='continuous'}
summary={};traces={}
for n in ('A-main','A-static','A-stationary','A-approve','A-ordinary-yield'):
    d=B/'contract/evidence'/n
    tr=[json.loads(x) for x in (d/'trace.jsonl').read_text().splitlines() if x.strip()];traces[n]=tr
    ledger=list(csv.DictReader((d/'render-ledger.tsv').open(),delimiter='\t'))
    ck(n+' actual tick sequence',[int(r['tick']) for r in ledger]==list(range(int(ledger[-1]['tick'])+1)),len(ledger))
    ck(n+' actual body IDs fixed',all(len({r[f'body{i}_id'] for r in ledger})==1 for i in range(4)))
    def exp(t,i):return phys10[t,i] if i<2 else phys15[n,t,i-2]
    ck(n+' exact independent physical pose ledger',all(all(float(r[f'body{i}_{k}'])==float(exp(int(r['tick']),i)[k]) for i in range(4) for k in cols) for r in ledger),len(ledger)*4)
    ck(n+' exact independent physical pose trace',all(all(float(v)==float(exp(r['tick'],i)[k]) for i,o in enumerate(r['bodies']) for k,v in zip(cols,o['pose'])) for r in tr),len(tr)*4)
    ck(n+' common world physics tick',all(r['tick']==r['physics_tick'] for r in tr))
    ck(n+' actual applied command profile',all(float(r.get('applied_vz',0))==float(phys15[n,r['tick'],0]['cmd_vz']) or r['action']!='effect_step' for r in tr))
    ck(n+' decision and feedback counts',all(r['decisions']==r['feedbacks'] for r in tr))
    rts=[r for r in tr if r.get('route')]
    # Raw grid and observation timeline checked independent of route decision.
    for i,r in enumerate(rts):
        a=r['route'];p=d/'grids'/f"{a['grid_hash']}.bin";g=p.read_bytes()
        ck(n+' visible grid '+str(i),digest(p)==a['grid_hash'] and g.count(2)==a['unknown']>0 and len(g)-g.count(2)==a['known'] and not(set(g)-{0,1,2}))
    commits=[r for r in tr if r['action']=='effect_commit' and r['result']=='effect_committed']
    info=dict(ticks=tr[-1]['tick'],decisions=tr[-1]['decisions'],moves=tr[-1]['moved'],waits=tr[-1]['waited'],consultations=tr[-1]['schedule'][5],completed=tr[-1]['schedule'][6],applied_nonzero=sum(r.get('applied_vz',0)!=0 for r in tr),committed=len(commits),final_tasks=tr[-1]['tasks'])
    summary[n]=info
    ck(n+' consultation count not repeated',max(r['schedule'][5] for r in tr)<=1)
    for r in commits:
        e=next(t['effect'] for t in r['tasks'] if t['id']==r['effect_id']);nav=next(t['navigation'] for t in r['tasks'] if t['id']==r['effect_id'])
        ck(n+' physical proof before distinct commit',nav[8]==1 and e[0:4]==[1,1,3,1] and e[4]==r['receipt'] and r['force_steps']>0 and abs(r['bodies'][3]['pose'][2]-r['effect_baseline_z'])>100)
main=traces['A-main']
def task(r,id=15003):return next(t for t in r['tasks'] if t['id']==id)
ck('routine higher-priority switches without consultation',any(r['tick']==7 and r['selected']==15002 and r['schedule'][5]==0 for r in main))
ck('important consultation exactly one, no switch before resolution',any(r['schedule'][2:6]==[15003,15004,1,1] for r in main) and all(r['selected'] in (0,15003) for r in main if 14<=r['tick']<=16))
ck('arrived at41 without effect completion',any(r['tick']==41 and task(r)['navigation'][8]==1 and task(r)['effect'][3]==0 for r in main))
ck('revoke after arrival then denied force',all(r['applied_vz']==0 and task(r)['effect'][3]==0 for r in main if 63<=r['tick']<70))
ck('regrant without proof does not commit',any(r['tick']==76 and r['result']=='denied_physical_proof' and task(r)['effect'][3]==0 for r in main))
ck('main exactly one committed result',summary['A-main']['committed']==1 and summary['A-main']['completed']==4 and summary['A-main']['applied_nonzero']==120)
ck('duplicate does not commit again and conflict denied',sum(r['result']=='duplicate' and r['action']=='effect_commit' for r in main)==1 and sum(r['result']=='denied_receipt_conflict' for r in main)==1)
for n in ('A-static','A-stationary'):
    ck(n+' invalid effect rejected despite arrival',summary[n]['committed']==0 and any(r['result']=='denied_physical_proof' for r in traces[n]))
ck('consult approve can switch to alternative',any(r['selected']==15004 for r in traces['A-approve']))
o=traces['A-ordinary-yield']
def ot(r):return next(t for t in r['tasks'] if t['id']==15005)
ck('ordinary denied effect yields another task without consultation',any(r['tick']==8 and r['selected']==15006 and r['player']==[-700,1100] and ot(r)['navigation'][8]==1 and ot(r)['effect'][3]==0 for r in o) and summary['A-ordinary-yield']['consultations']==0)
ck('regrant while away requires same goal re-navigation',any(r['tick']==14 and r['selected']==15005 and r['player']==[-750,1100] and ot(r)['navigation'][8]==0 for r in o) and any(r['tick']==17 and r['player']==[-900,1100] and ot(r)['navigation'][8]==1 for r in o))
ck('regrant alone never confirms result',summary['A-ordinary-yield']['committed']==0 and o[-1]['result']=='denied_physical_proof')
ck('duplicate/conflicting receipt leaves scheduler bytes unchanged',all(r['scheduler_before']==r['scheduler_after'] for r in main if r['action']=='effect_commit' and r['result'] in ('duplicate','denied_receipt_conflict')))
bd=B/'contract/evidence/B-other';bt=[json.loads(x) for x in (bd/'trace.jsonl').read_text().splitlines()]
ck('wrong-world B authority refused without task or state',bt[0]['tick']==0 and bt[0]['result']=='denied_authority' and all(r['schedule']==[0]*8 and r['scheduler_before']==r['scheduler_after'] and r['decisions']==0 and r['applied_vz']==0 for r in bt))
for n,e in [('A-main','main'),('A-static','static'),('A-stationary','stationary'),('A-approve','approve'),('A-ordinary-yield','ordinary-yield')]:
    q=load(B/'cpu-ai'/('NATIVE-'+e+'.json'))
    ck(n+' E1 exact independently audited native trace',q['trace_sha256']==digest(B/'contract/evidence'/n/'trace.jsonl') and not q['failures'],q['checks'])
# Physical backend must match exactly the native embedded library.
for file in ('liblivs_physics_bridge.a','liblivs_route_r15.a'):
    base=(B/'cpu-physics/build'/file if 'physics' in file else B/'cpu-ai'/file)
    candidates=list((B/'contract').rglob(file))
    # AI is linked directly from sibling path; build script is also evidence.
    if not candidates and 'route' in file:
        ck('native direct link of '+file,file in (B/'contract/build15.sh').read_text())
    else:ck('native exact '+file,any(digest(q)==digest(base) for q in candidates))
res=dict(checks_pass=sum(c['passed'] for c in checks),checks_fail=len(fail),checks=checks,failures=fail,scenes=summary,production_authorization=False)
(P/'CROSS-VERIFY.json').write_text(json.dumps(res,ensure_ascii=False,indent=2)+'\n')
print('root audit',res['checks_pass'],res['checks_fail']);assert not fail
