import json,copy,hashlib,gzip
from collections import Counter
from pathlib import Path
from solver import simulate
P=Path('w128-utility')
BASE=Path('w127-utility/flow-expanded/utility-scenarios.json')
base=json.loads(BASE.read_text())
def sha(f):return hashlib.sha256(Path(f).read_bytes()).hexdigest()
def minutes(x):return sum(b-a for a,b in x['utility_windows_min'])
def run(name,reserve):
 D=copy.deepcopy(base)
 D.update(status='conditional same W127 upstream capacities/equipment, reactive water reserve sensitivity only' if reserve else 'conditional exact W127 fixed utility reproduction; passive routes and existing-facility assignment do not require new utility loads',source_sha256={str(BASE):sha(BASE)},clinic_future_reserve_enabled=reserve)
 D['scenarios']=[dict(scenario_id=sc['scenario_id'],hubs=[simulate(h,n,sc['scenario_id'],reserve) for h,n in D['network'].items()]) for sc in base['scenarios']]
 if not reserve:assert D['scenarios']==base['scenarios']
 else:
  # All nonwater interruption cases must remain numerically identical.
  for s,b in zip(D['scenarios'],base['scenarios']):
   if s['scenario_id']=='water-source-outage':continue
   t=copy.deepcopy(s)
   for h in t['hubs']:
    for row in h['slots']:assert row.pop('clinic_future_reserve_target_l')==0
   assert t==b
 out=P/name;out.mkdir(exist_ok=True)
 raw=json.dumps(D,separators=(',',':'),ensure_ascii=False).encode()
 (out/'utility-scenarios.json').write_bytes(raw);(out/'utility-scenarios.json.gz').write_bytes(gzip.compress(raw,mtime=0))
 metrics=[]
 for sc in D['scenarios']:
  for row in sc['hubs']:
   h=row['hub_id'];net=D['network'][h];roles={x['id']:x['role'] for x in net['loads']}
   by_role=Counter()
   for typ in ['facilities','lifts','terminals']:
    for f in row[typ]:by_role[roles[f['facility_id']]]+=minutes(f)
   metrics.append(dict(scenario=sc['scenario_id'],hub=h,facility_min=sum(minutes(f) for f in row['facilities']),lift_min=sum(minutes(f) for f in row['lifts']),role_min=dict(by_role),water_min_l=min(s['water_storage_end_l'] for s in row['slots']),water_final_l=row['water_final_l'],source_peak_kw=max(s['power_source_draw_kw'] for s in row['slots']),reserved_source_kwh=row['daily_totals']['power_source_kwh'],water_delivered_l=row['daily_totals']['water_delivered_l'],water_source_l=row['daily_totals']['water_source_l'],reactive_reserve_denials=sum(s['blocked_reasons'].get('clinic_future_reserve',0) for s in row['slots'])))
 (out/'metrics.json').write_text(json.dumps(metrics,indent=2)+'\n')
 print(name,sha(out/'utility-scenarios.json'))
if __name__=='__main__':
 run('combined',False);run('clinic-reserve',True)
