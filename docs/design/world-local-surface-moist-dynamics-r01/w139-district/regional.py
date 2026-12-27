import importlib.util,json,csv,hashlib,math,gzip,io
from pathlib import Path
P=Path(__file__).resolve().parent;W=P.parent
spec=importlib.util.spec_from_file_location('w139district',P/'build.py');d=importlib.util.module_from_spec(spec);spec.loader.exec_module(d)
source=W/'w139-food/daily.csv.gz'
rows=[r for r in d.C(source) if r['country_id']=='P147' and int(r['day'])<=112]
selected=['PLAN_BASE','PLAN_DRY50','PLAN_LIMITED','PLAN_NO_CONTRACT','PLAN_LEAD_OUTAGE','PLAN_RESERVE14','PLAN_RESERVE16']
oldcfg=d.normalized(d.old['scenario_inputs']['SHORT_112'])
stable={'protein_chilled_g':0,'pulse_dry_g':480,'veg_fresh_g':0,'veg_preserved_g':1920,'fruit_fresh_g':0,'fruit_preserved_g':1200,'oil_g':200}
def quota(r,demand,served,base):
 den=float(r[demand]);frac=max(0,min(1,float(r[served])/den)) if den else 0
 return (round(base*frac) if abs(frac-1)<1e-7 else math.floor(base*frac)),frac
cfgs={};mapping=[]
for sc in selected:
 rr=sorted([r for r in rows if r['scenario']==sc],key=lambda r:int(r['day']));assert len(rr)==112 and all(r['climate_quality']=='PROVISIONAL_PLANNING_STRESS_ONLY' for r in rr)
 grain_water=[];groc=[];gate=[]
 for i,r in enumerate(rr):
  g,gf=quota(r,'cereal_demand_t','cereal_consumed_t',3200);w,wf=quota(r,'gross_household_water_demand_m3','gross_household_water_served_m3',200)
  total=float(r['local_capture_m3'])+float(r['external_water_m3']);road=min(1,max(0,float(r['external_water_m3'])/total)) if total>0 and float(r['water_trucks'])>0 else 0
  tr=math.floor(w*road);grain_water.append((g,w-tr,tr))
  lead=r.get('pulse_demand_t') not in ('',None) and r.get('oil_demand_t') not in ('',None)
  pg,pf=quota(r,'pulse_demand_t','pulse_consume_t',480) if lead else (480,None);og,of=quota(r,'oil_demand_t','oil_consume_t',200) if lead else (200,None)
  groc.append({**stable,'pulse_dry_g':pg,'oil_g':og})
  if int(float(r['route_slots']))==0:gate.append(i)
  mapping.append(dict(regional_scenario=sc,day=i,climate_quality=r['climate_quality'],grain_g=g,grain_served_fraction=gf,pulse_g=pg,pulse_served_fraction=pf,oil_g=og,oil_served_fraction=of,water_pipe_l=w-tr,water_tanker_l=tr,life_water_served_fraction=wf,hydro_source=r['hydro_source'],other_groups='synthetic finite veg/fruit',actual_capacity=None))
 cfg={**oldcfg,'allocation_policy':'deficit_bundle','food_mode':True,'grocery_daily_g':stable,'physical_grocery_daily':groc,'physical_daily_inputs':grain_water,'quotas':[(384,0)]*8,'cereal_caps_g':[0]*8,'road_water_caps_l':[0]*8,'road_days':gate,'ride_days':gate,'backup_cargo_days':[],'backup_ride_days':[],'daily_primary_freight_slots':3,'daily_backup_freight_slots':3,'worker_break_permission':True,'allocation_rotation':True,'retry_cereal_order':True,'cereal_demand_driven':True,'grocery_payload_g':20000}
 cfgs['REGION_'+sc]=cfg
 if sc=='PLAN_LEAD_OUTAGE':cfgs['REGION_'+sc+'_RIGHTS']={**cfg,'backup_cargo_days':gate,'backup_ride_days':gate}
logs=[];days=[];res=[];fac=[];veh=[];cases=[];meals=[];cold=[];plans=[];alloc=[];re=[];nutri=[];summ=[]
for n,cfg in cfgs.items():
 ll,dd,ss,rr,ff,vv,cc,ce,st,mm,cr,mp,aa,rv,np=d.execute(n,cfg)
 logs+=ll;days+=dd;res+=rr;fac+=ff;veh+=vv;cases+=cc;meals+=mm;cold+=cr;plans+=mp;alloc+=aa;re+=rv;nutri+=np
 s=d.summarize(n,ll,dd,ss,rr,ff,vv,cc,ce,st,mm,cr,mp,aa,rv,np);summ.append(s)
 print(n,s['individual_ok'],s['person_min'],s['person_max'],s['zero_meal_persondays'],s['water_blocked_l'],s['clinic_final_unserved'],s['ride_blocked'],flush=True)
checks={}
def ck(k,v):checks[k]=bool(v);assert v,k
ck('only_provisional_planning_input_no_invalid_credit',len(mapping)==len(selected)*112 and all(x['climate_quality']=='PROVISIONAL_PLANNING_STRESS_ONLY' and not x['regional_scenario'].startswith('INVALID') for x in mapping))
ck('all_groups_conserved',all(all(s['initial'][u]==s['end'][u]+s['consumed'].get(u,0) for u in s['initial']) for s in summ))
ck('fixed_8_41',len(res)==len(cfgs)*112*41 and len(meals)==len(cfgs)*112*24)
ck('daily_release_not_early',all(int(x['source'].split(':')[-1])==x['day'] for x in logs if x['action'] in ('daily-regional-input-release','daily-grocery-release')))
ck('all_allocation_ids_unique',len({(a['scenario'],a['meal_id']) for a in alloc})==len(alloc))
ck('integer_slots',all(x['freight_trips']<=x['freight_slots'] for x in days))
def save(n,rows,comp=False):
 if not rows:return
 b=io.StringIO(newline='');w=csv.DictWriter(b,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows);v=b.getvalue().encode()
 if comp:
  with open(P/n,'wb') as fp:
   with gzip.GzipFile(filename='',fileobj=fp,mode='wb',mtime=0) as gz:gz.write(v)
 else:(P/n).write_bytes(v)
save('regional-mapping.csv',mapping);save('regional-daily.csv',days);save('regional-meals.csv.gz',meals,True);save('regional-ledger.csv.gz',logs,True);save('regional-reservations.csv.gz',res,True);save('regional-clinical.csv',cases);save('regional-allocation.csv.gz',alloc,True);save('regional-pattern-proxies.csv.gz',nutri,True)
(P/'regional-results.json').write_text(json.dumps({'scope':'only provisional W139 planning source; invalid W138 climate excluded from sizing, no actual capacity or nutrition','source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'checks':checks,'scenario_inputs':cfgs,'summary':summ},ensure_ascii=False,indent=2)+'\n')
print('checks',len(checks))
