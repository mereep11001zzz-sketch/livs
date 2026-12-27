import importlib.util,json,csv
from pathlib import Path
P=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('d',P/'build.py');d=importlib.util.module_from_spec(spec);spec.loader.exec_module(d)
cfg=d.normalized(d.old['scenario_inputs']['SHORT_112'])
cfg.update(horizon=56,quotas=cfg['quotas'][:4],cereal_caps_g=cfg['cereal_caps_g'][:4],allocation_policy='deficit_bundle',power_days=list(range(14,21)),water_days=list(range(14,21)),cold_forced_failure_days=list(range(14,21)),cabinet_cap_wh=12000,water_tank_cap_l=3000)
for k in ('physical_daily_inputs','physical_grocery_daily','road_water_caps_l'):
 if cfg.get(k) is not None:cfg[k]=cfg[k][:56 if k!='road_water_caps_l' else 4]
# Each scenario uses exactly the same sources, day-14 outage and world schedule; only initial tie direction changes.
def metrics(np):
 r=[]
 for p in d.f['people']:
  a=p['id'];v=[x['meal_slots_ok'] for x in sorted([x for x in np if x['actor']==a],key=lambda x:x['day'])]
  r.append(dict(actor=a,total=sum(v),worst7=min(sum(v[i:i+7]) for i in range(len(v)-6)),zero_days=sum(n==0 for n in v)))
 return r
rows=[];checks={};summ=[]
for i in range(8):
 n=f'OFFSET{i}'
 ll,dd,ss,rr,ff,vv,cc,ce,st,mm,cr,mp,aa,re,np=d.execute(n,{**cfg,'rotation_offset':i})
 ac=metrics(np)
 for a in ac:
  m=sorted([x for x in mm if x['actor']==a['actor']],key=lambda x:(x['day'],x['serve']));streak=mx=0
  for x in m:
   streak=streak+1 if x['status']!='fulfilled' else 0;mx=max(mx,streak)
  a.update(offset=i,longest_consecutive_missed_meals=mx);rows.append(a)
 checks[n]=all(ss['initial'][u]==ss['end'][u]+ss['consumed'].get(u,0) for u in ss['initial'])
 summ.append(dict(offset=i,total=sum(a['total'] for a in ac),min_person=min(a['total'] for a in ac),max_person=max(a['total'] for a in ac),worst_rolling7=min(a['worst7'] for a in ac),max_missed_streak=max(x['longest_consecutive_missed_meals'] for x in rows if x['offset']==i),zero_persondays=sum(a['zero_days'] for a in ac)))
 print(summ[-1],flush=True)
assert all(checks.values())
with open(P/'offsets.csv','w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
(P/'offsets.json').write_text(json.dumps({'scope':'eight offsets; matched fixed first-world-year stock + day14–20 outage; only tie rank offset varies, 56 days each','checks':checks,'summary':summ},indent=2)+'\n')
