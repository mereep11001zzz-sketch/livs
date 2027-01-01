"""Independent four-track join; no candidate may become product or actual supply."""
import csv,hashlib,json,sys,copy
from pathlib import Path
P=Path(__file__).resolve().parent;W=P.parent;R=P.parents[1]/'parallel-r02';R1=P.parents[1]/'parallel-r01'
J=lambda p:json.loads(p.read_text());H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();T=lambda p:list(csv.DictReader(p.open(),delimiter='\t'))
checks=[]
def ck(n,g,e):checks.append({'name':n,'observed':g,'expected':e,'passed':g==e});assert g==e,n
for root in (R,R1):
 m=J(root/'PUBLICATION-MANIFEST.json')
 for r in m['files']:ck('prior file '+root.name+'/'+r['path'],H(root/r['path']),r['sha256'])
# All prior contract identities and locator definitions preserved.
def key(x):return x['contract'],x['kind']
old={key(x):x for x in J(R/'contract/COVERAGE.json')}
new={key(x):x for x in J(W/'contract/COVERAGE.json')}
ck('49 types retained',sorted(new),sorted(old));added=[]
for k,x in old.items():
 y=new[k]
 ck('same locator '+k[1],y['locator_fields'],x['locator_fields'])
 ck('same owner '+k[1],y['owner_candidate'],x['owner_candidate'])
 ck('not actual '+k[1],y['production_resolved'],False)
 if x['status']=='FIXTURE_ADAPTER_TESTED':ck('prior adapter '+k[1],y['status'],x['status'])
 if x['status']!=y['status']:added.append(k[1]);ck('new status '+k[1],y['status'],'FIXTURE_ADAPTER_TESTED')
ck('F04 new 11',len(added),11)
A=J(W/'climate/TRACK-SUMMARY.json');D=J(W/'contract/TRACK-SUMMARY.json')
ck('a no actual qualification',A['global_qualified'],False);ck('a no F06',A['f06_qualified_rows_produced'],0)
ck('d no actual authority',D['real_authority'],False);ck('d zero production count',D['actual_production_resolved'],0)
ck('s no actual supply',J(P/'SUPPLY-CROSS.json')['actual_supply'],False)
ck('clock same real budget',J(R/'root/CLOCK-SUMMARY.json')['breakfast_real_seconds'],115.625)
oldbody=J(R/'representative/results.json');newbody=J(W/'representative/motion-results.json')
prev={r['seat']:r for r in oldbody['assigned_trajectories']}
ck('six assigned seats',sorted(r['seat'] for r in newbody['rows']),sorted(prev))
for r in newbody['rows']:
 q=prev[r['seat']]
 ck('same profile '+r['seat'],r['profile'],q['profile'])
 ck('old trace failure preserved '+r['seat'],q['transfer_pulled']['status'],'SAMPLED_PROXY_FAIL')
 ck('old invalid count '+r['seat'],r['original_R02_invalid'],q['transfer_pulled']['invalid_sample_count'])
# Synthetic authority does not allow candidate IDs in other fixtures.
sys.path.insert(0,str(W/'contract'));from adapter import Oracle
C=W/'contract'
o=Oracle(*[J(C/n) for n in ['fixture-trust-pin.json','fixture-authority-registry.json','fixture-original-payloads.json','fixture-commit-ledger.json']])
rows=J(C/'fixture-authority-registry.json')['issues'];r=next(i for i in rows if i['kind']=='ContactAssessment')
for body in newbody['rows']:
 q=copy.deepcopy(r);q['record_id']=body['seat'];ck('unissued seat '+body['seat'],o.resolve(q)['code'],'REFERENCE_UNRESOLVED')
for k in ['PlanetGeometry','ClockState']:
 r=next(i for i in rows if i['kind']==k);q=copy.deepcopy(r);q['branch']='live-world-unissued';ck('no real binding '+k,o.resolve(q)['code'],'REFERENCE_UNRESOLVED')
out=dict(passed=len(checks),failed=0,checks=checks,added_contract_types=sorted(added),actual_supply=False,actual_F06_rows=0,actual_body_actions=0,production_authorization=False)
(P/'JOIN-R03.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print('join R03',len(checks),'checks')
