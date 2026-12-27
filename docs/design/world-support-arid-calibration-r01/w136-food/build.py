"""W136 multi-country cereal, household water and integer shipments. Conditional only."""
from pathlib import Path
import csv,json,hashlib,math
import numpy as np
from scipy.optimize import milp,LinearConstraint,Bounds
P=Path(__file__).resolve().parent;W=P.parent
def read(p):return list(csv.DictReader(p.open()))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def put(name,rows):
 with (P/name).open('w',newline='') as f:
  wr=csv.DictWriter(f,fieldnames=list(rows[0]));wr.writeheader();wr.writerows(rows)
pop=read(W/'w132-country/country-177-water-demand-and-conditions.csv'); base=read(W/'w134-food/country-scenario-summary.csv')
old=read(W/'w135-food/seasonal.csv'); hydro=read(W/'w135-hydro/country-seasonal-water-sensitivity.csv')
prior_verified=W/'w135-hydro/country-seasonal-water-sensitivity-five.csv'
assert sha(prior_verified)=='9b0a0dd39cb5694aeaf2ccb4dca08286633917da650c53b9d118dec24691ce3e'
assert len(pop)==177 and sum(int(z['migration_candidate_total']) for z in pop)==500_000_000
cids=['P143','P144','P145','P146','P147']; seasons=['N_spring','N_summer','N_autumn','N_winter']
newpath=W/'w136-hydro/country-seasonal-calibration.csv'
new=read(newpath) if newpath.exists() else []
print('newhydro',len(new), list(new[0]) if new else None)
cs=[]
for cid in cids:
 p=next(z for z in pop if z['country_id']==cid);b=next(z for z in base if z['country_id']==cid)
 n=int(p['migration_candidate_total']);assert n==int(b['population']) and int(b['housing_unplaced'])==0
 cs.append(dict(id=cid,n=n,D=n*.4*14/1000,G=float(p['water_gross_required_L_day_loss25'])*14/1e6,warm=float(b['warm_food_reserved_km2'])*.1,rain=float(b['rain_food_reserved_km2'])*.1,route=int(b['route_components']),cells=int(b['owned_cells'])))
assert sum(c['cells'] for c in cs)==4043
# units: grain t, water 1000m3, area 1000ha, vehicles integer. Shared donor caps per season.
scenarios=[
 dict(id='L_OLD',climate='L_baseline',pipe=2.5,food=2.1,slots=100,mode='pipe',rights=.1,pool_grain=16000,pool_water=6000,store=21,wstore=14),
 dict(id='P_ONLY',climate='P_only',pipe=2.5,food=2.1,slots=100,mode='pipe',rights=.1,pool_grain=16000,pool_water=6000,store=21,wstore=14),
 dict(id='J_JOINT',climate='P_ET_bucket_joint',pipe=2.5,food=2.1,slots=100,mode='pipe',rights=.1,pool_grain=16000,pool_water=6000,store=21,wstore=14),
 dict(id='K_LIMITED_DONOR',climate='P_ET_bucket_joint',pipe=1,food=1,slots=100,mode='pipe',rights=.1,pool_grain=5000,pool_water=1500,store=7,wstore=3),
 dict(id='M_NO_RIGHTS',climate='P_ET_bucket_joint',pipe=0,food=0,slots=100,mode='pipe',rights=0,pool_grain=0,pool_water=0,store=7,wstore=3),
 dict(id='N_SHARED_ROAD',climate='P_ET_bucket_joint',pipe=2.5,food=2.1,slots=400,mode='road',rights=.1,pool_grain=16000,pool_water=6000,store=21,wstore=14),
 dict(id='O_RESERVE_CLOSURE',climate='P_ET_bucket_joint',pipe=2.5,food=2.1,slots=100,mode='pipe',rights=.1,pool_grain=16000,pool_water=8000,store=21,wstore=14,outage=1),
 dict(id='Q_LITERAL_CROP',climate='P_ET_bucket_joint',pipe=2.5,food=2.1,slots=100,mode='pipe',rights=.1,pool_grain=16000,pool_water=6000,store=21,wstore=14,literal=True),
 dict(id='R_LOCAL25',climate='P_ET_bucket_joint',pipe=4,food=2.1,slots=100,mode='pipe',rights=.1,pool_grain=16000,pool_water=12000,store=21,wstore=14,local25=True),
 dict(id='S_LOSS_LOW_EFF',climate='P_ET_bucket_joint',pipe=2.5,food=2.1,slots=100,mode='pipe',rights=.1,pool_grain=16000,pool_water=6000,store=21,wstore=14,eff=.6,et=650,recovery=.7),
 dict(id='T_NO_RAIN_CREDIT',climate='P_ET_bucket_joint',pipe=2.5,food=2.1,slots=100,mode='pipe',rights=.1,pool_grain=16000,pool_water=6000,store=21,wstore=14,no_rain=True),
 dict(id='U_NO_RAIN_LIMITED',climate='P_ET_bucket_joint',pipe=1,food=1,slots=100,mode='pipe',rights=.1,pool_grain=5000,pool_water=1500,store=7,wstore=3,no_rain=True)]
# source names for W135 fallback until W136 exact file; explicit proxy labels
print('old scenario keys',sorted(set(x['scenario'] for x in hydro)))
def source(cid,key):
 if new:
  r=[x for x in new if x['country_id']==cid and x['scenario']==key]
  # file may have duplicate alternate time mappings; same generated value across mappings, use by season
  return np.array([float(next(z for z in r if z['season']==t)['generated_m3']) for t in seasons]),'W136:'+key
 if key=='L_baseline':
  r=[x for x in hydro if x['country_id']==cid and x['scenario']=='L_recovered_baseline']
  return np.array([float(next(z for z in r if z['season']==t)['generated_m3']) for t in seasons]),'W135:L_recovered_baseline'
 # W135 rainfall proxy reported as separate candidate
 keys=sorted(set(z['scenario'] for z in hydro));k=next((k for k in keys if ('W112' in k and ('P_ET' not in k))),None)
 if k:
  r=[x for x in hydro if x['country_id']==cid and x['scenario']==k]
  return np.array([float(next(z for z in r if z['season']==t)['generated_m3']) for t in seasons]),'W135_proxy:'+k
 raise RuntimeError(keys)
# country 2 crop areas + 4x9: import grain, grain stock, grain gap, local water, pipe water, truck water, water stock, water gap, grain truck, water truck => 10.
K=10; stride=2+4*K;N=len(cs)*stride
det=[];summ=[];donors=[];checks=[]
def ck(id,v):
 checks.append(dict(id=id,passed=bool(v)));assert v,id
for s in scenarios:
 A=[];lo=[];hi=[]; lower=np.zeros(N);upper=np.zeros(N);integ=np.zeros(N,dtype=int);groups=[];by={}
 def con(a,l=-np.inf,h=np.inf):A.append(a);lo.append(l);hi.append(h)
 def vec():return np.zeros(N)
 for ci,c in enumerate(cs):
  j=ci*stride; water,tag=source(c['id'],s['climate']);by[ci]=(water,tag)
  D,G=c['D'],c['G'];recovery=s.get('recovery',.85);iy=4.229;ry=2.465;eff=s.get('eff',.7);et=s.get('et',550)
  # Literal days: no first-56d harvest and no new cropped land is assumed in this start-up supply comparison.
  upper[j:j+2]=[0,0] if s.get('literal') else [0 if s.get('no_rain') else c['rain'],c['warm']]
  a=vec();a[j:j+2]=1;con(a,h=c['warm'])
  if s.get('local25'):
   a=vec();a[j:j+2]=[-ry*1000*recovery,-iy*1000*recovery];con(a,h=-D)
  for t in range(4):
   q=j+2+t*K;closed=s.get('outage',-1)==t;slots=0 if closed or not c['route'] else s['slots']*14
   # For closure, independent pipe physically closed too (same shock); donor caps still finite.
   e=0 if closed else G*s['pipe'];f=0 if closed else D*s['food']
   upper[q:q+K]=[f,D*s['store']/14,D,water[t]*s['rights']/1000,e if s['mode']=='pipe' else 0,e if s['mode']=='road' else 0,G*s['wstore']/14,G,slots,slots]
   if t==3:upper[q+1]=upper[q+6]=0
   integ[q+8:q+10]=1
   a=vec();a[q]=1;a[q+1]=-1;a[q+2]=1
   if t:a[q-K+1]=.98
   if t==3:a[j:j+2]=[ry*1000*recovery,iy*1000*recovery]
   con(a,D,D)
   a=vec();a[q+3:q+8]=[1,1,1,-1,1];a[j+1]=-et*10/eff*[.1,.3,.4,.2][t]
   if t:a[q-K+6]=.99
   con(a,G,G)
   a=vec();a[q]=1;a[q+8]=-25;con(a,h=0)
   a=vec();a[q+5]=1;a[q+9]=-.025;con(a,h=0)
   a=vec();a[q+8:q+10]=1;con(a,h=slots)
   groups.append((ci,t,q,slots))
 for t in range(4):
  a=vec();b=vec()
  for ci,ti,q,slots in groups:
   if ti==t:a[q]=1;b[q+4:q+6]=1
  con(a,h=s['pool_grain']);con(b,h=s['pool_water'])
 def opt(o):
  r=milp(o,integrality=integ,bounds=Bounds(lower,upper),constraints=LinearConstraint(np.array(A),lo,hi),options={'time_limit':30,'mip_rel_gap':1e-7})
  assert r.success,(s['id'],r.message)
  return r
 # objective lexicographic total life water first, cereal second, then external and local consumption+integer trip penalty
 o=vec()
 for _,_,q,_ in groups:o[q+7]=1
 r=opt(o);con(o,h=r.fun+1e-5)
 o=vec()
 for _,_,q,_ in groups:o[q+2]=1
 r=opt(o);con(o,h=r.fun+1e-5)
 o=vec()
 for _,_,q,_ in groups:o[q:q+K]=[.001,0,0,.01,1,1,0,0,.00001,.00001]
 r=opt(o);x=r.x
 ck(s['id']+' constraints all',np.all(np.array(A)@x<=np.array(hi)+1e-4) and np.all(np.array(A)@x>=np.array(lo)-1e-4))
 ck(s['id']+' integral vehicles',np.max(abs(x[integ==1]-np.round(x[integ==1])))<1e-5)
 ck(s['id']+' bounds',np.all(x>=lower-1e-5) and np.all(x<=upper+1e-5))
 for ci,c in enumerate(cs):
  j=ci*stride;D,G=c['D'],c['G'];water,tag=by[ci];z=x[j+2:j+stride].reshape(4,K)
  harvest=(2.465*x[j]+4.229*x[j+1])*1000*s.get('recovery',.85)
  if s.get('no_rain'):ck(s['id']+c['id']+' no unverified rain credit',abs(x[j])<1e-7)
  if s.get('literal'):ck(s['id']+c['id']+' no early harvest',abs(harvest)<1e-7)
  for _,t,q,slots in [v for v in groups if v[0]==ci]:
   v=x[q:q+K];ft=int(round(v[8]));wt=int(round(v[9]))
   ck(s['id']+c['id']+seasons[t]+' discrete',ft+wt<=slots and v[0]<=ft*25+1e-5 and v[5]*1000<=wt*25+.01)
   det.append(dict(country_id=c['id'],scenario=s['id'],season=seasons[t],days=14,hydro_source=tag,generated_m3=water[t],cereal_demand_t=D,harvest_t=harvest if t==3 else 0,cereal_import_t=v[0],cereal_storage_t=v[1],cereal_unmet_t=v[2],gross_life_water_demand_m3=G*1000,local_gross_water_m3=v[3]*1000,external_pipe_water_m3=v[4]*1000,external_road_water_m3=v[5]*1000,water_storage_m3=v[6]*1000,life_net_water_unmet_m3=v[7]*750,irrigation_gross_water_m3=x[j+1]*s.get('et',550)*10/s.get('eff',.7)*[.1,.3,.4,.2][t]*1000,integer_food_trucks=ft,integer_water_trucks=wt,available_vehicle_slots=slots,actual_capacity=None))
  sm=z.sum(0);summ.append(dict(country_id=c['id'],scenario=s['id'],population=c['n'],housing_unplaced=0,cereal_demand_t=D*4,harvest_t=harvest,cereal_unmet_t=sm[2],cereal_import_t=sm[0],net_water_unmet_m3=sm[7]*750,external_gross_water_m3=(sm[4]+sm[5])*1000,grain_storage_peak_t=max(z[:,1]),water_storage_peak_m3=max(z[:,6])*1000,rain_crop_ha=x[j]*1000,irrig_crop_ha=x[j+1]*1000,trip_count=int(round(sm[8]+sm[9])),actual_capacity=None,rights_verified=False,adopted=False))
 for t in range(4):
  qr=[q for _,ti,q,_ in groups if ti==t];food=sum(x[q] for q in qr);w=sum(x[q+4]+x[q+5] for q in qr)
  ck(s['id']+seasons[t]+' donor conserved',food<=s['pool_grain']+1e-5 and w<=s['pool_water']+1e-5)
  donors.append(dict(scenario=s['id'],season=seasons[t],donor_cereal_cap_t=s['pool_grain'],donor_cereal_used_t=food,donor_water_cap_m3=s['pool_water']*1000,donor_water_used_m3=w*1000,actual_donor=None))
 print(s['id'],round(sum(z['cereal_unmet_t'] for z in summ if z['scenario']==s['id']),2),round(sum(z['net_water_unmet_m3'] for z in summ if z['scenario']==s['id'])),flush=True)
put('summary.csv',summ);put('seasonal.csv',det);put('shared-donors.csv',donors)
cal=[]
oldrefs=read(W/'w135-food/calibration.csv')
for c in cs:
 r=next(z for z in oldrefs if z['country_id']==c['id'])
 cal.append(dict(country_id=c['id'],population=c['n'],real_ref_cereal_yield_kg_ha=r['real_cereal_yield_kg_ha'],real_ref_year=r['year'],cereal_ration_kg_person_day=.4,WFP_maize_meal_kcal_at_400g=1440,WFP_emergency_energy_reference_kcal=2100,illustrative_energy_not_from_maize_kcal=660,crop_physical_days_low=120,crop_physical_days_high=150,world_days_per_year=56,physical_days_per_cycle_world_years_low=120/56,physical_days_per_cycle_world_years_high=150/56,literal_first_year_harvest=False,full_nutrition_verified=False,game_growth_speed_verified=False))
put('units-and-growth-calibration.csv',cal)
time=[]
for c in cs:
 for key in ['L_baseline','P_only','P_ET_bucket_joint']:
  w,tag=source(c['id'],key)
  for t in range(4):
   for days in (14,91.25):
    g=c['G']*1000*days/14
    time.append(dict(country_id=c['id'],climate=key,hydro_source=tag,season=seasons[t],days=days,generated_m3=w[t],hypothetical_capture_fraction=.1,gross_household_demand_m3=g,minimum_other_source_if_capture_10pct_m3=max(0,g-.1*w[t]),actual_capacity=None))
put('time-mapping-sensitivity.csv',time)
# W135 counterexamples are preserved rather than silently repairing previous report.
neg=[]
for z in old:
 if z['scenario']!='E_ROAD_SHARED':continue
 f=int(z['food_payload_vehicles']);w=int(z['water_vehicles_if_trucked'])
 if f+w>5600:neg.append(dict(old_country=z['country_id'],old_season=z['season'],old_food_trucks=f,old_water_trucks=w,old_combined=f+w,old_slots=5600,detected=True))
ck('W135 rounding counterexample reproduced',len(neg)>=3);put('negative-w135-rounding.csv',neg)
ck('all scenarios 5 countries',all(sum(z['scenario']==s['id'] for z in summ)==5 for s in scenarios))
ck('no actual capacity or rights',all(z['actual_capacity'] is None and not z['rights_verified'] for z in summ))
(P/'validation.json').write_text(json.dumps(dict(passed=len(checks),checks=checks,case_count=len(summ),season_rows=len(det),world_population=500000000,excluded_detached=697,owned_cells=4043,hydro136_used=bool(new)),indent=2))
(P/'assumptions.json').write_text(json.dumps(dict(cereal_kg_per_person_day=.4,season_days=14,food_payload_t=25,water_payload_m3=25,crop_days_earth=[120,150],compressed_growth_assumption='one 56-day cycle vs literal scenario zero early harvest',crop_yield_hypothesis_t_ha=[2.465,4.229],food_storage_loss_per_season=.02,water_storage_loss_per_season=.01,actual_capacity=None,scenarios=scenarios),indent=2))
files=['w132-country/country-177-water-demand-and-conditions.csv','w134-food/country-scenario-summary.csv','w135-food/seasonal.csv','w135-food/calibration.csv','w135-hydro/country-seasonal-water-sensitivity-five.csv','w135-hydro/country-seasonal-water-sensitivity.csv','w135-food/source-references.csv','w136-food/new-primary-sources.csv']
if new:files.append(str(newpath.relative_to(W)))
(P/'source-manifest.json').write_text(json.dumps([dict(path=f,sha256=sha(W/f)) for f in files],indent=2))
