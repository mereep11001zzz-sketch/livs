from pathlib import Path
import json,hashlib,heapq,math,collections,sys
P=Path(__file__).resolve().parent.parent
PRUNED='--pruned' in sys.argv
O='w125-operation/pruned-operation-scenarios.json' if PRUNED else 'w125-operation/operation-scenarios.json';A='w125-access/conflict-pruned-network.json' if PRUNED else 'w125-access/compact-network.json';N='w123-terrain/pilot-network.json';D='w123-demand/pilot-demand.json'
def read(f):return json.loads((P/f).read_text())
op=read(O);n={r['hub_id']:r for r in read(N)['pilots']};d={r['hub_id']:r for r in read(D)['pilots']};c={r['hub_id']:r for r in read(A)['pilots'] if r['terrain']=='Hstrict'}
def earliest(adj,s,t0,target,headway):
 if s==target:return t0
 ds={s:t0};q=[(t0,s)]
 while q:
  t,i=heapq.heappop(q)
  if t>ds[i]+1e-8:continue
  if i==target:return t
  for j,travel,start,end,wait in adj[i]:
   depart=max(t,start)+(wait if headway else 0)
   arrive=depart+travel
   if arrive>end+1e-8:continue
   if arrive<ds.get(j,math.inf)-1e-8:ds[j]=arrive;heapq.heappush(q,(arrive,j))
 return None
# Synthetic local worker IDs referenced by assignment (ID format exact W123 cohort plus serial).
workers={}
for hub,dem in d.items():
 ids={}
 for e in dem['base_activity_ledger']['episodes']:
  if e['role']=='WORK':
   for j in range(1,e['persons']+1):ids[e['cohort_id']+'#'+str(j).zfill(3)]=e['origin_zone']
 workers[hub]=ids
rows=[]
for row in op['results']:
 hub=row['hub_id'];adj=collections.defaultdict(list);base=workers[hub];assigned=row['assigned_staff'];other=set(row['ordinary_unassigned_worker_ids'])
 ids={x['worker_id'] for x in assigned};assert len(ids)==len(assigned) and not ids&other and ids|other==set(base)
 assert len(assigned)<=row['staff_candidate_budget'] and all(base[x['worker_id']]==x['origin_zone'] for x in assigned)
 for e in n[hub]['edges']:
  if e['walk_ok']:
   w=e['length_m']/1.1/60
   adj[e['from']].append((e['to'],w,0,1440,0));adj[e['to']].append((e['from'],w,0,1440,0))
 lifts={e['edge_id']:e for e in row['lift_power_rows']}
 for e in c[hub]['added_edges']:
  if not e['geometry_pass']:continue
  if e['kind']=='inclined_lift':
   if not lifts.get(e['id'],{}).get('conditional_edge_enabled'):continue
   cy=e['cycle'];w=cy['travel_seconds_one_way']/60;wait=cy['headway_seconds_per_direction']/60;beg,end=cy['opening_minutes']
  else:w=e['length_m']/e['planned_speed_m_s']/60;wait=0;beg,end=0,1440
  adj[e['from']].append((e['to'],w,beg,end,wait));adj[e['to']].append((e['from'],w,beg,end,wait))
 fac={f['facility_id']:f for f in row['facilities']};records=[]
 # Time-independent graph but schedules: earliest departure at 04:00 test; lift starts at 05:00. Worst headway ignored for optimistic, added per edge for nominal conservative.
 for x in assigned:
  f=fac[x['facility_id']];z=x['origin_zone'];target=f['node'];s,e=x['duty_span_min'];assert 0<=s<e<=1440
  earliest0=earliest(adj,z,240,target,False);back0=earliest(adj,target,e,z,False);earliest1=earliest(adj,z,240,target,True);back1=earliest(adj,target,e,z,True)
  permissive=earliest0 is not None and earliest0<=s+1e-9 and back0 is not None and back0<=1440+1e-9
  head=earliest1 is not None and earliest1<=s+1e-9 and back1 is not None and back1<=1440+1e-9
  records.append({'worker_id':x['worker_id'],'original_cohort_id':x['source_cohort_id'],'assigned_facility':f['facility_id'],'origin_zone':z,'planned_duty':x['duty_span_min'],'earliest_arrival_no_queue':earliest0,'earliest_return_no_queue':back0,'nominal_worst_headway_arrival_no_queue':earliest1,'nominal_worst_headway_return_no_queue':back1,'optimistic_route_shift_compatible':permissive,'headway_proxy_shift_compatible':head})
 by=collections.defaultdict(list)
 for z in records:by[z['assigned_facility']].append(z)
 open_sites=[r['facility_id'] for r in row['facilities'] if r.get('conditional_open')]
 fully=[i for i in open_sites if by[i] and all(r['optimistic_route_shift_compatible'] for r in by[i])]
 rows.append({'scenario':row['scenario'],'hub_id':hub,'local_worker_population':len(base),'assigned_staff':len(assigned),'unassigned_worker_count':len(other),'conditional_open_sites_before_commute':len(open_sites),'all_assigned_worker_optimistic_commute_compatible_sites':len(fully),'not_all_qualified_staff_commute_compatible_sites':sorted(set(open_sites)-set(fully)),'optimistic_compatible_workers':sum(r['optimistic_route_shift_compatible'] for r in records),'headway_proxy_compatible_workers':sum(r['headway_proxy_shift_compatible'] for r in records),'records':records})
out={'scope':'Independent conditional staff commute compatibility. Worker IDs partition the existing local WORK pool; not extra passenger episodes. Assume all staff ordinary walking, earliest home departure04:00, lift opening mandatory, optimistic instant departure vs one full per-edge headway, no queue/shared cabin competition or actual qualified staff. Original life schedule must be changed before simultaneous operation and passenger simulation can claim same world; no actual operation. Unreachable even optimistic is a blocker for that assignment/scenario.','source_sha256':{x:hashlib.sha256((P/x).read_bytes()).hexdigest() for x in [O,A,N,D]},'rows':rows}
(P/('w125-root/staff-trip-compatibility-pruned.json' if PRUNED else 'w125-root/staff-trip-compatibility.json')).write_text(json.dumps(out,indent=1)+'\n')
for r in rows:
 if r['scenario'] in ['candidate_75pct','targeted_75pct_upper','targeted_100pct_upper','power_outage']:
  print(r['scenario'],r['hub_id'],r['assigned_staff'],r['optimistic_compatible_workers'],r['headway_proxy_compatible_workers'],r['conditional_open_sites_before_commute'],r['all_assigned_worker_optimistic_commute_compatible_sites'])
