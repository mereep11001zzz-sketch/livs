"""Independent additional R16 matched fixed-box effect proof negative."""
import pathlib,json
from audit_native import audit
from verify_frontier_r16 import sha,jwrite
H=pathlib.Path(__file__).resolve().parent;D=H/'../contract/evidence';I=H/'../contract/input'
result=audit(D/'A-static-proof',I/'A-alt78-fixture.tsv',I/'A-static-proof-r16.txt',H/'liblivs_route_r16.so')
rows=[json.loads(x) for x in (D/'A-static-proof/trace.jsonl').read_text().splitlines()]
control=[json.loads(x) for x in (D/'A-static/trace.jsonl').read_text().splitlines()]
checks=[]
def ck(n,v):checks.append({'name':n,'pass':bool(v)})
ck('same raw physical trajectory every record',len(rows)==len(control) and all(r['tick']==c['tick'] and r['bodies']==c['bodies'] and r['player']==c['player'] and r['cmd_vx']==c['cmd_vx'] and r['cmd_vz']==c['cmd_vz'] and r['effect_credit']==c['effect_credit'] for r,c in zip(rows,control)))
ck('only required duration differs in original config',[(r['window'][0:2],r['window'][3]) for r in rows]==[(r['window'][0:2],r['window'][3]) for r in control] and rows[-1]['window'][2]==240 and control[-1]['window'][2]==1440)
commits=[(i,r) for i,r in enumerate(rows) if r['action']=='effect_commit' and r['result']=='denied_effect_proof']
ck('physical proof denied after duration met',bool(commits))
proof=[]
for i,r in commits:
 prev=rows[i-1];delta=prev['bodies'][3]['pose'][2]-prev['effect_baseline_z']
 ck('prior actual duration at least required',prev['window'][6]>=prev['window'][2]==240)
 ck('actual force/contact and inadequate physical box displacement',prev['contact_steps']>0 and prev['force_steps']>0 and delta<100)
 ck('no effect receipt or completion',r['effect'][3:]==[0,0,0] and r['schedule'][6]==0)
 proof.append({'tick':r['tick'],'accrued_q':prev['window'][6],'required_q':prev['window'][2],'actual_box_delta_mm':delta,'contact_steps':prev['contact_steps'],'force_steps':prev['force_steps']})
ck('all additional proof checks pass',all(x['pass'] for x in checks))
result['proof_checks']=checks;result['proof_denials']=proof;result['checks']+=len(checks)
result['failures'] += [{'check':x['name']} for x in checks if not x['pass']]
jwrite(H/'NATIVE-static-proof.json',result)
print({k:v for k,v in result.items() if k not in ('steps','proof_checks')})
assert not result['failures']
