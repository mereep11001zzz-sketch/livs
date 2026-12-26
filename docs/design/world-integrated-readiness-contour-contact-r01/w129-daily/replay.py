#!/usr/bin/env python3
"""W126 synchronized conditional duty, travel, utility and public services."""
import json,sys,math,hashlib,gzip,copy,argparse,collections
from pathlib import Path
P=Path(__file__).resolve().parent; B=P.parent
# Import old build/validation without importing old pairsafe.
sys.path.insert(0,str(P));sys.path.insert(1,str(B/'w123-transport'));sys.path.insert(2,str(B/'w125-daily'))
from pairsafe import simulate_tours,split_count
import importlib.util
spec=importlib.util.spec_from_file_location('w125replay',B/'w125-daily/replay.py');old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
def load(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,o):Path(p).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n')
F=B/'w125-daily/facilities-adapted.json'; STAFF=B/'w126-operation/staff-duty-plan.json'
BASE=dict(speed=1,edge_capacity=1,facility_capacity=1,all_walk=True,stairs=True,ramps=True,paths=True,lifts=True,stepfree_pct=10)
def staff_update(c,h,d,sc):
 by={f['id']:f for f in c['facilities']};eps={e['cohort_id']:e for e in c['episodes']};workers=collections.defaultdict(list)
 for f in d['facilities']:
  q=by[f['facility_id']];assert q['node']==f['facility_node']
  if f['staff_by_role'] is not None:q['staff_requirements']=f['staff_by_role']
 for w in d['workers']:
  workers[w['original_cohort_id']].append(w)
 assert len({w['worker_id'] for w in d['workers']})==len(d['workers'])
 new=[]
 leftover={q['cohort_id']:q for q in d['ordinary_work_cohorts']}
 for cid,ep in eps.items():
  n=ep['persons'];ordinary,sf=split_count(n,(100-sc['stepfree_pct'],sc['stepfree_pct']))
  if cid not in workers:new.append(ep);continue
  assert ep['role']=='WORK'
  ids=[cid+'#'+str(k).zfill(3) for k in range(1,n+1)]
  # Previous cohort-level sensitivity had no person IDs; assign exact fixed counts by stable ID hash.
  sfids=set(sorted(ids,key=lambda x:hashlib.sha256(x.encode()).digest())[:sf])
  taken=set()
  for w in workers[cid]:
   wid=w['worker_id'];assert wid in ids and wid not in taken and ep['origin_zone']==w['origin_zone'];taken.add(wid)
   assert w['depart_min']<=w['shift_start_min']<w['shift_end_min']<=1440
   assert all(w['shift_start_min']<=a<b<=w['shift_end_min'] for a,b in w['work_min'])
   is_sf=int(wid in sfids);ordinary-=1-is_sf;sf-=is_sf
   new.append(dict(ep,cohort_id=wid,persons=1,profile_counts=[1-is_sf,is_sf],facility_id=w['facility_id'],staff=True,worker_id=wid,skill=w['skill'],depart_min=w['depart_min'],shift_start_min=w['shift_start_min'],shift_end_min=w['shift_end_min'],work_min=w['work_min'],original_cohort_id=cid))
  assert ordinary>=0 and sf>=0 and ordinary+sf==leftover[cid]['remaining_persons']
  if ordinary+sf:new.append(dict(ep,persons=ordinary+sf,profile_counts=[ordinary,sf]))
 assert sum(e['persons'] for e in new)==sum(e['persons'] for e in c['episodes'])
 c['episodes']=new
 return len(d['workers'])
def utility_update(c,h,d):
 if not d:return
 fac={r['facility_id']:r for r in d.get('facilities',[])}
 lifts={r['edge_id']:r for r in d.get('lifts',[])}
 for f in c['facilities']:
  if f['id'] in fac:f['utility_windows']=fac[f['id']]['utility_windows_min']
  elif fac and f.get('role',f['id'])!='TRANSIT':f['utility_windows']=[]
 for e in c['edges']:
  if e['id'] not in lifts:continue
  windows=lifts[e['id']]['utility_windows_min'];closed=[];prev=0
  for a,b in windows:
   if a>prev:closed.append([prev,a])
   prev=b
  if prev<1440:closed.append([prev,1440])
  e['shutdown_windows_min']=closed
def station_access(src):
 x=load(src);out=[]
 for p in x['pilots']:
  if p['terrain']!='Hstrict':continue
  station_nodes=p.get('terminal_nodes',[]);dock={}
  for t in station_nodes:
   for d in t['docks']:dock[d['dock_node_id']]=(t,d)
  edges=[]
  for e in p['added_edges']:
   if not e['geometry_pass']:continue
   kind=e['kind'];q=dict(id=e['id'],a=e['from'],b=e['to'],length_km=e['length_m']/1000,grade=(e['max_segment_grade_pct'] or 0)/100,modes=['walk'],access_class='lift' if kind=='inclined_lift' else kind,geometry_pass=True,stepfree_pass=bool(e['stepfree_candidate']),persons_h={'walk':e['provisional_persons_per_hour']},kmh=e['planned_speed_m_s']*3.6)
   if kind=='inclined_lift':
    cy=e['cycle'];tt=math.ceil(cy['travel_seconds_one_way']/5);dt=math.ceil(cy['dwell_seconds_each_terminal']/5)
    q.update(lift_cabin_capacity=cy['cabin_persons'],lift_direction_headway_ticks=2*(tt+dt),lift_travel_ticks=tt,lift_opening_min=cy['opening_minutes'])
    if q['a'] in dock and q['b'] in dock:q['dock_capacity']=min(dock[q['a']][1]['queue_capacity_persons'],dock[q['b']][1]['queue_capacity_persons'])
   else:
    for k in (q['a'],q['b']):
     if k in dock:
      t,d=dock[k];q.update(station_id=t['node_id'],dock_node=k,dock_capacity=d['queue_capacity_persons'],station_persons_h=t['shared_passage_persons_per_hour'])
   edges.append(q)
  out.append(dict(hub_id=p['hub_id'],nodes=p['new_nodes'],edges=edges))
 return out
def mapping_update(c,h,maps,sc):
 # Same-role voluntary destination sensitivity only; do not touch workforce or cohort counts.
 mp={z['cohort_id']:z for z in maps if z['hub_id']==h};assert len(mp)==sum(z['hub_id']==h for z in maps);seen=set();by={f['id']:f for f in c['facilities']}
 for ep in c['episodes']:
  if ep['cohort_id'] not in mp:continue
  assert not ep.get('staff',False);row=mp[ep['cohort_id']];fid=row['facility_id'];assert fid in by and by[fid].get('role',fid)==ep['role']==row['role'];assert ep.get('facility_id',ep['role'])==row['from_facility'] and ep['persons']==row['persons'];assert list(ep.get('profile_counts',split_count(ep['persons'],(100-sc['stepfree_pct'],sc['stepfree_pct']))))==row['profile_counts'];ep['facility_id']=fid;seen.add(ep['cohort_id'])
 assert seen==set(mp), (h,seen,mp)
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--access',choices=['compact','conflict_pruned','station'],default='compact');ap.add_argument('--staff-file',default=str(STAFF));ap.add_argument('--utility-file',default=str(B/'w126-utilities/utility-scenarios.json'));ap.add_argument('--station-file',default='pruned-3.0.json');ap.add_argument('--utility');ap.add_argument('--scenario',default='candidate_75pct');ap.add_argument('--no-staff',action='store_true');ap.add_argument('--pct',type=int,default=10);ap.add_argument('--facility-file',default=str(F));ap.add_argument('--mapping-file');ap.add_argument('--announced-outage-advice',action='store_true');ap.add_argument('--history-file');ap.add_argument('--history-weight',type=float,default=0);ap.add_argument('--output',required=True);args=ap.parse_args()
 accfile=B/'w125-daily'/('access-adapted.json' if args.access=='compact' else 'access-pruned-adapted.json')
 if args.access=='station':accfile=B/'w126-access'/args.station_file;access=station_access(accfile)
 else:access=load(accfile)['pilots']
 stafffile=Path(args.staff_file).resolve();plan=load(stafffile);g='compact' if args.access=='compact' else 'conflict_pruned'
 if args.access=='station' and any(v['geometry_case']=='station' for v in plan['variants']):g='station'
 v=next(v for v in plan['variants'] if v['geometry_case']==g and v['scenario']==args.scenario)
 staff={h['hub_id']:h for h in v['hubs']}
 ufile=Path(args.utility_file).resolve();utility={}
 if args.utility:
  ux=load(ufile);u=next(x for x in ux['scenarios'] if x['scenario_id']==args.utility);utility={h['hub_id']:h for h in u['hubs']}
 facilityfile=Path(args.facility_file).resolve(); mappingfile=Path(args.mapping_file).resolve() if args.mapping_file else None; maps=load(mappingfile)['mappings'] if mappingfile else [];out=[];sc=dict(BASE,stepfree_pct=args.pct,scenario=args.scenario,network=args.access,utility=args.utility,actual_staff=not args.no_staff)
 if args.announced_outage_advice:sc['announced_outage_advice']=True
 hf=Path(args.history_file).resolve() if args.history_file else None
 if hf:
  assert args.history_weight>=0
  hist={r['hub_id']:r for r in json.loads(gzip.decompress(hf.read_bytes()))['results']}
  sc['history_weight']=args.history_weight
 for h in old.NS:
  c=old.build_city(h);old.edge_updates(c,h,access);old.facility_updates(c,h,load(facilityfile)['facilities'])
  n=staff_update(c,h,staff[h],sc) if not args.no_staff and h in staff else 0
  mapping_update(c,h,maps,sc)
  utility_update(c,h,utility.get(h))
  runsc=dict(sc)
  if hf:
   # Mean observed waits in the previous model day, capped at 30 min; no future knowledge.
   runsc['historic_edge_penalty_ticks']={r['edge']:min(360,max(0,round(args.history_weight*r['wait_person_ticks']/r['person_trips']))) for r in hist[h]['edge_load'] if r['person_trips']>0}
  a=simulate_tours(c,runsc);a.update(hub_id=h,population_urban=old.MS[h]['old_anchor_urban'],staff_workers=n)
  assert a['totals']['requested_tours']==old.BB[h]['totals']['requested_tours']
  old.validate(c,a,sc)
  assert len(a['staff_outcomes'])==n
  # all worker identity events unique; no home return without arrival.
  arrived=[x['worker_id'] for x in a['staff_events'] if x['kind']=='arrive'];departed=[x['worker_id'] for x in a['staff_events'] if x['kind']=='depart']
  assert len(arrived)==len(set(arrived)) and len(departed)==len(set(departed)) and set(departed)<=set(arrived)
  a['staff_tours_returned']=sum(r.get('home_returned',0) for r in a['staff_outcomes'].values())
  a['staff_arrived']=len(arrived);a['staff_departed']=len(departed)
  duty={w['worker_id']:w for w in staff.get(h,{}).get('workers',[])}
  a['staff_full_work_span']=sum(e['tick']<=duty[e['worker_id']]['shift_start_min']*12 for e in a['staff_events'] if e['kind']=='arrive')
  print(h,n,a['staff_arrived'],a['staff_full_work_span'],a['staff_tours_returned'],a['totals']['home_returned'],a['totals'].get('out_no_path',0),a['totals'].get('out_facility_queue',0),flush=True)
  out.append(a)
 raw=(json.dumps(dict(source_sha256={str(p.relative_to(B)):sha(p) for p in [facilityfile,stafffile,accfile]+([ufile] if args.utility else [])+([mappingfile] if mappingfile else [])+([hf] if hf else [])},parameters=sc,results=out),separators=(',',':'))+'\n').encode()
 (P/(args.output+'.json.gz')).write_bytes(gzip.compress(raw,mtime=0))
 totals=collections.Counter()
 for a in out:totals.update(a['totals'])
 r=dict(parameters=sc,population=sum(a['population_urban'] for a in out),totals=dict(totals),staff_workers=sum(a['staff_workers'] for a in out),staff_arrived=sum(a['staff_arrived'] for a in out),staff_full_work_span=sum(a['staff_full_work_span'] for a in out),staff_returned=sum(a['staff_tours_returned'] for a in out),raw_sha256=hashlib.sha256(raw).hexdigest(),rows=[{k:a[k] for k in ['hub_id','staff_workers','staff_arrived','staff_full_work_span','staff_tours_returned','totals','by_profile','public_service_interruption_person_ticks','service_gate_ticks','staff_gate_ticks','staff_gate_fail_ticks','utility_gate_fail_ticks','staff_summary','dock_peak','dock_reserved_end','lift_service']} for a in out])
 save(P/(args.output+'-summary.json'),r)
if __name__=='__main__':main()
