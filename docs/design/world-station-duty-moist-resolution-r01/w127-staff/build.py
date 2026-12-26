#!/usr/bin/env python3
"""W127 same-worker/skill slot matching and earlier departure optimization.
No actual qualifications, consent or arrival claims. Final time-table replay is separate."""
import collections,copy,functools,gzip,hashlib,json,math,statistics,sys
from pathlib import Path
import numpy as np
from scipy.optimize import linear_sum_assignment
P=Path(__file__).resolve().parent;B=P.parent
sys.path.insert(0,str(B/'w126-daily'))
import replay as R
from pairsafe import split_count
from profiles import profile_routes
from sim import shortest
src=B/'w126-operation/staff-duty-plan.json'
station=B/'w126-access/station-network.json'
daily=B/'w126-daily/terrace75-normal.json.gz'
base=json.loads(src.read_bytes()); events=json.loads(gzip.decompress(daily.read_bytes()))
acc=R.station_access(station)
sc=dict(R.BASE,stepfree_pct=10)
# Baseline demand inference is explicitly conditional on the 10% profile scenario; no person added.
def profile_map(city):
 d={}
 for e in city['episodes']:
  if e['role']!='WORK':continue
  cid=e['cohort_id'];n=e['persons'];sf=split_count(n,(90,10))[1]
  ids=[cid+'#'+str(k).zfill(3) for k in range(1,n+1)]
  sfids=set(sorted(ids,key=lambda x:hashlib.sha256(x.encode()).digest())[:sf])
  d.update({i:'stepfree' if i in sfids else 'ordinary' for i in ids})
 return d
def plan_hub(h,match,stagger,exact_duration=False):
 city=R.old.build_city(h['hub_id']);R.old.edge_updates(city,h['hub_id'],acc)
 profiles=profile_map(city);es={e['id']:e for e in city['edges']}
 nodes={n['id']:n for n in city['nodes']}
 gs={p:profile_routes(nodes,list(es.values()),p,sc) for p in ('ordinary','stepfree')}
 @functools.lru_cache(None)
 def route(p,o,d):return shortest(gs[p],o,d)
 def calc(p,o,d,dep):
  path,_=route(p,o,d)
  if path is None:return None,None,None
  t=dep*12;u=o;nl=0
  for eid,n in path:
   e=es[eid]
   if e.get('access_class')=='lift':
    head=e['lift_direction_headway_ticks'];tt=e['lift_travel_ticks'];beg,end=e['lift_opening_min'];offset=0 if u==e['a'] else head//2
    first=beg*12+offset
    t=first+max(0,math.ceil((t-first)/head))*head+tt
    if t>end*12:return None,path,nl
    nl+=1
   else:t+=n
   u=e['b'] if u==e['a'] else e['a']
  assert u==d
  return t/12,path,nl
 def cost(w,t):
  p=profiles[w['worker_id']];a,b=t['shift_start_min'],t['shift_end_min']
  x,path,nl=calc(p,w['origin_zone'],t['facility_node'],240)
  y,path2,nl2=calc(p,t['facility_node'],w['origin_zone'],b)
  if x is None or y is None: return 1e7 + (w['worker_id']!=t['worker_id'])
  _,s=route(p,w['origin_zone'],t['facility_node']);_,s2=route(p,t['facility_node'],w['origin_zone'])
  return 1e5*(x>a or y>1440)+1000*(max(0,x-a)+max(0,y-1440)) + 30*(nl+nl2) + (s+s2)/12 + (w['worker_id']!=t['worker_id'])*0.05
 groups=collections.defaultdict(list)
 for w in h['workers']:
  key=(w['skill'],w['shift_end_min']-w['shift_start_min'],tuple(tuple(x) for x in w['work_min']),tuple(w['duty_span_min'])) if exact_duration else (w['skill'],)
  groups[key].append(w)
 new=[]
 for skill,ws in sorted(groups.items()):
  pairs=zip(range(len(ws)),range(len(ws)))
  if match:pairs=zip(*linear_sum_assignment(np.array([[cost(w,t) for t in ws] for w in ws])))
  for i,j in pairs:
   w,t=ws[i],ws[j];v=copy.deepcopy(w)
   for k in ('facility_id','facility_node','facility_role','job_kind','block','duty_span_min','shift_start_min','shift_end_min','work_min','return_departure_min'):v[k]=copy.deepcopy(t[k])
   v['slot_previous_worker_id']=t['worker_id'];v['profile_sensitivity']=profiles[w['worker_id']]
   p=profiles[w['worker_id']];o=w['origin_zone'];d=t['facility_node'];a,b=t['duty_span_min']
   if match:
    # Find latest integer departure with at least 15min buffer, 04:00 floor.
    dep=240
    lo,hi=240,max(240,a-15)
    while lo<hi:
     mid=(lo+hi+1)//2;xx,_,_=calc(p,o,d,mid)
     if xx is not None and xx<=a-15:lo=mid
     else:hi=mid-1
    dep=lo
   else:dep=w['depart_min']
   origdep=dep
   if stagger:
    # Repeatable bounded 25–60min earlier (route lift risk and identity jitter).
    # No later shift, no shortened paid work; early departure is an explicit life cost.
    _,path,nl=calc(p,o,d,dep)
    delay=18+min(26,12*(nl or 0))+int(hashlib.sha256(w['worker_id'].encode()).hexdigest()[:6],16)%17
    dep=max(240,dep-delay)
   x,po,nl=calc(p,o,d,dep);y,pb,nlb=calc(p,d,o,b)
   v.update(departure_min=dep,depart_min=dep,planned_route_out_edge_ids=None if po is None else [e for e,tt in po],planned_route_back_edge_ids=None if pb is None else [e for e,tt in pb],planned_arrival_headway_no_queue_min=x,planned_return_headway_no_queue_min=y,planned_on_time_proxy=(x is not None and x<=a),planned_return_proxy=(y is not None and y<=1440),departure_policy='fixed route/scheduled lift no queue; ' + ('same-skill slot reassignment' if match else 'same slot')+ ('; bounded earlier departure' if stagger else ''),planned_lift_legs_out=nl,planned_lift_legs_back=nlb,advance_vs_unstaggered_min=origdep-dep)
   new.append(v)
 # deterministic worker order equals original, preserving tie handling in replay
 order={w['worker_id']:i for i,w in enumerate(h['workers'])};new.sort(key=lambda w:order[w['worker_id']])
 z=copy.deepcopy(h);z['workers']=new;return z
def slots(h):return collections.Counter((w['skill'],w['facility_id'],tuple(w['duty_span_min']),tuple(tuple(x) for x in w['work_min']),w['job_kind'],w['block']) for w in h['workers'])
def identities(h):return {w['worker_id']:(w['original_cohort_id'],w['origin_zone'],w['skill']) for w in h['workers']}
def metrics(h):
 w=h['workers'];return dict(hub_id=h['hub_id'],workers=len(w),same_skill_reassigned=sum(x.get('slot_previous_worker_id',x['worker_id'])!=x['worker_id'] for x in w),reachable=sum(x['planned_arrival_headway_no_queue_min'] is not None for x in w),on_time=sum(x['planned_on_time_proxy'] for x in w),both=sum(x['planned_on_time_proxy'] and x['planned_return_proxy'] for x in w),lift_legs=sum((x.get('planned_lift_legs_out') or 0)+(x.get('planned_lift_legs_back') or 0) for x in w),earlier_departure_person_min=sum(x.get('advance_vs_unstaggered_min',0) for x in w),work_person_min=sum(b-a for x in w for a,b in x['work_min']))
def main():
 variants=[];comparisons=[]
 for v in base['variants']:
  if v['geometry_case']!='conflict_pruned':continue
  if v['scenario']=='targeted_100pct_upper':
   q=copy.deepcopy(v);q['geometry_case']='station';variants.append(q);continue
  # candidate_75pct remains EXACT baseline roster; refresh route estimates only in isolated derived diagnostic.
  q=copy.deepcopy(v);q['geometry_case']='station';variants.append(q)
  for name,m,s in [('baseline_replanned_proxy',False,False),('matched_75pct',True,False),('staggered_75pct',False,True),('matched_staggered_75pct',True,True),('exact_duration_matched_staggered_75pct',True,True),('exact_duration_matched_75pct',True,False)]:
   hubs=[plan_hub(h,m,s,name.startswith('exact_duration')) for h in v['hubs']]
   for h,old in zip(hubs,v['hubs']):
    assert identities(h)==identities(old);assert slots(h)==slots(old);assert h['ordinary_work_cohorts']==old['ordinary_work_cohorts']
    assert all(240<=x['depart_min']<=x['shift_start_min'] for x in h['workers'])
   if name!='baseline_replanned_proxy':variants.append(dict(geometry_case='station',scenario=name,hubs=hubs))
   comparisons.append(dict(scenario=name,hubs=[metrics(h) for h in hubs]))
 result=dict(status='Conditional roster candidates. Exact identities, existing synthetic skills, cohort counts, nominal facility role coverage and work/break intervals preserved; earlier departures are an explicit personal-time cost, not consent or operational proof. Route proxies omit shared queue; integrated replay separate.',source_sha256={str(p.relative_to(B)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [src,station,daily]},variants=variants)
 for sub,exclude in [('',('exact_duration',)),('exact',('exact_duration_matched_75pct',)),('exact-only',('exact_duration_matched_staggered_75pct',))]:
  dest=P/sub;dest.mkdir(exist_ok=True);f=lambda name:not name.startswith(exclude)
  obj=dict(result,variants=[q for q in variants if f(q['scenario'])]);R.save(dest/'staff-duty-plan.json',obj);R.save(dest/'comparison.json',[q for q in comparisons if f(q['scenario'])])
 print(json.dumps(comparisons,indent=1))
if __name__=='__main__':main()
