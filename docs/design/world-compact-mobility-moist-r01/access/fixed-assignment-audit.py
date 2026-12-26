from pathlib import Path
import json,collections
P=Path(__file__).resolve().parent.parent;src=lambda p:json.loads((P/p).read_text());N={p['hub_id']:p for p in src('w123-terrain/pilot-network.json')['pilots']};D={p['hub_id']:p for p in src('w123-demand/pilot-demand.json')['pilots']};L={(p['hub_id'],p['terrain']):p for p in src('w123-common/local-service-alternatives.json')['results']}
def counts(h,t,es):
 p=N[h];k='_K5' if t=='K5' else '';out={};mapping={(q['role'],z):q['additional_candidate_grid_node']for q in L[(h,t)]['proposed_additional_roles']for z in q['residential_zones']}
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
  ok=0;miss=collections.Counter()
  for ep in D[h]['trips']:
   if ep['direction']!='outbound':continue
   r,role=ep['origin'],ep['destination'];dest=mapping.get((role,r),role)
   if dest in near[r]:ok+=ep['persons']
   else:miss[role]+=ep['persons']
  out[mode]={'reachable':ok,'missing_by_role':dict(miss)}
 return out
rows=[]
for phase,file in [('W124','w124-access/network-candidate.json'),('W125compact','w125-access/compact-network.json'),('W125conflictpruned','w125-access/conflict-pruned-network.json')]:
 for p in src(file)['pilots']:
  h,t=p['hub_id'],p['terrain'];rows.append({'phase':phase,'hub_id':h,'terrain':t,**counts(h,t,p['added_edges'])})
overall={}
for phase in set(p['phase'] for p in rows):
 overall[phase]={t:{m:sum(p[m]['reachable']for p in rows if p['phase']==phase and p['terrain']==t)for m in ['walk','stepfree']}for t in ['K5','Hstrict']}
print(json.dumps(overall,indent=2))
(P/'w125-access/fixed-assignment-audit.json').write_text(json.dumps({'scope':'Fixed W123 local facility assignment, geometry reach only. Different from role-union upper bound. Does not account facility capacity or operational availability.', 'overall':overall,'rows':rows},indent=2)+'\n')
