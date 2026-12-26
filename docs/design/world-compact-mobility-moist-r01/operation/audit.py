"""Independent replay audit: only reads output and original sources, no roster module import."""
from pathlib import Path
import json,math,hashlib,gzip,collections as C,sys
tag=sys.argv[1] if len(sys.argv)>1 else ''
P=Path(__file__).resolve().parent.parent;D=P/'w125-operation'
read=lambda p:json.loads(Path(p).read_text())
a=read(D/(tag+'operation-scenarios.json')); b=read(D/(tag+'operation-adapter.json'))
for f,h in a['source_sha256'].items():assert hashlib.sha256((P/f).read_bytes()).hexdigest()==h
d=read(P/'w123-demand/pilot-demand.json');assert d['global_pilot_urban_total']==9779
assert sum(p['native_urban_resident_count'] for p in d['pilots'])==9779
workers={}
for p in d['pilots']:
 if p['hub_id'] not in a['counter_scope']:continue
 w=set()
 for e in p['base_activity_ledger']['episodes']:
  if e['role']=='WORK' and e['resident_cohort']=='local_worker':
   for k in range(e['persons']):w.add(e['cohort_id']+'#%03d'%(k+1))
 assert len(w)==sum(g['local_workers'] for g in p['base_activity_ledger']['groups_by_zone'].values())
 workers[p['hub_id']]=w
count=0;shift_minutes=0;site_minute_skill_checks=0;replay_rows=0;actual_verified=0
for r in a['results']:
 h=r['hub_id'];staff=r['assigned_staff'];ids=[x['worker_id'] for x in staff];ord=set(r['ordinary_unassigned_worker_ids']);assert len(ids)==len(set(ids)) and not(set(ids)&ord) and set(ids)|ord==workers[h]
 assert len(ids)==r['assigned_staff_count']<=r['staff_candidate_budget'] and len(ord)==r['remaining_worker_count']
 assert r['scenario_peak_kw_limit']+1e-8>=r['allocated_connected_kw'] and r['scenario_water_l_limit']+1e-8>=r['allocated_water_l']
 roster=C.defaultdict(C.Counter)
 for x in staff:
  lo,hi=x['duty_span_min'];assert 0<hi-lo<=390 and sum(z-y for y,z in x['work_min'])<=480
  for y,z in x['work_min']:
   assert lo<=y<z<=hi and z-y<=240
   for m in range(y,z):roster[x['facility_id'],m][x['skill']]+=1;shift_minutes+=1
  if x['job_kind']=='primary' and hi-lo>240:
   assert len(x['work_min'])==2 and x['work_min'][1][0]-x['work_min'][0][1]==30
  assert x['actual_skill_verified'] is False
 # matching role counts throughout every open minute; closed facilities get no paid jobs.
 required={}
 for f in r['facilities']:
  actual_verified+=bool(f['actual_operating_verified'])
  if f['role']=='TRANSIT':assert f['conditional_open'] is None and f['conditional_persons_h'] is None;continue
  assert f['conditional_persons_h']==(f['persons_h'] if f['conditional_open'] else 0)
  for y,z in f['staffed_open_min']:
   for m in range(y,z):required[f['facility_id'],m]=C.Counter(f['staff_by_role']);site_minute_skill_checks+=1
 assert dict(roster)==required
 for f in r['facilities']:
  if f['role']=='TRANSIT':continue
  row=next(x for x in b['scenarios'][r['scenario']]['facility_rows'] if x['facility_id']==f['facility_id'] and x['hub_id']==h)
  assert row['persons_h']==f['conditional_persons_h'] and row['concurrent']==f['conditional_concurrent'];replay_rows+=1
 if r['scenario'] in ('unknown_supply_gate','power_outage','water_outage'):
  assert all(not f['conditional_open'] for f in r['facilities'] if f['role']!='TRANSIT')
 if r['scenario'] in ('unknown_supply_gate','power_outage'):assert all(x['conditional_edge_enabled'] is False for x in r['lift_power_rows'])
 count+=1
lift_checked=0
for r in a['results']:
 for e in r['lift_power_rows']:
  assert (dict(hub_id=r['hub_id'],edge_id=e['edge_id']) in b['scenarios'][r['scenario']]['disabled_power_edge_refs'])== (not e['conditional_edge_enabled']);lift_checked+=1
for r in a['other_hub_lift_power_only']:
 for e in r['lift_edges']:
  assert (dict(hub_id=r['hub_id'],edge_id=e['edge_id']) in b['scenarios'][r['scenario']]['disabled_power_edge_refs'])== (not e['conditional_edge_enabled']);lift_checked+=1
assert actual_verified==0
# Independent negative validators on actual executed candidate roster.
sample=next(r for r in a['results'] if r['assigned_staff_count']>2)
original_ids=[x['worker_id'] for x in sample['assigned_staff']]
ordinary_ids=set(sample['ordinary_unassigned_worker_ids']); universe=workers[sample['hub_id']]
def partition_ok(assigned,ordinary):
 return len(assigned)==len(set(assigned)) and not(set(assigned)&ordinary) and set(assigned)|ordinary==universe
def duty_ok(job):
 a,b=job['duty_span_min'];return 0<b-a<=390 and all(a<=x<y<=b and y-x<=240 for x,y in job['work_min'])
def utility_ok(kw,water,s):return kw<=s['scenario_peak_kw_limit']+1e-8 and water<=s['scenario_water_l_limit']+1e-8
import copy
bad=copy.deepcopy(sample['assigned_staff'][0]);bad['duty_span_min'][1]=bad['duty_span_min'][0]+481
neg={'duplicate_worker_rejected':not partition_ok(original_ids+[original_ids[0]],ordinary_ids),'worker_and_ordinary_double_count_rejected':not partition_ok(original_ids,ordinary_ids|{original_ids[0]}),'duty_over_8h_rejected':not duty_ok(bad),'power_over_limit_rejected':not utility_ok(sample['scenario_peak_kw_limit']+1,sample['allocated_water_l'],sample),'water_over_limit_rejected':not utility_ok(sample['allocated_connected_kw'],sample['scenario_water_l_limit']+1,sample)}
assert all(neg.values())
raw=(D/(tag+'operation-scenarios.json')).read_bytes()
out={'status':'PASS exact worker partition, minute-by-minute skill coverage, duty and relief, conditional utility limits and gate adapters; no actual operation claim','scenario_hub_rows_checked':count,'unique_worker_partition_exact':True,'staff_service_minutes_checked':shift_minutes,'facility_minute_skill_checks':site_minute_skill_checks,'replay_rows_checked':replay_rows,'lift_power_gate_rows_checked':lift_checked,'actual_verified_operating_rows':actual_verified,'source_sha256_match':True,'negative_mutations_rejected':neg,'raw_sha256':hashlib.sha256(raw).hexdigest(),'raw_bytes':len(raw)}
(D/(tag+'operation-scenarios.json.gz')).write_bytes(gzip.compress(raw,mtime=0));out['gzip_sha256']=hashlib.sha256((D/(tag+'operation-scenarios.json.gz')).read_bytes()).hexdigest();assert gzip.decompress((D/(tag+'operation-scenarios.json.gz')).read_bytes())==raw
(D/(tag+'audit.json')).write_text(json.dumps(out,indent=2)+'\n');print(out)
