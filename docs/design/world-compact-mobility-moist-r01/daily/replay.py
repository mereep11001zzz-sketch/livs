#!/usr/bin/env python3
"""WORLD125 immutable paired daily tours on compact replacement access and facilities."""
from pathlib import Path
import sys,json,hashlib,gzip,math,copy,argparse
P=Path(__file__).resolve().parent;BASE=P.parent
sys.path.insert(0,str(BASE/'w123-transport'))
from run import build as old_build
from pairsafe import simulate_tours
from profiles import permitted
def load(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,o):Path(p).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n')
N=BASE/'w123-terrain/pilot-network.json';D=BASE/'w123-demand/pilot-demand.json';M=BASE/'w123-common/pilot-manifest.json'
A=BASE/'w123-common/local-service-alternatives.json';B=BASE/'w123-transport/additional-Hstrict-summary.json'
W=BASE/'w124-daily';O=BASE/'w125-operation/operation-scenarios.json'
NS={x['hub_id']:x for x in load(N)['pilots']};DS={x['hub_id']:x for x in load(D)['pilots']};MS={x['hub_id']:x for x in load(M)['pilots']};AA={x['hub_id']:x for x in load(A)['results'] if x['terrain']=='Hstrict'};BB={x['hub_id']:x for x in load(B)}
reference={(r['hub_id'],r['scenario']):r for r in load(W/'comparison-summary.json')['rows']}
def build_city(h):
 n,d,m=NS[h],DS[h],MS[h];assert n['old_population_urban']==d['native_urban_resident_count']==m['old_anchor_urban']
 c=copy.deepcopy(old_build(n,d,'Hstrict',{}));c['facilities']=copy.deepcopy(BB[h]['facility_allocations'])
 mapping={(q['role'],z):q['additional_candidate_grid_node'] for q in AA[h]['proposed_additional_roles'] for z in q['residential_zones']}
 c['episodes']=[dict(e,facility_id=e['role']+'@'+mapping[e['role'],e['origin_zone']] if (e['role'],e['origin_zone']) in mapping else e['role']) for e in c['episodes']]
 return c
def validate(c,a,sc):
 E={e['id']:e for e in c['edges']};count=0
 for r in a['routes']:
  if r['edges'] is None:continue
  k=r['origin'];d=0
  for eid,t in r['edges']:
   e=E[eid];assert permitted(e,r['profile'],sc) and k in [e['a'],e['b']]
   k=e['a'] if k==e['b'] else e['b'];d+=t;count+=1
  assert k==r['destination'] and d==r['free_ticks']
 # Scheduled single-cabin and direction audit.
 seen=set()
 for q in a['lift_events']:
  e=E[q['edge']];t=q['departure_tick'];hd=e['lift_direction_headway_ticks'];half=hd//2
  assert (q['edge'],t) not in seen;seen.add((q['edge'],t))
  assert q['boarded']<=math.floor(e['lift_cabin_capacity']*sc.get('lift_capacity_factor',sc['edge_capacity']))
  assert (t-e.get('lift_opening_min',[0,1440])[0]*12)%hd==(0 if q['from_node']==e['a'] else half)
  assert e.get('lift_opening_min',[0,1440])[0]*12<=t and q['arrival_tick']<=e.get('lift_opening_min',[0,1440])[1]*12
  assert q['arrival_tick']-t==e['lift_travel_ticks']<=half
  assert not any(x*12<=t<y*12 for x,y in sc.get('lift_shutdown_windows_min',[]))
 by={}
 for q in a['indoor_lift_events']:
  f=next(x for x in c['facilities'] if x['id']==q['facility_id']);il=f['interior_lift'];k=q['facility_id'],q['tick']
  by[k]=by.get(k,0)+q['people']
  assert q['tick']%il['cycle_ticks']==0 and by[k]<=il['cabin_capacity']
 return count
def edge_updates(c,h,rows):
 ids={e['id'] for e in c['edges']};nodes={n['id'] for n in c['nodes']}
 for row in rows:
  if row['hub_id']!=h:continue
  for n in row.get('nodes',[]):
   if n['id'] not in nodes:c['nodes'].append(copy.deepcopy(n));nodes.add(n['id'])
  for e in row['edges']:
   assert e['id'] not in ids and e['a'] in nodes and e['b'] in nodes and e['a']!=e['b']
   assert e['length_km']>0 and math.isfinite(e['length_km'])
   c['edges'].append(copy.deepcopy(e));ids.add(e['id'])
def facility_updates(c,h,rows):
 rmap={(r['hub_id'],r['facility_id']):r for r in rows};seen=set()
 for f in c['facilities']:
  key=(h,f['id']);r=rmap.get(key)
  if r:
   seen.add(key);fg=max(0,int(r['persons_h']));assert r['node']==f['node']
   f['persons_h']=min(f['persons_h'],fg)
   if f['concurrent'] is not None:f['concurrent']=min(f['concurrent'],max(0,int(r['concurrent'])))
   if r.get('opening_min') is not None:f['opening_min']=r['opening_min']
   if r.get('interior_lift'):f['interior_lift']=r['interior_lift']
 assert all(k in seen for k in rmap if k[0]==h)
def operate(c,h,rows,sc):
 by={r['facility_id']:r for r in rows if r['hub_id']==h and r['scenario']==sc.get('operation')}
 for f in c['facilities']:
  if f['id'] not in by:continue
  q=by[f['id']]
  f['persons_h']=min(f['persons_h'],max(0,int(q['conditional_persons_h'])))
  if f['concurrent'] is not None:f['concurrent']=min(f['concurrent'],max(0,int(q['conditional_concurrent'])))
  f['opening_min']=q['staffed_open_min']
def run_case(h,sc,access,fac,op):
 c=build_city(h);edge_updates(c,h,access[sc['access_version']]);facility_updates(c,h,fac[sc['facility_version']])
 if sc.get('operation'):
  operate(c,h,op,sc)
  disabled={q['edge_id'] for q in sc.get('disabled_power_refs',[]) if q['hub_id']==h}
  for e in c['edges']:
   if e['id'] in disabled:
    assert e['access_class']=='lift';e['modes']=[]
  assert disabled<={e['id'] for e in c['edges']}
 a=simulate_tours(c,sc)
 assert a['totals']['requested_tours']==BB[h]['totals']['requested_tours']
 a.update(hub_id=h,terrain='Hstrict',scenario=sc['name'],parameters=sc,population_urban=MS[h]['old_anchor_urban'],validated_edge_visits=validate(c,a,sc))
 zero={f['id'] for f in c['facilities'] if f['persons_h']==0 or f['concurrent']==0}
 a['closed_candidate_facilities']=sorted(zero)
 a['requested_to_closed_candidate_facilities']=sum(e['persons'] for e in c['episodes'] if e['facility_id'] in zero)
 a['facility_allocations']=c['facilities']
 return a
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--baseline-only',action='store_true');ap.add_argument('--no-operation',action='store_true');ap.add_argument('--operation-only',action='store_true');ap.add_argument('--extra-only',action='store_true');ap.add_argument('--pruned-operation',action='store_true');args=ap.parse_args()
 accessp=P/'access-adapted.json';facp=P/'facilities-adapted.json';opp=P/('operation-pruned-adapted.json' if args.pruned_operation else 'operation-adapted.json')
 access={124:load(W/'access-adapted.json')['pilots']};fac={124:load(W/'facilities-adapted.json')['facilities']};op=[];disabled={}
 if not args.baseline_only:
  access[125]=load(accessp)['pilots'];fac[125]=load(facp)['facilities']
  if (P/'access-pruned-adapted.json').exists():access[126]=load(P/'access-pruned-adapted.json')['pilots']
  if not args.no_operation and opp.exists():
   od=load(opp);op=od['gates'];disabled=od['disabled_power_refs']
 base=dict(speed=1,edge_capacity=1,facility_capacity=1,all_walk=True,stairs=True,ramps=True,paths=True,lifts=True)
 cases=[dict(base,name=f'W124_combined_{n}pct',stepfree_pct=n,access_version=124,facility_version=124) for n in [0,10,20]]
 if not args.baseline_only:
  cases += [dict(base,name='compact_access_only_10pct',stepfree_pct=10,access_version=125,facility_version=124),dict(base,name='compact_facilities_only_10pct',stepfree_pct=10,access_version=124,facility_version=125)]
  cases += [dict(base,name=f'W125_combined_{n}pct',stepfree_pct=n,access_version=125,facility_version=125) for n in [0,10,20]]
  cases += [dict(base,name='W125_lift_day_outage_10pct',stepfree_pct=10,access_version=125,facility_version=125,lift_outage=True),dict(base,name='W125_lift_am_shutdown_10pct',stepfree_pct=10,access_version=125,facility_version=125,lift_shutdown_windows_min=[[420,540]]),dict(base,name='W125_lift_half_capacity_10pct',stepfree_pct=10,access_version=125,facility_version=125,lift_capacity_factor=.5),dict(base,name='W125_all_vertical_gate_batch_10pct',stepfree_pct=10,access_version=125,facility_version=125,indoor_lift_batch=True),dict(base,name='W125_indoor_lift_day_outage_10pct',stepfree_pct=10,access_version=125,facility_version=125,indoor_lift_outage=True),dict(base,name='W125_indoor_lift_day_outage_20pct',stepfree_pct=20,access_version=125,facility_version=125,indoor_lift_outage=True)]
  if args.extra_only:
   cases=[dict(base,name='W125_conflict_pruned_10pct',stepfree_pct=10,access_version=126,facility_version=125),dict(base,name='W125_same_role_fallback_10pct',stepfree_pct=10,access_version=125,facility_version=125,same_role_fallback=True)]
  cases += [dict(base,name=('pruned_operation_' if args.pruned_operation else 'operation_')+name,stepfree_pct=10,access_version=(126 if args.pruned_operation else 125),facility_version=125,operation=name,disabled_power_refs=disabled.get(name,[])) for name in sorted({x['scenario'] for x in op})]
 if args.operation_only or args.pruned_operation:cases=[s for s in cases if s.get('operation')]
 if args.extra_only:cases=[s for s in cases if not s.get('operation')]
 out=[]
 for sc in cases:
  for h in NS:
   a=run_case(h,sc,access,fac,op)
   if sc['name'].startswith('W124_combined'):
    old=reference[h,sc['name'].replace('W124_','')]
    assert a['totals']==old['totals'],(h,sc['name'],a['totals'],old['totals'])
    assert a['by_profile']==old['by_profile']
   out.append(a);print(sc['name'],h,a['totals']['requested_tours'],a['totals']['home_returned'],a['totals']['out_no_path'],a['totals']['out_facility_queue'],sum(x['boardings'] for x in a['lift_service'].values()),flush=True)
 cats=['requested_tours','home_returned','out_no_path','out_facility_queue','out_admitted','out_edge_queue','out_travel_end','return_no_path','return_edge_queue','return_travel_end','return_gate_queue','activity_end','out_travel_person_ticks','return_travel_person_ticks','facility_wait_person_ticks','return_gate_wait_person_ticks']
 sums={}
 for sc in cases:
  rows=[x for x in out if x['scenario']==sc['name']]
  sums[sc['name']]={k:sum(x['totals'].get(k,0) for x in rows) for k in cats}
  sums[sc['name']]['by_profile']={p:{k:sum(x['by_profile'].get(p,{}).get(k,0) for x in rows) for k in cats} for p in ['ordinary','stepfree']}
  sums[sc['name']]['choice_switched_people']=sum(sum(q['persons'] for q in r['choice_switches']) for r in rows)
  sums[sc['name']]['indoor_lift_gate_movements']=sum(sum(r['indoor_lift_moves'].values()) for r in rows)
  sums[sc['name']]['lift_service']=dict(boardings=sum(q['boardings'] for r in rows for q in r['lift_service'].values()),departures=sum(q['departures_with_passengers'] for r in rows for q in r['lift_service'].values()),wait_person_min=sum(q['wait_person_ticks'] for r in rows for q in r['lift_service'].values())/12,peak_queue=max([q['peak_queue'] for r in rows for q in r['lift_service'].values()]+[0]))
 tag='baseline-replay' if args.baseline_only else ('pruned-operations' if args.pruned_operation else ('operations' if args.operation_only else ('extra' if args.extra_only else 'comparison')))
 sources=[N,D,M,A,B,W/'access-adapted.json',W/'facilities-adapted.json',W/'comparison-summary.json']+([accessp,facp] if not args.baseline_only else [])+([opp] if op else [])+([P/'access-pruned-adapted.json'] if args.extra_only or args.pruned_operation else [])
 raw=(json.dumps({'source_sha256':{str(x.relative_to(BASE)):sha(x) for x in sources},'results':out},ensure_ascii=False,separators=(',',':'))+'\n').encode()
 (P/(tag+'.json.gz')).write_bytes(gzip.compress(raw,mtime=0))
 save(P/(tag+'-summary.json'),dict(scenarios=sums,rows=[{k:x[k] for k in ['hub_id','scenario','totals','by_profile','peak_edge_queue','peak_facility_queue','validated_edge_visits','closed_candidate_facilities','requested_to_closed_candidate_facilities','lift_service','indoor_lift_moves','ground_stepfree_peak','choice_switches']} for x in out],raw_sha256=hashlib.sha256(raw).hexdigest(),raw_bytes=len(raw),scenario_count=len(cases),population_urban=sum(m['old_anchor_urban'] for m in MS.values())))
if __name__=='__main__':main()
