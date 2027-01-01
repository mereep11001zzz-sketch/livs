from pathlib import Path
import json,hashlib
P=Path(__file__).resolve().parent;W=P.parent
J=lambda p:json.loads(p.read_text());H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
tests=[]
def ck(n,g,e):tests.append(dict(name=n,observed=g,expected=e,passed=g==e));assert g==e,n
s={d:J(W/d/'TRACK-SUMMARY.json') for d in ('climate','supply','representative','contract')};A,B,C,D=s.values();N=J(P/'NATIVE-ORACLE-RESULTS.json');M=J(P/'FIXTURE-REGISTRY-INPUT.json');O=J(P/'CONTACT-ORACLE.json')
ck('prior originals',J(P/'PRIOR-LOCK.json')['originals'],1690)
for k,v in s.items():ck(k+' no production authorization',v['production_authorization'],False)
ck('global not qualified',A['global_qualified'],False);ck('no F06 rows',A['f06_qualified_rows_produced'],0);ck('previous failures preserved',A['prior_failures_preserved'],True)
ck('no physical water',B['actual_eligible_m3'],0);ck('no qualified source',B['qualified_sources'],0);ck('no qualified F06',B['F06_qualified'],False)
water=J(W/'supply/SOURCE-TO-SUPPLY.json');ck('source packets',len(water),60)
for i,r in enumerate(water):
 for k in ['qualified_source','actual_supply']:
  if k in r:ck(str(i)+' '+k,r[k],False)
 if 'actual_eligible_m3' in r:ck(str(i)+' no actual eligible',r['actual_eligible_m3'],0)
ck('no body actions',C['actual_body_actions'],0);ck('no action timing',C['actual_action_time_measured'],False);ck('no child actual step',C['child_step_off_pass'],0);ck('no actual grip',C['utensil_grip_verified'],False);ck('no body measurements',C['measured_LIVS_input_count'],0)
ck('legacy pass',D['legacy_PASS'],45);ck('candidate pass',D['candidate_PASS'],64);ck('candidate failure',D['candidate_FAIL'],0);ck('not full body',D['whole_body_contact_verified'],False);ck('no Windows test',D['windows_verified'],False)
ck('independent native checks',N['passed'],1108);ck('no independent failure',N['failed'],0)
for n in N['records']:
 k=n['layout'];m=next(x for x in M['variants'] if x['layout']==k);o=next(x for x in O['variants'] if x['layout']==k)
 ck(k+' registered',n['registered'],True);ck(k+' independent probes',n['probes'],134);ck(k+' exact stop',n['walk_expected_stop_mm'],o['expected_stop_xz_mm']);ck(k+' no gameplay',n['actual_gameplay'],False)
 for f in (k+'-fixture.tsv',k+'-contact-probes.txt',k+'-contact-walk.txt'):ck(k+' input identity '+f,H(P/f),H(W/'contract/input'/f))
 ck(k+' state independent',H(P/'native-oracle-evidence'/(k+'-walk')/'state.txt'),n['state_sha256'])
 ck(k+' state track identity',H(W/'contract/evidence'/(k+'-walk')/'state.txt'),n['state_sha256'])
out={'scope':'Four-track source and actual native fixture candidate join; no actual supply, body, gameplay or production','checks':tests,'passed':len(tests),'failed':0,'track_summary_hashes':{d:H(W/d/'TRACK-SUMMARY.json') for d in s},'native_registered_parts':66,'native_independent_probes':268,'actual_body_actions':0,'actual_supply':False,'actual_gameplay':False,'production_authorization':False}
(P/'JOIN-R07.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print('R07 join',len(tests),'pass')
