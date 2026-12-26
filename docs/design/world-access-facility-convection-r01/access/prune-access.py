from pathlib import Path
import json,collections
P=Path(__file__).resolve().parent.parent
A=P/'w124-access/network-candidate.json';a=json.loads(A.read_text());n={p['hub_id']:p for p in json.loads((P/'w123-terrain/pilot-network.json').read_text())['pilots']};d={p['hub_id']:p for p in json.loads((P/'w123-demand/pilot-demand.json').read_text())['pilots']};alt={(p['hub_id'],p['terrain']):p for p in json.loads((P/'w123-common/local-service-alternatives.json').read_text())['results']}
def eval(p,terrain,edges,mode):
 h=p['hub_id'];key='_K5' if terrain=='K5' else '';adj=collections.defaultdict(set)
 for e in p['edges']:
  g=e['max_grade_K5_pct'] if terrain=='K5' else e['max_grade_Hstrict_pct']
  if e['geometry_class']=='district' and e['walk'+key+'_ok'] and (mode!='accessible' or g<=5):
   adj[e['from']].add(e['to']);adj[e['to']].add(e['from'])
 for e in edges:
  if mode=='accessible' and e['kind']!='ramp':continue
  adj[e['from']].add(e['to']);adj[e['to']].add(e['from'])
 reach={}
 for r in p['residential']:
  vis={r};q=[r]
  while q:
   for b in adj[q.pop()]-vis:vis.add(b);q.append(b)
  reach[r]=vis
 reached=set()
 for e in d[h]['trips']:
  if e['direction']!='outbound':continue
  r=e['origin'];role=e['destination'];dests=[role]+[v['additional_candidate_grid_node'] for v in alt[(h,terrain)]['proposed_additional_roles'] if v['role']==role and r in v['residential_zones']]
  if any(v in reach[r] for v in dests):reached.add(e['trip_id'])
 return reached
for r,s in zip(a['pilots'],a['summary']):
 p=n[r['hub_id']];terrain=r['terrain'];edges=r['added_edges'];before=len(edges)
 targets=[eval(p,terrain,edges,mode) for mode in ('walk','accessible')]
 # Preserve all originally reached trip identities, not only counts, and minimize candidate additions by deletion.
 for e in sorted(edges,key=lambda e:e['length_m'],reverse=True):
  trial=[v for v in edges if v['id']!=e['id']]
  if all(eval(p,terrain,trial,m)==t for m,t in zip(('walk','accessible'),targets)):edges=trial
 r['added_edges']=edges;r['construction_candidate_pruning']={'initial_connectivity_tree_edges':before,'retained_demand_necessary_edges':len(edges),'preserved_all_reachable_trip_IDs':True}
 s['selected_ramps']=sum(e['kind']=='ramp' for e in edges);s['selected_stairs']=sum(e['kind']=='stairs' for e in edges)
 print(r['hub_id'],terrain,before,'->',len(edges),s['selected_ramps'],s['selected_stairs'],flush=True)
A.write_text(json.dumps(a,indent=2)+'\n')
