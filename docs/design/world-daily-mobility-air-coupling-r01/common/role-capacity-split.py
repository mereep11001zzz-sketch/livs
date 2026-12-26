from pathlib import Path
import json,collections,math
P=Path(__file__).resolve().parent.parent
def read(x):return json.loads((P/x).read_text())
d={r['hub_id']:r for r in read('w123-demand/pilot-demand.json')['pilots']}
audit={r['hub_id']:r for r in read('w123-common/independent-mobility-audit.json')['pilots']}
a=read('w123-common/local-service-alternatives.json')
results=[]
for rec in a['results']:
 i=rec['hub_id'];terrain=rec['terrain'];dem=d[i];paths=audit[i]['scenarios'][terrain+'_walk']['shortest_path_m_by_origin_role'];choices=rec['proposed_additional_roles'];roles=collections.defaultdict(list)
 for e in dem['base_activity_ledger']['episodes']:
  r=e['role'];z=e['origin_zone']
  node=r if paths[z][r] is not None else next((p['additional_candidate_grid_node'] for p in choices if p['role']==r and z in p['residential_zones']),None)
  if node is not None:roles[r].append((node,e))
 out=[]
 for r,es in roles.items():
  grouped=collections.defaultdict(list)
  for n,e in es:grouped[n].append(e)
  demand_rows=[]
  for n,ee in grouped.items():
   enter=[0]*24;leave=[0]*24;occ=[0]*24
   for e in ee:
    p=e['persons'];h0=e['departure_hour'];h1=e['return_departure_hour'];enter[h0]+=p;leave[h1]+=p
    if r!='TRANSIT':
     for h in range(h0,h1):occ[h]+=p
   min_throughput=max(x+y for x,y in zip(enter,leave));min_occ=max(occ)
   demand_rows.append({'node_id':n,'episode_people':sum(e['persons'] for e in ee),'min_hourly_gate_movements':min_throughput,'min_concurrent_slots':min_occ,'at_80pct_target_gate':math.ceil(min_throughput/.8),'at_80pct_target_slots':math.ceil(min_occ/.8)})
  f=dem['facilities'][r];gate=f['capacity_persons_per_hour'];slots=f['capacity_concurrent_persons']
  g=sum(x['min_hourly_gate_movements'] for x in demand_rows);s=sum(x['min_concurrent_slots'] for x in demand_rows);g80=sum(x['at_80pct_target_gate'] for x in demand_rows);s80=sum(x['at_80pct_target_slots'] for x in demand_rows)
  out.append({'role':r,'base_gate_budget':gate,'base_slot_budget':slots,'sites':demand_rows,'split_min_gate':g,'split_min_slots':s,'split_80pct_gate':g80,'split_80pct_slots':s80,'minimum_within_budget':g<=gate and (r=='TRANSIT' or s<=slots),'target80_within_budget':g80<=gate and (r=='TRANSIT' or s80<=slots)})
 results.append({'hub_id':i,'terrain':terrain,'role_results':out,'reachable_episode_people_checked':sum(x['episode_people'] for r in out for x in r['sites'])})
 assert results[-1]['reachable_episode_people_checked']==rec['additional_role_candidate_geometry_reachable_episodes']
print([(x['hub_id'],x['terrain'],[(r['role'],r['minimum_within_budget'],r['target80_within_budget']) for r in x['role_results'] if len(r['sites'])>1]) for x in results if any(len(r['sites'])>1 for r in x['role_results'])])
summ={v:{'multi_site_role_rows':sum(len(r['sites'])>1 for x in results if x['terrain']==v for r in x['role_results']),'min_budget_fail':sum(len(r['sites'])>1 and not r['minimum_within_budget'] for x in results if x['terrain']==v for r in x['role_results']),'target80_budget_fail':sum(len(r['sites'])>1 and not r['target80_within_budget'] for x in results if x['terrain']==v for r in x['role_results'])} for v in ['K5','Hstrict']}
(P/'w123-common/role-capacity-split.json').write_text(json.dumps({'scope':'No travel delay or queue replay; nominal schedule lower-bound capacity split. Facilities not constructed; transit external service not recovered. Existing facility references and population unchanged. Min and 80% target allocation are scenario only.','summary':summ,'results':results},indent=2)+'\n')
print(summ)
