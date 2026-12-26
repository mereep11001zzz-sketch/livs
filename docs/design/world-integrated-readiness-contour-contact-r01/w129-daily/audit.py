#!/usr/bin/env python3
"""Independent event ledger replay: identity, staff presence-by-skill, utility and docks."""
from pathlib import Path
import json,gzip,hashlib,collections,sys,math,numpy as np
P=Path(__file__).resolve().parent;B=P.parent
from replay import load,old,staff_update,utility_update,station_access,sha
T=12;H=1440*T
def mask(a):
 y=np.zeros(H,dtype=bool)
 for s,e in a:y[s*T:e*T]=True
 return y
def audit(path):
 raw=gzip.decompress(path.read_bytes());x=json.loads(raw);sc=x['parameters'];tag=path.name[:-8]
 for p,h in x['source_sha256'].items():assert sha(B/p)==h,(p,h,sha(B/p))
 summary=load(P/(tag+'-summary.json'));assert hashlib.sha256(raw).hexdigest()==summary['raw_sha256']
 p=next(p for p in x['source_sha256'] if 'staff-duty-plan' in p)
 v=load(B/p)['variants'];g='compact' if sc['network']=='compact' else 'conflict_pruned'
 if sc['network']=='station' and any(q['geometry_case']=='station' for q in v):g='station'
 v=next(q for q in v if q['geometry_case']==g and q['scenario']==sc['scenario']);staff={h['hub_id']:h for h in v['hubs']}
 u={}
 if sc.get('utility'):
  uf=next(p for p in x['source_sha256'] if 'utility-scenarios' in p)
  u={h['hub_id']:h for h in next(q for q in load(B/uf)['scenarios'] if q['scenario_id']==sc['utility'])['hubs']}
 counts=collections.Counter()
 access_path=next(p for p in x['source_sha256'] if 'w126-access/' in p or 'w127-station/' in p or 'w128-route/' in p or 'w129-route/' in p or 'direct-network.json' in p)
 access={z['hub_id']:z for z in station_access(B/access_path)}
 for r in x['results']:
  h=r['hub_id'];t=r['totals'];counts['hubs']+=1;counts['requests']+=t['requested_tours'];counts['population']+=r['population_urban'];counts['profiles']+=r['by_profile']['stepfree']['requested_tours']
  assert t['requested_tours']==sum(t.get(k,0) for k in ['out_admitted','out_no_path','out_facility_queue','out_edge_queue','out_travel_end'])
  assert t.get('out_admitted',0)==sum(t.get(k,0) for k in ['home_returned','return_no_path','return_edge_queue','return_travel_end','return_gate_queue','activity_end'])
  assert t.get('home_returned',0)<=t.get('return_departed',0)<=t.get('out_admitted',0)
  c=old.build_city(h);old.facility_updates(c,h,load(B/next(p for p in x['source_sha256'] if 'facilities-adapted' in p))['facilities'])
  d=staff.get(h);duties={}
  if d:
   staff_update(c,h,d,sc);duties={w['worker_id']:w for w in d['workers']}
  old.edge_updates(c,h,[access[h]])
  utility_update(c,h,u.get(h))
  edges={e['id']:e for e in c['edges']}
  seen_departures=set()
  from profiles import profile_routes
  gs={profile:profile_routes({n['id']:n for n in c['nodes']},c['edges'],profile,sc) for profile in ['ordinary','stepfree']}
  for route in r['routes']:
   if route['edges'] is None:continue
   node=route['origin'];dt=0
   for eid,duration in route['edges']:
    options=[(nb,d) for nb,d,k in gs[route['profile']][node] if k==eid]
    assert len(options)==1 and options[0][1]==duration,(tag,h,route,eid)
    node=options[0][0];dt+=duration;counts['route_edges']+=1
   assert node==route['destination'] and dt==route['free_ticks']
   counts['routes']+=1
  events=collections.defaultdict(dict)
  for e in r['staff_events']:
   assert e['worker_id'] in duties and e['kind'] not in events[e['worker_id']]
   w=duties[e['worker_id']];assert e['facility_id']==w['facility_id'] and e['skill']==w['skill'];events[e['worker_id']][e['kind']]=e['tick'];counts['staff_events']+=1
  skill=collections.defaultdict(lambda:np.zeros(H+1,dtype=int))
  assert set(r['staff_outcomes'])==set(duties)
  for wid,w in duties.items():
   ev=events[wid];o=r['staff_outcomes'][wid];assert o['requested_tours']==1
   assert bool(o.get('out_admitted'))==('arrive'in ev)
   if 'depart'in ev:
    assert 'arrive'in ev and ev['depart']==max(w['shift_end_min']*T,ev['arrive']+1)
   if o.get('home_returned'):assert 'depart'in ev
   if 'arrive' not in ev:continue
   for a,b in w['work_min']:
    lo=max(a*T,ev['arrive']);hi=min(b*T,ev.get('depart',H))
    if lo<hi:
     k=skill[w['facility_id'],w['skill']];k[lo]+=1;k[hi]-=1
  for f in c['facilities']:
   fid=f['id'];open_=mask(f['opening_min']) if f['persons_h']>0 and f['concurrent']!=0 else np.zeros(H,dtype=bool)
   full=open_.copy()
   if 'staff_requirements'in f:
    for sk,n in f['staff_requirements'].items():full&=(np.cumsum(skill[fid,sk][:-1])>=n)
    assert int(full.sum())==r['staff_gate_ticks'].get(fid,0),(tag,h,fid,int(full.sum()),r['staff_gate_ticks'].get(fid,0))
    assert int(open_.sum()-full.sum())==r['staff_gate_fail_ticks'].get(fid,0)
   if 'utility_windows'in f:full &=mask(f['utility_windows'])
   assert int(full.sum())==r['service_gate_ticks'].get(fid,0),(tag,h,fid,int(full.sum()),r['service_gate_ticks'].get(fid,0))
   counts['facility_ticks']+=H
  reserve=collections.Counter();peak=collections.Counter();boards=collections.Counter()
  ed={e['id']:e for e in access[h]['edges']}
  docks={e['dock_node']:e['dock_capacity'] for e in ed.values() if 'dock_node' in e}
  stations={e['station_id']:e['station_persons_h'] for e in ed.values() if 'station_id' in e}
  for e in r['station_events']:
   dock=e['dock'];n=e['people'];reserve[dock]+=n if e['kind']=='reserve' else -n
   if e['kind']=='board':boards[e['edge'],e['tick'],dock]+=n
   assert 0<=reserve[dock]<=docks[dock] and reserve[dock]==e['reserved']
   peak[dock]=max(peak[dock],reserve[dock]);counts['station_events']+=1
  assert dict(peak)==r['dock_peak'];assert dict(reserve)==r['dock_reserved_end']
  for e in r['lift_events']:
   counts['lift_departures']+=1;assert e['boarded']>0
   if sc['network']=='station':
    edge=ed[e['edge']]; t=e['departure_tick']; assert (e['edge'],t) not in seen_departures;seen_departures.add((e['edge'],t))
    assert not any(a*T<e['arrival_tick'] and t<b*T for a,b in edges[e['edge']].get('shutdown_windows_min',[]))
    head=edge['lift_direction_headway_ticks']; open0,close0=edge['lift_opening_min']
    assert boards[e['edge'],t,e['from_node']]==e['boarded']<=min(docks[e['from_node']],edge['lift_cabin_capacity'])
    assert t>=open0*T and e['arrival_tick']==t+edge['lift_travel_ticks']<=close0*T
    assert (t-open0*T)%head==(0 if e['from_node']==edge['a'] else head//2)
    counts['departure_phase']+=1
  for site,v in r['station_peak_tick'].items():assert v<=math.ceil(stations[site]/720)
 assert counts['requests']==7414 and counts['population']==9779 and counts['profiles']==733
 return dict(tag=tag,validation=dict(counts),source_sha256=x['source_sha256'])
if __name__=='__main__':
 tags=sys.argv[1:] or [p.name[:-8] for p in sorted(P.glob('*.json.gz'))]
 rows=[audit(P/(tag+'.json.gz')) for tag in tags];(P/'audit.json').write_text(json.dumps(dict(pass_=True,results=rows),indent=2)+'\n');print([(r['tag'],r['validation']) for r in rows])
