"""R04 cross-track join verifies immutable identities and refusal of unissued production records."""
import json,hashlib,sys,copy
from pathlib import Path
P=Path(__file__).resolve().parent;W=P.parent;R=P.parents[1]/'parallel-r03'
J=lambda p:json.loads(p.read_text())
tests=[]
def ck(n,a,b):tests.append(dict(name=n,observed=a,expected=b,passed=a==b));assert a==b,n
A=J(W/'climate/TRACK-SUMMARY.json');B=J(W/'supply/TRACK-SUMMARY.json');C=J(W/'representative/TRACK-SUMMARY.json');D=J(W/'contract/TRACK-SUMMARY.json')
ck('fixed prior originals',J(P/'PRIOR-LOCK.json')['originals'],712)
ck('air full qualification',A['global_qualified'],False);ck('F06 qualified count',A['f06_qualified_rows_produced'],0)
ck('water actual',B['actual_supply'],False);ck('water qualification',B['qualified_source_count'],0)
ck('water new credit',B['actual_new_water_m3'],0)
ck('body executed actual',C['actual_body_actions'],0);ck('production auth body',C['production_authorization'],False)
ck('D real authority',D['real_authority'],False);ck('D actual resolved',D['actual_production_resolved'],0)
key=lambda x:(x['contract'],x['kind'])
old={key(x):x for x in J(R/'contract/COVERAGE.json')};new={key(x):x for x in J(W/'contract/COVERAGE.json')}
ck('49 types exact identity',sorted(old),sorted(new));added=[]
for k,x in old.items():
 y=new[k]
 ck('same owner '+k[1],y['owner_candidate'],x['owner_candidate'])
 ck('same locator '+k[1],y['locator_fields'],x['locator_fields'])
 ck('not production '+k[1],y['production_resolved'],False)
 if x['status']=='FIXTURE_ADAPTER_TESTED':ck('retained prior adapter '+k[1],y['status'],'FIXTURE_ADAPTER_TESTED')
 if x['status']!=y['status']:added.append(k[1])
ck('new 24 adapter types',len(added),24)
ck('49 fixture tested',sum(x['status']=='FIXTURE_ADAPTER_TESTED' for x in new.values()),49)
ck('not entity catalogue',sorted(x['kind'] for x in new.values() if x['catalogue_only']),['DesignAggregate','DesignRef'])
oldbody={r['seat']:r for r in J(R/'representative/TRACK-SUMMARY.json')['seat_bindings']}
newbody={r['seat']:r for r in J(W/'representative/continuous-results.json')['rows']}
ck('all six original seat IDs',sorted(newbody),sorted(oldbody))
for sid in sorted(oldbody):
 x=oldbody[sid];y=newbody[sid]
 ck('same profile '+sid,y['profile'],x['profile'])
 o=next(z for z in y['results'] if z['kind']=='R03');n=next(z for z in y['results'] if z['kind']=='R04')
 ck('prior strict failure retained '+sid,o['status'],'SPATIAL_STRICT_FAIL')
 ck('no actual body '+sid,C['actual_body_actions'],0)
 if n['status']=='SPATIAL_STRICT_PASS':
  ck('bounded spatial threshold '+sid,n['min_lower_m']>=-.001,True)
  ck('rise interval proxy '+sid,n['time']['status'],'CONTINUOUS_PROXY_PASS')
  ck('bound strict within sim threshold '+sid,n['time']['min_certified_lower_m']>=-.001,True)
  ck('no uncertain intervals '+sid,n['time']['uncertain_count'],0)
for r in J(W/'representative/child-step-results.json')['rows']:
 ck('child step-off not actual '+r['seat'],r['actual_step_off'],False)
# External issuer cannot be spoofed with the actual candidate object ID or another branch.
sys.path.insert(0,str(W/'contract'));from adapter import Oracle
D=W/'contract';o=Oracle(*[J(D/n) for n in ['fixture-trust-pin.json','fixture-authority-registry.json','fixture-original-payloads.json','fixture-commit-ledger.json']])
reg=J(D/'fixture-authority-registry.json')['issues']
r=next(i for i in reg if i['kind']=='ContactAssessment')
for sid in sorted(newbody):
 q=copy.deepcopy(r);q['record_id']=sid;ck('unissued R04 body '+sid,o.resolve(q)['code'],'REFERENCE_UNRESOLVED')
for k in ['PlanetGeometry','ClockState']:
 r=next(i for i in reg if i['kind']==k);q=copy.deepcopy(r);q['branch']='live-world-unissued';ck('unissued live '+k,o.resolve(q)['code'],'REFERENCE_UNRESOLVED')
out={'scope':'cross-track fixed identity, no actual production or acceptance','added':sorted(added),'tests':tests,'passed':len(tests),'failed':0,'actual_F06_rows':0,'actual_water':0,'actual_body_actions':0,'production_authorization':False}
(P/'JOIN-R04.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print('join',len(tests),'pass')
