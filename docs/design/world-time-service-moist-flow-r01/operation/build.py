#!/usr/bin/env python3
"""Exact prior local-worker cohort partition plus route-aware scheduled staff duty."""
import json,gzip,hashlib,math,heapq,collections
from pathlib import Path
P=Path(__file__).resolve().parent.parent
D='w123-demand/pilot-demand.json';N='w123-terrain/pilot-network.json'
def read(p):
 f=P/p
 return json.loads(gzip.decompress(f.read_bytes()) if p.endswith('.gz') else f.read_bytes())
def sha(p):return hashlib.sha256((P/p).read_bytes()).hexdigest()
def earliest(adj,origin,dest,t):
 ds={origin:t}; paths={origin:[]}; q=[(t,origin)]
 while q:
  t,u=heapq.heappop(q)
  if t>ds[u]+1e-8:continue
  if u==dest:return t,paths[u]
  for v,w,start,end,wait,eid in adj[u]:
   a=max(t,start)+wait+w
   if a>end+1e-8 or a>=ds.get(v,math.inf)-1e-8:continue
   ds[v]=a;paths[v]=paths[u]+[eid];heapq.heappush(q,(a,v))
 return None,None
def add(adj,u,v,w,b,e,h,eid):
 adj[u].append((v,w,b,e,h,eid));adj[v].append((u,w,b,e,h,eid))
def graph(n,a,lifts):
 adj=collections.defaultdict(list)
 for e in n['edges']:
  if e['walk_ok']:add(adj,e['from'],e['to'],e['length_m']/66,0,1440,0,e['id'])
 for e in a['added_edges']:
  if not e['geometry_pass']:continue
  if e['kind']=='inclined_lift':
   if not lifts.get(e['id'],{}).get('conditional_edge_enabled'):continue
   cy=e['cycle'];w=cy['travel_seconds_one_way']/60;wait=cy['headway_seconds_per_direction']/60;beg,end=cy['opening_minutes']
  else:w=e['length_m']/e['planned_speed_m_s']/60;wait=0;beg,end=0,1440
  add(adj,e['from'],e['to'],w,beg,end,wait,e['id'])
 return adj
def plan_departure(adj,ori,dest,start,minimum=240,buffer=15):
 # Latest integer minute with one full headway at each lift and additional 15 min margin; no shared queue claim.
 goal=start-buffer
 a,path=earliest(adj,ori,dest,minimum)
 if a is None or a>goal:
  b=max(minimum, min(start,minimum));return b,a,path,'earliest_departure_only' 
 lo=minimum;hi=max(lo,goal)
 while lo<hi:
  m=(lo+hi+1)//2
  a,_=earliest(adj,ori,dest,m)
  if a is not None and a<=goal:lo=m
  else:hi=m-1
 a,path=earliest(adj,ori,dest,lo)
 return lo,a,path,'headway_proxy_with_15min_margin'
def main():
 demand={r['hub_id']:r for r in read(D)['pilots']}; network={r['hub_id']:r for r in read(N)['pilots']}
 variants=[];srcs=[D,N]
 for geom,tag,acc in [('compact','','w125-access/compact-network.json'),('conflict_pruned','pruned-','w125-access/conflict-pruned-network.json')]:
  opfile='w125-operation/'+tag+'operation-scenarios.json.gz';srcs.extend([acc,opfile])
  op=read(opfile);access={r['hub_id']:r for r in read(acc)['pilots'] if r['terrain']=='Hstrict'}
  for scen in ('candidate_75pct','targeted_100pct_upper'):
   hubs=[]
   for r in op['results']:
    if r['scenario']!=scen:continue
    h=r['hub_id']; a=graph(network[h],access[h],{e['edge_id']:e for e in r['lift_power_rows']})
    eps={e['cohort_id']:e for e in demand[h]['base_activity_ledger']['episodes'] if e['role']=='WORK'}
    fac={f['facility_id']:f for f in r['facilities']}
    people=[]; counts=collections.Counter()
    for w in r['assigned_staff']:
     cid=w['source_cohort_id']; worker=w['worker_id']; f=fac[w['facility_id']]; ori=w['origin_zone'];dt=f['node'];start,end=w['duty_span_min']; counts[cid]+=1
     dep,arr,path,reason=plan_departure(a,ori,dt,start)
     back,bpath=earliest(a,dt,ori,end)
     people.append(dict(hub_id=h,worker_id=worker,original_cohort_id=cid,cohort_id=cid,origin_zone=ori,facility_id=f['facility_id'],facility_node=dt,facility_role=f['role'],skill=w['skill'],role=w['skill'],job_kind=w['job_kind'],block=w['block'],departure_min=dep,depart_min=dep,duty_span_min=[start,end],shift_start_min=start,shift_end_min=end,work_min=w['work_min'],return_departure_min=end,planned_route_out_edge_ids=path,planned_route_back_edge_ids=bpath,planned_arrival_headway_no_queue_min=arr,planned_return_headway_no_queue_min=back,planned_on_time_proxy=(arr is not None and arr<=start),planned_return_proxy=(back is not None and back<=1440),departure_policy=reason,actual_skill_verified=False,original_work_departure_min=eps[cid]['departure_hour']*60,original_work_return_min=eps[cid]['return_departure_hour']*60))
    rest=[dict(cohort_id=cid,original_persons=e['persons'],replaced_persons=counts[cid],remaining_persons=e['persons']-counts[cid]) for cid,e in sorted(eps.items())]
    facility_rows=[dict(hub_id=h,facility_id=f['facility_id'],facility_node=f['node'],role=f['role'],staff_by_role=f['staff_by_role'],nominal_opening_min=f['opening_min'],planned_conditional_open=f['conditional_open'],persons_h=f['persons_h_for_replay'],concurrent=f['concurrent_for_replay'],actual_operating_verified=False) for f in fac.values()]
    hubs.append(dict(hub_id=h,workers=people,facilities=facility_rows,ordinary_work_cohorts=rest,local_worker_count_exact=r['local_worker_count_exact'],unassigned_worker_ids=r['ordinary_unassigned_worker_ids'],disabled_power_edge_refs=[dict(hub_id=h,edge_id=e['edge_id']) for e in r['lift_power_rows'] if not e['conditional_edge_enabled']]))
   variants.append(dict(geometry_case=geom,scenario=scen,hubs=hubs))
 res={'status':'Conditional planned staff duty, not actual arrival, qualifications, supply, service or world replay. Departure minute uses no shared queue and ordinary walking plus full headway per lift and 15 min margin; earliest 04:00. Actual simulation must replace exactly original WORK episodes, derive same mobility profiles and use shared transport queues. Staff work only after actual arrival within roster work intervals. Returns from actual location, no teleport. Facility customer capacity gated by onsite role coverage each tick; no actual operating claim.', 'source_sha256':{x:sha(x) for x in srcs},'variants':variants}
 (P/'w126-operation/staff-duty-plan.json').write_text(json.dumps(res,indent=1)+'\n')
 for v in variants:
  for h in v['hubs']:
   print(v['geometry_case'],v['scenario'],h['hub_id'],len(h['workers']),sum(w['planned_on_time_proxy'] for w in h['workers']),sum(w['planned_return_proxy'] for w in h['workers']))
if __name__=='__main__':main()
