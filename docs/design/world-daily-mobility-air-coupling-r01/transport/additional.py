#!/usr/bin/env python3
"""Root's synthetic additional role geometry; no population relocation.
Keep original role ID node & reserve; split gate and concurrent budgets integer-exact.
"""
import json
from pathlib import Path
from run import load,N,D,M,build,save_gzip,validate_paths,sha
from tours import simulate_tours,OPEN
P=Path('w123-transport');A=Path('w123-common/local-service-alternatives.json');B=Path('w123-common/role-capacity-split.json')
ns={p['hub_id']:p for p in load(N)['pilots']};ds={p['hub_id']:p for p in load(D)['pilots']}
alt={(p['hub_id'],p['terrain']):p for p in load(A)['results']};budget={(p['hub_id'],p['terrain']):p for p in load(B)['results']}
def alloc(sites,role,budget,key_min,key80):
    if budget is None:return {s['node_id']:None for s in sites}|{role:None}
    a={s['node_id']:s[key_min] for s in sites};a.setdefault(role,0);assert sum(a.values())<=budget
    for s in sites:
        i=s['node_id'];add=min(s[key80]-a[i],budget-sum(a.values()));a[i]+=add
    a[role]+=budget-sum(a.values())
    assert sum(a.values())==budget
    return a
out=[]
for hid,n in ns.items():
 for terra in ['Hstrict']:
  d=ds[hid];ar=alt[hid,terra];br=budget[hid,terra];sc=dict(speed=1,edge_capacity=1,facility_capacity=1,all_walk=True)
  c=build(n,d,terra,sc);mapping={(q['role'],z):q['additional_candidate_grid_node'] for q in ar['proposed_additional_roles'] for z in q['residential_zones']}
  newfac=[]
  for r in br['role_results']:
    role=r['role'];a=alloc(r['sites'],role,r['base_gate_budget'],'min_hourly_gate_movements','at_80pct_target_gate');b=alloc(r['sites'],role,r['base_slot_budget'],'min_concurrent_slots','at_80pct_target_slots')
    for node,gate in a.items():
       fid=role if node==role else role+'@'+node
       newfac.append(dict(id=fid,role=role,node=node,persons_h=gate,concurrent=b[node],opening_min=[[60*i for i in OPEN[role]]]))
  c['facilities']=newfac
  c['episodes']=[dict(e,facility_id=e['role']+'@'+mapping[e['role'],e['origin_zone']] if (e['role'],e['origin_zone']) in mapping else e['role']) for e in c['episodes']]
  a=simulate_tours(c,sc);a.update(hub_id=hid,terrain=terra,scenario='additional_roles_walk_only',facility_allocations=newfac,validated_edge_visits=validate_paths(c,a))
  assert a['totals']['requested_tours']-a['totals']['out_no_path']==ar['additional_role_candidate_geometry_reachable_episodes']
  out.append(a);print(hid,a['totals'],flush=True)
save_gzip(P/'additional-Hstrict.json.gz',{'source_sha256':{str(x):sha(x) for x in [A,B,N,D,M]},'results':out})
(P/'additional-Hstrict-summary.json').write_text(json.dumps([{k:a[k] for k in ['hub_id','scenario','totals','peak_edge_queue','peak_facility_queue','peak_concurrent','facility_allocations']} for a in out],indent=2)+'\n')
