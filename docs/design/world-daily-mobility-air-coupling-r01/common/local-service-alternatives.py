from pathlib import Path
import json,collections,heapq,math,hashlib
P=Path(__file__).resolve().parent.parent
def load(p):return json.loads((P/p).read_text())
np='w123-terrain/pilot-network.json';dp='w123-demand/pilot-demand.json'
network={p['hub_id']:p for p in load(np)['pilots']};demand={p['hub_id']:p for p in load(dp)['pilots']}
def distances(adj,i):
 ds={i:0.};q=[(0,i)]
 while q:
  x,a=heapq.heappop(q)
  if x>ds[a]+1e-9:continue
  for b,w in adj[a]:
   z=x+w
   if z<ds.get(b,math.inf)-1e-9:ds[b]=z;heapq.heappush(q,(z,b))
 return ds
results=[]
for i in network:
 city=network[i]; dem=demand[i]; ns={q['id']:q for q in city['nodes']}; orig={q['id'] for q in ns.values() if q['role']!='GRID'};rids=list(dem['residents_by_zone'])
 for terrain,key in [('K5','walk_K5_ok'),('Hstrict','walk_ok')]:
  adj=collections.defaultdict(list)
  for e in city['edges']:
   if e[key] and e['geometry_class']=='district':
    w=e['length_K5_m'] if terrain=='K5' else e['length_m'];adj[e['from']].append((e['to'],w));adj[e['to']].append((e['from'],w))
  dd={r:distances(adj,r) for r in rids}
  # Component grouping exact (no ground transport or access assumed if disconnected).
  components=[];todo=set(rids)
  while todo:
   r=sorted(todo)[0];c=sorted(set(dd[r])&todo);todo-=set(c);components.append(c)
  # For each separate component and each role, preserve original site and allocate an unassigned grid candidate only where needed.
  # Prefer same original native cell and ≥2 walk edges; each role unique site; no resident or original role location changed.
  used=set(orig);choices=[];missing=collections.Counter();served=0;baseline=0
  outbound=[q for q in dem['trips'] if q['direction']=='outbound']
  for c in components:
   for role in ['WORK','SCHOOL','SHOP','CLINIC','TRANSIT']:
    by={r:sum(q['persons'] for q in outbound if q['origin']==r and q['destination']==role) for r in c}
    count=sum(by.values())
    if count==0:continue
    existing=all(role in dd[r] for r in c)
    if existing:baseline+=count;served+=count;continue
    cand=[n for n in dd[c[0]] if n not in used and ns[n]['role']=='GRID' and ns[n]['nearest_native_cell_id']==city['center_native_cell_id'] and ns[n]['valid_land_territory_catchment'] and len(adj[n])>=2 and max(dd[r][n] for r in c)<=1200]
    # station/terminal not created just to recover demand: actual exterior connectivity remains absent.
    if role=='TRANSIT':cand=[]
    if not cand:missing[role]+=count;continue
    n=min(cand,key=lambda n:(sum(dd[r][n]*by[r] for r in c),n));used.add(n);served+=count
    choices.append({'role':role,'original_role_node_unchanged':role,'additional_candidate_grid_node':n,'residential_zones':c,'planned_unique_people_reached':count,'max_walk_path_m':max(dd[r][n] for r in c),'required_capacity_concurrent_or_service_unknown':True,'candidate_status':'geometry_only_additional_facility_not_constructed'})
  assert baseline<=served<=sum(q['persons'] for q in outbound)
  assert served+sum(missing.values())==sum(q['persons'] for q in outbound)
  results.append({'hub_id':i,'terrain':terrain,'resident_component_count':len(components),'requested_person_episodes':sum(q['persons'] for q in outbound),'fixed_role_reachable_episodes':baseline,'additional_role_candidate_geometry_reachable_episodes':served,'added_role_candidate_count':len(choices),'proposed_additional_roles':choices,'unresolved_by_role':dict(missing),'no_population_move':True})
summary={v:{k:sum(q[k] for q in results if q['terrain']==v) for k in ['requested_person_episodes','fixed_role_reachable_episodes','additional_role_candidate_geometry_reachable_episodes','added_role_candidate_count']} for v in ['K5','Hstrict']}
out={'status':'Synthetic detailed candidate geometry only, walk components, no built facility or verified throughput; no external travel recovered by moving TRANSIT. Capacity/land-use/ownership/actual operation gates not tested. Old roles remain and resources must exist.','source_sha256':{p:hashlib.sha256((P/p).read_bytes()).hexdigest() for p in [np,dp]},'summary':summary,'results':results}
(P/'w123-common/local-service-alternatives.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(summary,indent=2))
for r in results:
 if r['added_role_candidate_count']:print(r['hub_id'],r['terrain'],r['resident_component_count'],r['fixed_role_reachable_episodes'],r['additional_role_candidate_geometry_reachable_episodes'],r['added_role_candidate_count'],r['unresolved_by_role'])
