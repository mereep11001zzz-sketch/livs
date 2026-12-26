import json,pathlib,collections,copy,hashlib
P=pathlib.Path(__file__).resolve().parent.parent
A=json.loads((P/'w125-access/compact-network.json').read_text());audit=json.loads((P/'w125-access/audit.json').read_text());N={p['hub_id']:p for p in json.loads((P/'w123-terrain/pilot-network.json').read_text())['pilots']};D={p['hub_id']:p for p in json.loads((P/'w123-demand/pilot-demand.json').read_text())['pilots']};L={(p['hub_id'],p['terrain']):p for p in json.loads((P/'w123-common/local-service-alternatives.json').read_text())['results']}
def counts(h,t,es):
 p=N[h];k='_K5' if t=='K5' else '';out={}
 for mode in ('walk','stepfree'):
  adj=collections.defaultdict(set)
  for e in p['edges']:
   grade=e['max_grade_K5_pct'] if t=='K5' else e['max_grade_Hstrict_pct']
   if e['geometry_class']=='district' and e['walk'+k+'_ok'] and (mode=='walk' or grade<=5):adj[e['from']].add(e['to']);adj[e['to']].add(e['from'])
  for e in es:
   if mode=='stepfree' and e['kind']=='stairs':continue
   adj[e['from']].add(e['to']);adj[e['to']].add(e['from'])
  near={}
  for r in p['residential']:
   q=[r];s={r}
   while q:
    for v in adj[q.pop()]-s:q.append(v);s.add(v)
   near[r]=s
  rs={}
  for ep in D[h]['trips']:
   if ep['direction']!='outbound':continue
   r,role=ep['origin'],ep['destination'];targets=[role]+[z['additional_candidate_grid_node'] for z in L[(h,t)]['proposed_additional_roles'] if z['role']==role and r in z['residential_zones']]
   if any(v in near[r] for v in targets):rs[ep['trip_id']]=ep['persons']
  out[mode]=sum(rs.values())
 return out
res=[]
for p,r in zip(A['pilots'],audit['review']):
 h,t=p['hub_id'],p['terrain'];edges=p['added_edges'];conflicts=[set(z[:2]) for z in r['shared_grid_corridor_or_interior_crossing']]; removed=[]
 base=counts(h,t,edges)
 # Greedy conflict elimination prioritizes both geometry classes with stepfree priority, then shorter new works.
 while True:
  ids={e['id'] for e in edges};active=[pair for pair in conflicts if pair<=ids]
  if not active:break
  options=[]
  for id in sorted(set.union(*active)):
   es=[e for e in edges if e['id']!=id];c=counts(h,t,es);lost=(base['stepfree']-c['stepfree'],base['walk']-c['walk']);l=next(e['length_m'] for e in edges if e['id']==id)
   options.append((lost[0],lost[1],-sum(id in pair for pair in active),-l,id,es,c))
  _,_,_,_,id,edges,c=min(options,key=lambda z:z[:5]);removed.append(id)
 p['added_edges']=edges;p['conflict_prune_removed']=removed;p['no_shared_source_or_interior_crossing']=True
 res.append(dict(hub_id=h,terrain=t,removed_edges=removed,original=base,conflict_pruned=counts(h,t,edges),length_m=sum(e['length_m'] for e in edges),emergency_stair_length_m=sum(e.get('parameters',{}).get('emergency_egress',{}).get('length_m',0) for e in edges),kind_counts=dict(collections.Counter(e['kind'] for e in edges))))
A['status']='conflict-pruned sensitivity; removes overlapping source/interior corridors only, shared station/foundation/structure/power/rescue remain unverified';A['summary']=res;A['source_sha256']['compact_unpruned']=hashlib.sha256((P/'w125-access/compact-network.json').read_bytes()).hexdigest()
(P/'w125-access/conflict-pruned-network.json').write_text(json.dumps(A,indent=2)+'\n')
(P/'w125-access/conflict-pruned-summary.json').write_text(json.dumps(res,indent=2)+'\n')
for r in res:
 if r['removed_edges']:print(r)
import gzip
raw=(P/'w125-access/conflict-pruned-network.json').read_bytes();compressed=gzip.compress(raw,mtime=0)
(P/'w125-access/conflict-pruned-network.json.gz').write_bytes(compressed)
assert gzip.decompress(compressed)==raw
