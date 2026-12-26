#!/usr/bin/env python3
"""Matching sensitivity: preserve each synthetic worker's skill, swap compatible job slots only."""
import json,collections,functools
from pathlib import Path
from build import P,read,graph,earliest,plan_departure,sha,N
src='w126-operation/staff-duty-plan.json'
plan=read(src); network={r['hub_id']:r for r in read(N)['pilots']}
rows=[]
for v in plan['variants']:
 pr=v['geometry_case']=='conflict_pruned'; ap='w125-access/'+('conflict-pruned-network.json' if pr else 'compact-network.json')
 access={r['hub_id']:r for r in read(ap)['pilots'] if r['terrain']=='Hstrict'}
 op=read('w125-operation/'+('pruned-' if pr else '')+'operation-scenarios.json.gz')
 for h in v['hubs']:
  hid=h['hub_id']; raw=next(r for r in op['results'] if r['hub_id']==hid and r['scenario']==v['scenario'])
  adj=graph(network[hid],access[hid],{e['edge_id']:e for e in raw['lift_power_rows']})
  @functools.lru_cache(None)
  def feasible(origin,dest,start,end,minimum):
   x,_=earliest(adj,origin,dest,minimum);y,_=earliest(adj,dest,origin,end)
   return x is not None and y is not None and x<=start and y<=1440
  by=collections.defaultdict(list)
  for w in h['workers']:by[w['skill']].append(w)
  results=[]
  # Exact maximum bipartite matching over same skill. No worker moved across skills.
  for minimum in (240,180):
   matches=[]; changed=0
   for skill,workers in sorted(by.items()):
    options=[[j for j,t in enumerate(workers) if feasible(w['origin_zone'],t['facility_node'],*t['duty_span_min'],minimum)] for w in workers]
    for i,opts in enumerate(options):
     if i in opts:opts.remove(i);opts.insert(0,i)
    assigned={}
    def augment(i,seen):
     for j in options[i]:
      if j in seen:continue
      seen.add(j)
      if j not in assigned or augment(assigned[j],seen):assigned[j]=i;return True
     return False
    for i in range(len(workers)):augment(i,set())
    assert len(set(assigned.values()))==len(assigned)
    remaining_i=[i for i in range(len(workers)) if i not in assigned.values()]
    remaining_j=[j for j in range(len(workers)) if j not in assigned]
    pairs=list(assigned.items())+list(zip(remaining_j,remaining_i))
    for j,i in sorted(pairs):
     w,t=workers[i],workers[j]
     dep,arr,path,reason=plan_departure(adj,w['origin_zone'],t['facility_node'],t['shift_start_min'],minimum)
     back,bpath=earliest(adj,t['facility_node'],w['origin_zone'],t['shift_end_min'])
     matches.append(dict(worker_id=w['worker_id'],original_cohort_id=w['original_cohort_id'],origin_zone=w['origin_zone'],skill=skill,facility_id=t['facility_id'],slot_previous_worker_id=t['worker_id'],duty_span_min=t['duty_span_min'],work_min=t['work_min'],departure_min=dep,arrival_proxy_min=arr,return_proxy_min=back,route_out=path,route_back=bpath,compatible=j in assigned))
     changed+=i!=j
   assert len(matches)==len(h['workers'])==len({m['worker_id'] for m in matches})
   results.append({'earliest_departure_min':minimum,'matched_both_proxy':sum(m['compatible'] for m in matches),'reassigned_worker_count':changed,'matches':matches})
  rows.append(dict(geometry_case=v['geometry_case'],scenario=v['scenario'],hub_id=hid,original_compatible_both=sum(w['planned_on_time_proxy'] and w['planned_return_proxy'] for w in h['workers']),workers=len(h['workers']),alternatives=results))
out={'status':'Isolated same hypothetical skill maximum matching (not replayed); exact population and role jobs retained, no skill invention. Match criterion on-time plus home by midnight under ordinary walk/full-headway no shared queue. 03:00 departure is sensitivity only, affects life/rest; not automatically adopted.','source_sha256':{src:sha(src)},'rows':rows}
(P/'w126-operation/alternative-matching.json').write_text(json.dumps(out,indent=1)+'\n')
for r in rows:print(r['geometry_case'],r['scenario'],r['hub_id'],r['original_compatible_both'],[(x['matched_both_proxy'],x['reassigned_worker_count']) for x in r['alternatives']])
