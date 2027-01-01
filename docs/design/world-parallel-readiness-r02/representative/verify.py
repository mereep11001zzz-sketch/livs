import json,hashlib,math,pathlib
import evaluate as E
D=pathlib.Path(__file__).parent
j=lambda p:json.loads((D/p).read_text()); R=j('results.json'); U=j('uniform-results.json'); B=j('bridge-results.json'); S=j('simultaneous-results.json'); A=j('proxy-asset-input.json'); checks=[]
def ck(label,ok):
 checks.append({'check':label,'pass':bool(ok)});assert ok,label
ck('four source hashes and optional refetch copy',E.source_verify()==R['source_evidence']==U['source_evidence'])
for name,x,expect in [('uniform',U,4),('taper',R,12)]:
 ck(name+' 42 unique cases',len(x['static_rows'])==len({(r['seat'],r['profile']) for r in x['static_rows']})==42)
 ck(name+' static count',sum(r['status']=='PROXY_GEOMETRY_PASS' for r in x['static_rows'])==expect)
 ck(name+' 6 assigned traces',len(x['assigned_trajectories'])==6 and all(len(r['transfer_pulled']['samples'])==41 for r in x['assigned_trajectories']))
 ck(name+' no continuous sampled transfer',all(r['transfer_pulled']['status']=='SAMPLED_PROXY_FAIL' for r in x['assigned_trajectories']))
 ck(name+' matched 18 control expectations',len(x['matched_controls'])==18 and all(r['matched_control_pass'] for r in x['matched_controls']))
ck('R02 assigned 6 static passes',sum(r['assigned'] and r['status']=='PROXY_GEOMETRY_PASS' for r in R['static_rows'])==6)
ck('uniform assigned 0 passes',not any(r['assigned'] and r['status']=='PROXY_GEOMETRY_PASS' for r in U['static_rows']))
ck('6 actor pair sampled clearances',len(S['pairs'])==6 and all(r['minimum_sampled_capsule_clearance_m']>=.38 for r in S['pairs']))
ck('18 budget sensitivity rows',len(B['rows'])==6 and all(len(r['time_budget_only'])==3 for r in B['rows']))
ck('clock 900*37/288 exactly 115.625; actual time not measured',B['physical_budget_s']==900*37/288 and B['actual_action_time_measured']==False)
ck('meal upright reach fails all 6',all(r['meal_arm_proxy']['status']=='REACH_LENGTH_FAIL' for r in B['rows']))
ck('pulled translation geometry only adults',sum(r['chair_translation']['status']=='SAMPLED_GEOMETRY_ONLY_PASS' for r in B['rows'])==4)
ck('2 layouts and 6 unique asset identities',len(A['variants'])==2 and len({s['fixture_id'] for v in A['variants'] for s in v['seated_body_inputs']})==6)
for v in A['variants']:
 original=next(x for x in E.X['variants'] if x['variant_id']==v['variant_id']);ck(v['variant_id']+' same table parts/routes',v['table_parts']==original['table_parts'] and v['route_receipts']==original['routes'])
 for s in v['seat_geometry']:
  o=next(x for x in original['seats'] if x['seat_id']==s['seat_id']);ck(s['seat_id']+' exact geometry',s['world_parts']==o['world_parts'] and s['footrest_box_XYZ_m']==o['footrest_box_XYZ_m'])
for path in ('assigned-contact-and-transfer.png','profile-fit-sensitivity.png'):ck(path,(D/path).read_bytes().startswith(b'\x89PNG'))
(D/'verification.json').write_text(json.dumps({'scope':'Numerical artifact consistency and exact source identities; no physical or runtime qualification','checks':checks,'passed':sum(c['pass'] for c in checks)},indent=2)+'\n');print(len(checks),'artifact checks PASS')
