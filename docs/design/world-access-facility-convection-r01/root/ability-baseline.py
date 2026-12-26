from pathlib import Path
import json,heapq,math,collections,hashlib
P=Path(__file__).resolve().parent.parent
def load(f):return json.loads((P/f).read_text())
netf='w123-terrain/pilot-network.json';demf='w123-demand/pilot-demand.json';altf='w123-common/local-service-alternatives.json'
d={x['hub_id']:x for x in load(demf)['pilots']};n={x['hub_id']:x for x in load(netf)['pilots']}
alt={(x['hub_id'],x['terrain']):x for x in load(altf)['results']}
def ds(adj,s):
 dist={s:0};q=[(0,s)]
 while q:
  v,u=heapq.heappop(q)
  if v>dist[u]+1e-9:continue
  for j,w in adj[u]:
   vv=v+w
   if vv<dist.get(j,math.inf)-1e-9:dist[j]=vv;heapq.heappush(q,(vv,j))
 return dist
rows=[]
for i,p in n.items():
 for terrain in ['K5','Hstrict']:
  # Use identical source geometry and role destination as W123; no rerouting destination by ability.
  prior=alt[i,terrain]['proposed_additional_roles']; full=collections.defaultdict(list)
  for e in p['edges']:
   if e['walk_ok' if terrain=='Hstrict' else 'walk_K5_ok'] and e['geometry_class']=='district':
    w=e['length_m' if terrain=='Hstrict' else 'length_K5_m'];full[e['from']].append((e['to'],w));full[e['to']].append((e['from'],w))
  origdist={r:ds(full,r) for r in d[i]['residents_by_zone']}
  episodes=[]
  for ep in d[i]['base_activity_ledger']['episodes']:
   z=ep['origin_zone'];role=ep['role'];target=role if role in origdist[z] else next((q['additional_candidate_grid_node'] for q in prior if q['role']==role and z in q['residential_zones']),role)
   episodes.append((z,target,ep['persons'],role))
  for lim in [5,100/12,12]:
   a=collections.defaultdict(list)
   for e in p['edges']:
    if e['walk_ok' if terrain=='Hstrict' else 'walk_K5_ok'] and e['geometry_class']=='district' and e['max_grade_'+terrain+'_pct']<=lim+1e-9:
     w=e['length_m' if terrain=='Hstrict' else 'length_K5_m'];a[e['from']].append((e['to'],w));a[e['to']].append((e['from'],w))
   dd={r:ds(a,r) for r in d[i]['residents_by_zone']}
   good=0;km=0;missing=collections.Counter()
   for z,target,c,role in episodes:
    if target in dd[z]:good+=c;km+=c*dd[z][target]/1000
    else:missing[role]+=c
   rec={'hub_id':i,'terrain':terrain,'grade_limit_pct':lim,'requested_episodes':sum(x[2] for x in episodes),'nominal_path_feasible':good,'nominal_person_km_oneway':km,'unreachable_by_role':dict(missing)}
   rows.append(rec)
  assert rows[-1]['nominal_path_feasible']==alt[i,terrain]['additional_role_candidate_geometry_reachable_episodes']
summary={}
for v in ['K5','Hstrict']:
 summary[v]=[]
 for lim in [5,100/12,12]:
  matches=[q for q in rows if q['terrain']==v and q['grade_limit_pct']==lim]
  summary[v].append(dict(grade_limit_pct=lim,requested=sum(q['requested_episodes'] for q in matches),nominal_path_feasible=sum(q['nominal_path_feasible'] for q in matches)))
out={'scope':'Same 7414 hypothetical activities; all-person grade thresholds are independent hypothetical stress tests, NOT population disability prevalence. Exact W123 role mapping frozen. Only path geometry; no curb/cross slope/surface/stairs/door/capacity/time/operating claim.','source_sha256':{f:hashlib.sha256((P/f).read_bytes()).hexdigest() for f in [netf,demf,altf]},'summary':summary,'rows':rows}
(P/'w124-root/ability-baseline.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(summary,indent=2))
