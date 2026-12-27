import importlib.util,sys,json,csv,gzip,io,hashlib,math
from pathlib import Path
P=Path(__file__).resolve().parent;W=P.parent
spec=importlib.util.spec_from_file_location('w138district',P/'build.py');d=importlib.util.module_from_spec(spec);spec.loader.exec_module(d)
source=W/'w138-food/daily.csv.gz'
rows=[r for r in d.C(source) if r['country_id']=='P147' and int(r['day'])<=112]
# Use lead scenarios where pulse and oil are physically tracked plus a negative donor case.
selected=['SAT_FOOD_LEAD','SAT_FOOD_LEAD_OUTAGE','SAT_LIMITED']
oldcfg=d.old['scenario_inputs']['BOUNDARY_RIGHTS_CEREAL_RETRY_112'];oldcfg={**oldcfg,'staff_absent':{int(k):v for k,v in oldcfg['staff_absent'].items()}}
stable={'protein_chilled_g':0,'pulse_dry_g':480,'veg_fresh_g':0,'veg_preserved_g':1920,'fruit_fresh_g':0,'fruit_preserved_g':1200,'oil_g':200}
def quota(r,demand,served,base):
 den=float(r[demand]);frac=max(0,min(1,float(r[served])/den)) if den else 0
 return (round(base*frac) if abs(frac-1)<1e-7 else math.floor(base*frac)),frac
cfgs={};mapping=[]
for sc in selected:
 rr=sorted([r for r in rows if r['scenario']==sc],key=lambda r:int(r['day']));assert len(rr)==112
 grain_water=[];groc=[];gate=[]
 for i,r in enumerate(rr):
  g,gf=quota(r,'cereal_demand_t','cereal_consumed_t',3200)
  w,wf=quota(r,'gross_household_water_demand_m3','gross_household_water_served_m3',200)
  total=float(r['local_capture_m3'])+float(r['external_water_m3']);road=min(1,max(0,float(r['external_water_m3'])/total)) if total>0 and float(r['water_trucks'])>0 else 0
  tr=math.floor(w*road);grain_water.append((g,w-tr,tr))
  lead=r.get('pulse_demand_t') not in ('',None) and r.get('oil_demand_t') not in ('',None)
  pg,pf=quota(r,'pulse_demand_t','pulse_consume_t',480) if lead else (480,None)
  og,of=quota(r,'oil_demand_t','oil_consume_t',200) if lead else (200,None)
  groc.append({**stable,'pulse_dry_g':pg,'oil_g':og})
  if int(float(r['route_slots']))==0:gate.append(i)
  mapping.append(dict(regional_scenario=sc,day=i,grain_g=g,grain_served_fraction=gf,pulse_g=pg,pulse_served_fraction=pf,oil_g=og,oil_served_fraction=of,water_pipe_l=w-tr,water_tanker_l=tr,life_water_served_fraction=wf,other_groups='synthetic finite veg/fruit, no physical national inference',hydro_source=r['hydro_source'],actual_capacity=None))
 cfg={**oldcfg,'food_mode':True,'grocery_daily_g':stable,'physical_grocery_daily':groc,'physical_daily_inputs':grain_water,'quotas':[(384,0)]*8,'cereal_caps_g':[0]*8,'road_water_caps_l':[0]*8,'road_days':gate,'ride_days':gate,'backup_cargo_days':[],'backup_ride_days':[],'daily_primary_freight_slots':3,'daily_backup_freight_slots':3,'worker_break_permission':True,'allocation_rotation':True,'retry_cereal_order':True,'cereal_demand_driven':True,'grocery_payload_g':20000}
 cfgs['REGION_'+sc]=cfg
 if 'OUTAGE' in sc:cfgs['REGION_'+sc+'_RIGHTS']={**cfg,'backup_cargo_days':gate,'backup_ride_days':gate}
# Clinic qualification and schedule are independently regression-tested with old config and no physical food change.
for sc in ('COVER_56','UNQUALIFIED_56','REBOOK_56'):
 c=d.old['scenario_inputs'][sc];cfgs['REGRESSION_'+sc]={**c,'staff_absent':{int(k):v for k,v in c['staff_absent'].items()}}
L=[];R=[];D=[];V=[];F=[];C=[];E=[];S=[];M=[];T=[];P0=[];summ=[]
for n,c in cfgs.items():
 ll,dd,ss,rr,ff,vv,cc,ce,st,mm,cr,mp=d.execute(n,c);L+=ll;D+=dd;R+=rr;F+=ff;V+=vv;C+=cc;E+=ce;S+=st;M+=mm;T+=cr;P0+=mp
 s={**ss,'days':len(dd),'individual_ok':sum(x['status']=='fulfilled' for x in mm),'individual_total':len(mm),'planned_meal_ok':sum(x['meal_planned_ok'] for x in dd),'pulse_g_consumed':ss['consumed'].get('pulse_dry_g',0),'oil_g_consumed':ss['consumed'].get('oil_g',0),'direct_water_blocked_l':sum(x['water_blocked'] for x in dd),'ride_blocked':sum(x['ride_blocked'] for x in dd),'clinic_original_failed':sum(x['initial']=='blocked' for x in cc),'clinic_recovered':sum(x['eventual']=='rebooked_fulfilled' for x in cc),'clinic_final_unserved':sum(x['eventual'] not in ('fulfilled','rebooked_fulfilled') for x in cc),'service_gap_min':sum(x['service_staff_gap_min'] for x in dd)}
 summ.append(s);print(n,s['individual_ok'],s['individual_total'],s['pulse_g_consumed'],s['oil_g_consumed'],s['clinic_original_failed'],s['clinic_recovered'],flush=True)
checks={}
def ck(n,v):checks[n]=bool(v);assert v,n
q={s['scenario']:s for s in summ}
ck('all_source_days_112',len(mapping)==len(selected)*112)
ck('all_24_daily_individual',len(M)==sum(s['days']*24 for s in summ if s['scenario'].startswith('REGION_')))
ck('all_original_41_daily',len(R)==sum(s['days']*41 for s in summ))
ck('pulse_oil_not_fabricated',all(r['pulse_served_fraction'] is not None and r['oil_served_fraction'] is not None for r in mapping if 'LEAD' in r['regional_scenario']))
ck('sources_not_released_early',all(int(r['source'].split(':')[-1])==r['day'] for r in L if r['action'] in ('daily-regional-input-release','daily-grocery-release')))
ck('all_resource_balances',all(all(s['initial'][u]==s['end'][u]+s['consumed'].get(u,0) for u in s['initial']) for s in summ))
ck('cover_qualification_regression',q['REGRESSION_COVER_56']['clinic_original_failed']==0 and q['REGRESSION_COVER_56']['service_gap_min']==120 and q['REGRESSION_UNQUALIFIED_56']['clinic_original_failed']==2)
ck('rebook_regression',q['REGRESSION_REBOOK_56']['clinic_original_failed']==2 and q['REGRESSION_REBOOK_56']['clinic_recovered']==2)
def save(n,rows,comp=False):
 if not rows:return
 b=io.StringIO(newline='');w=csv.DictWriter(b,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows);v=b.getvalue().encode()
 if comp:
  with open(d.P/n,'wb') as fp:
   with gzip.GzipFile(filename='',fileobj=fp,mode='wb',mtime=0) as gz:gz.write(v)
 else:(d.P/n).write_bytes(v)
save('regional-mapping.csv',mapping);save('regional-daily.csv',D);save('regional-meals.csv.gz',M,True);save('regional-ledger.csv.gz',L,True);save('regional-reservations.csv.gz',R,True);save('regional-vehicles.csv.gz',V,True);save('regional-clinical-cases.csv',C);save('regional-clinical-events.csv',E);save('regional-staff-intervals.csv',S);save('regional-cold-ledger.csv',T);save('regional-meal-plans.csv.gz',P0,True)
(d.P/'regional-results.json').write_text(json.dumps({'scope':'conditionally map daily served ratios for cereal, pulse, oil and water; no nutrition; vegetable/fruit synthetic independent sources','source_sha256':{source.name:hashlib.sha256(source.read_bytes()).hexdigest()},'source_scenarios':selected,'scenario_inputs':cfgs,'checks':checks,'summary':summ},ensure_ascii=False,indent=2)+'\n')
print('checks',len(checks))
