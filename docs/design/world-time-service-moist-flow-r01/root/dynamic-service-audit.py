from pathlib import Path
import json,gzip,collections,hashlib
import numpy as np
P=Path(__file__).resolve().parent.parent
S='w126-operation/staff-duty-plan.json';U='w126-utilities/utility-scenarios.json';F='w123-transport/additional-Hstrict-summary.json'
def read(f):
 x=P/f
 return json.load(gzip.open(x,'rt')) if f.endswith('.gz') else json.loads(x.read_text())
v={(r['geometry_case'],r['scenario']):{p['hub_id']:p for p in r['hubs']} for r in read(S)['variants']}
utility={r['scenario_id']:{p['hub_id']:p for p in r['hubs']} for r in read(U)['scenarios']}
base={r['hub_id']:r for r in read(F)}
T=12;H=1440*T
def mask(w):
 a=np.zeros(H,dtype=bool)
 for l,r in w:a[l*T:r*T]=True
 return a
def audit_case(raw):
 param=raw['parameters'];geom='compact' if param['network']=='compact' else 'conflict_pruned'
 plan=v[geom,param['scenario']];uu=utility.get(param['utility'],{})
 checked=0;events=0;docks=0;rows=[]
 for r in raw['results']:
  h=r['hub_id']
  if h not in plan:continue
  p=plan[h];allworkers={q['worker_id']:q for q in p['workers']}
  for key in r['staff_outcomes']:assert key in allworkers
  arr={};dep={}
  for e in r['staff_events']:
   i=e['worker_id'];assert i in allworkers
   x=allworkers[i];assert e['facility_id']==x['facility_id'] and e['skill']==x['skill']
   if e['kind']=='arrive':assert i not in arr;arr[i]=e['tick']
   else:assert i in arr and i not in dep;dep[i]=e['tick'];assert dep[i]>=arr[i]
  assert sum(x['home_returned'] for x in r['staff_outcomes'].values())<=len(dep)<=len(arr)
  assert len(arr)==r['staff_arrived'] and len(dep)==r['staff_departed'];events+=len(r['staff_events'])
  # Count actual active skill per tick from recorded arrival/departure and roster.
  by=collections.defaultdict(list)
  for i,x in allworkers.items():
   if i in arr:by[x['facility_id']].append((x,arr[i],dep.get(i,H)))
  fo={f['id']:f for f in base[h]['facility_allocations']}
  windows={f['facility_id']:f['utility_windows_min'] for f in uu.get(h,{}).get('facilities',[])}
  for f in p['facilities']:
   fid=f['facility_id'];orig=fo[fid];req=f.get('staff_by_role')
   # W125 candidates restore full original budgets and keep nominal hours (TRANSIT exempt)
   if orig['persons_h']<=0 or orig.get('concurrent')==0:continue
   nominal=mask(orig['opening_min']);staffgate=nominal.copy()
   if req is not None:
    for skill,n in req.items():
     a=np.zeros(H,dtype=np.int16)
     for q,at,dt in by[fid]:
      if q['skill']!=skill:continue
      for l,u in q['work_min']:
       start=max(at,l*T);end=min(dt,u*T)
       if start<end:a[start:end]+=1
     staffgate &= (a>=n)
    assert int(staffgate.sum())==r['staff_gate_ticks'].get(fid,0),(h,fid,'staff_gate',staffgate.sum(),r['staff_gate_ticks'].get(fid,0))
    assert int(nominal.sum()-staffgate.sum())==r['staff_gate_fail_ticks'].get(fid,0)
   service=staffgate.copy()
   if fid in windows:service &= mask(windows[fid])
   elif windows and f['role']!='TRANSIT':service &= False
   assert int(service.sum())==r['service_gate_ticks'].get(fid,0),(h,fid,'service_gate',service.sum(),r['service_gate_ticks'].get(fid,0))
   assert int(staffgate.sum()-service.sum())==r['utility_gate_fail_ticks'].get(fid,0)
   checked+=1
  # Actual dock reservations from replayed events; limited 2 people per dock.
  cur=collections.Counter();peak=collections.Counter()
  for e in r['station_events']:
   dock=e['dock'];n=e['people'];assert n>0
   if e['kind']=='reserve':cur[dock]+=n;peak[dock]=max(peak[dock],cur[dock]);assert cur[dock]<=2
   elif e['kind']=='board':cur[dock]-=n;assert cur[dock]>=0
   else:raise AssertionError(e['kind'])
   assert cur[dock]==e['reserved'];docks+=1
  assert dict(+peak)=={k:v for k,v in r['dock_peak'].items() if v>0}
  assert dict(+cur)=={k:v for k,v in r['dock_reserved_end'].items() if v>0}
  rows.append({'hub_id':h,'staff_arrived':len(arr),'staff_departed':len(dep),'staff_returned':r['staff_tours_returned'],'actual_gate_ticks_sum':sum(r['service_gate_ticks'].values()),'staff_gate_ticks_sum':sum(r['staff_gate_ticks'].values()),'station_dock_events':len(r['station_events']),'reserved_at_end':sum(cur.values())})
 return {'parameters':param,'facility_tick_series_exact':checked,'staff_events_checked':events,'dock_events_checked':docks,'hubs':rows}
files=['w126-daily/'+x+'.json.gz' for x in ['terrace75-normal','terrace100-normal','terrace75-power','terrace75-water','strict75','pruned75-staff','pruned100-staff','compact-staff','compact-targeted']]
files=[x for x in files if (P/x).is_file()]
rows=[]
for f in files:
 a=read(f);rows.append(dict(file=f,**audit_case(a)))
out={'status':'Independent actual event-to-staff-gate/utility-gate and dock queue reconstruction. Only target N18/N21 with staff plans, 5s ticks; no actual physical upstream queue/wheelchair space/qualifications/safe evacuation certification. Other districts regression in primary report.','source_sha256':{f:hashlib.sha256((P/f).read_bytes()).hexdigest() for f in [S,U,F]+files},'rows':rows,'total_facility_tick_series_exact':sum(x['facility_tick_series_exact'] for x in rows),'total_staff_events_checked':sum(x['staff_events_checked'] for x in rows),'total_dock_events_checked':sum(x['dock_events_checked'] for x in rows)}
(P/'w126-root/dynamic-service-audit.json').write_text(json.dumps(out,indent=2)+'\n');print({k:v for k,v in out.items() if k.startswith('total')});print([r['file'] for r in rows])
