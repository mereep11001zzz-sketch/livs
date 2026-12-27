"""Daily crop phenology + finite supply policy. Experimental not AquaCrop implementation."""
from pathlib import Path
import csv,gzip,json,math,hashlib
import numpy as np
P=Path(__file__).resolve().parent;W=P.parent
def read(p):return list(csv.DictReader(gzip.open(p,'rt') if p.suffix=='.gz' else p.open()))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def put(n,r):
 with (P/n).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(r[0]));w.writeheader();w.writerows(r)
for line in (W/'w136-food/integrity-sha256.txt').read_text().splitlines():
 h,n=line.split(None,1);assert sha(W/'w136-food'/n.strip())==h
pop=read(W/'w132-country/country-177-water-demand-and-conditions.csv');land=read(W/'w132-country/new-five-cell-policy.csv.gz')
base=read(W/'w134-food/country-scenario-summary.csv')
old=read(W/'w136-hydro/country-seasonal-calibration.csv')
newpath=W/'w137-hydro/country-seasonal-snowcoupling.csv'
new=read(newpath) if newpath.exists() else []
geo=np.load(W/'w131-country/source/climate.npz');ids=geo['rows'].astype('int64')*3000+geo['cols']
cids=['P143','P144','P145','P146','P147'];seasons=['N_spring','N_summer','N_autumn','N_winter']
assert len(pop)==177 and sum(int(x['migration_candidate_total']) for x in pop)==500_000_000
C=[];thermal=[]
for cid in cids:
 pp=next(r for r in pop if r['country_id']==cid);b=next(r for r in base if r['country_id']==cid)
 cells=[r for r in land if r['scenario']=='BASE' and r['country_id']==cid];a=[int(r['cell_id']) for r in cells if r['eligible6']=='1' and r['climate_warm_supported']=='1']
 mask=np.isin(ids,a);assert mask.sum()==len(a)
 t=geo['temperature_C_by_lapse'][1][:,mask].mean(axis=1).astype(float)
 n=int(pp['migration_candidate_total']);food=n*.4/1000;water=float(pp['water_gross_required_L_day_loss25'])/1000;area=float(pp['W131_design_land_km2']);crop=food*14/(4.229*.85)
 assert crop<=float(b['warm_food_reserved_km2'])*100 and n==int(b['population']) and int(b['housing_unplaced'])==0
 C.append(dict(id=cid,n=n,food=food,water=water,land=area,crop=crop,owned=len(cells),temperature=t))
 for i,season in enumerate(seasons):thermal.append(dict(country_id=cid,season=season,temperature_proxy_C=t[i],matched_cells=len(a),source='W108 frozen W58 thermal index1, not coupled W137',plot_area_ha=crop))
assert sum(c['owned'] for c in C)==4043
# Default independent pipe plus finite daily shared donor caps from W136, 25t/25m³ truck payload.
sim=[
 dict(id='LEGACY_COMPRESS',speed=135/56,pipe=2.5,slots=100,graincap=16000,watercap=6000000,rights=.1,food_res=21,water_res=14,hydro='W136_baseline'),
 dict(id='LITERAL_135',speed=1,pipe=2.5,slots=100,graincap=16000,watercap=6000000,rights=.1,food_res=21,water_res=14,hydro='T_phase_and_melt_14d'),
 dict(id='LIMITED_DONOR',speed=1,pipe=1,slots=100,graincap=5000,watercap=1500000,rights=.1,food_res=7,water_res=3,hydro='T_phase_and_melt_14d'),
 dict(id='ROAD_ONLY',speed=1,pipe=2.5,slots=400,graincap=16000,watercap=6000000,rights=.1,food_res=21,water_res=14,road=True,hydro='T_phase_and_melt_14d'),
 dict(id='COLD',speed=1,pipe=2.5,slots=100,graincap=16000,watercap=6000000,rights=.1,food_res=21,water_res=14,temp_delta=-4,hydro='T_phase_and_melt_14d'),
 dict(id='HEAT_DRY',speed=1,pipe=2.5,slots=100,graincap=16000,watercap=6000000,rights=.1,food_res=21,water_res=14,temp_delta=4,precip_factor=.5,hydro='T_phase_and_melt_14d'),
 dict(id='NO_RAIN',speed=1,pipe=2.5,slots=100,graincap=16000,watercap=6000000,rights=.1,food_res=21,water_res=14,precip_factor=0,hydro='T_phase_and_melt_14d'),
 dict(id='RESERVE_OUTAGE',speed=1,pipe=2.5,slots=100,graincap=16000,watercap=8000000,rights=.1,food_res=21,water_res=14,outage=True,hydro='T_phase_and_melt_14d'),
 dict(id='BASELINE_LITERAL',speed=1,pipe=2.5,slots=100,graincap=16000,watercap=6000000,rights=.1,food_res=21,water_res=14,hydro='W136_baseline'),
 dict(id='RAIN_ONLY',speed=1,pipe=2.5,slots=100,graincap=16000,watercap=6000000,rights=.1,food_res=21,water_res=14,rain_only=True,hydro='T_phase_and_melt_14d'),
 dict(id='PHYSICAL365',speed=1,pipe=2.5,slots=100,graincap=16000,watercap=6000000,rights=.1,food_res=21,water_res=14,physical365=True,hydro='T_phase_and_melt_91_25d'),
 dict(id='PHYSICAL365_RAIN',speed=1,pipe=2.5,slots=100,graincap=16000,watercap=6000000,rights=.1,food_res=21,water_res=14,physical365=True,rain_only=True,hydro='T_phase_and_melt_91_25d')]
# paired compressed and literal using the identical final hydro for a causal contrast:
sim[0]['hydro']='T_phase_and_melt_14d'
Y=6;N=56*Y;weights=np.array([.2,.25,.4,.15]);kc=np.array([.45,.8,1.15,.65]);thresholds=[.1,.35,.8,1.0]
daily=[]; events=[]; donors=[]; checks=[]
def ck(label,v):checks.append(dict(id=label,passed=bool(v)));assert v,label
oldmap={(x['country_id'],x['scenario'],x['season']):x for x in old}
newmap={(x['country_id'],x['scenario'],x['season']):x for x in new}
def source(cid,s,season):
 if new:
  a=newmap.get((cid,s['hydro'],season))
  if a is not None:return a,'W137:'+s['hydro']
 a=oldmap[(cid,'P_ET_bucket_joint',season)]
 return a,'W136:P_ET_bucket_joint fallback'
def proportional(req,cap):
 req=np.maximum(np.array(req,dtype=float),0)
 return req*min(1,cap/max(req.sum(),1e-30))
def emptycrop():return dict(active=False,cycle=0,sow=-1,age=0.,gdd=0.,potential=np.zeros(4),realized=np.zeros(4),heat=0.,heat_days=0.)
for s in sim:
 states=[dict(grain=0.,water=0.,soil=0.,crop=emptycrop()) for c in C]
 for d in range(N):
  i=(d%56)//14;sn=seasons[i];year=d//56+1;ci=int((d%365)//91.25) if s.get('physical365') else i;climsn=seasons[ci];climdays=91.25 if s.get('physical365') else 14;closed=s.get('outage',False) and 70<=d<84
  slots=np.full(5,0 if closed else s['slots'],dtype=int)
  grainpool=s['graincap']/14;waterpool=s['watercap']/14
  vals=[]
  for j,c in enumerate(C):
   st=states[j];crop=st['crop'];T=float(c['temperature'][ci])+s.get('temp_delta',0)
   rr,tag=source(c['id'],s,climsn)
   pmm=float(rr['land_P_m3'])/(c['land']*1000)/climdays*s.get('precip_factor',1)
   # rainfall is effective on plot; local runoff capture subtracts planted land area share to avoid double credit.
   capture=max(0,float(rr['generated_m3'])/climdays*s['rights']*(1-c['crop']/(c['land']*100)))
   # sow at beginning spring/autumn if idle and temperature permissive; crop persists across years until mature or timeout.
   sowed=False
   if not crop['active'] and (d%365 in (0,183) if s.get('physical365') else d%56 in (0,28)) and 5<=T<=30:
    seq=crop['cycle']+1;crop=emptycrop();crop.update(active=True,cycle=seq,sow=d);st['crop']=crop;sowed=True
   stage=int(np.searchsorted(thresholds,min(crop['gdd']/2430,.999999),side='right')) if crop['active'] else -1
   # bounded effective rainfall, root-zone capacity. Bare plot evaporates separately.
   soil0=st['soil'];pr=pmm*.65;dr=max(0,soil0+pr-80);soil=min(80,soil0+pr)
   demand=(550/135)*kc[stage]/.85*s['speed'] if stage>=0 else 1.0
   rain_et=min(soil,demand);soil-=rain_et
   irrigation=max(0,demand-rain_et)*c['crop']*10/.7 if stage>=0 and not s.get('rain_only') else 0
   wb=st['water'];wl=wb*.001;avail=wb-wl+capture
   hb=st['grain'];hl=hb*.0015
   vals.append(dict(c=c,st=st,crop=crop,T=T,tag=tag,pmm=pmm,soil0=soil0,pr=pr,dr=dr,soil=soil,demand=demand,rain_et=rain_et,irrig_req=irrigation,stage=stage,sowed=sowed,wb=wb,wl=wl,capture=capture,avail=avail,hb=hb,hl=hl,ext=0.,home=0.,irrig=0.,foodext=0.,harvest=0.,food_trucks=0,water_trucks=0,pre_gdd=crop['gdd'],pre_age=crop['age'],event=''))
  # finite allocation at daily priority household first, then crop, then reserve. No hidden donor, no shared double allocation.
  def water_stage(request,apply):
   nonlocal_dummy=0
   req=[]
   for j,v in enumerate(vals):
    need=max(0,request(v));local=min(need,v['avail']);v['avail']-=local;apply(v,local)
    pending=need-local
    cap=0 if closed else v['c']['water']*s['pipe']-v['ext']
    if s.get('road'):cap=min(cap,slots[j]*25-v['ext'])
    req.append(max(0,min(pending,cap)))
   remaining=max(0,waterpool-sum(v['ext'] for v in vals));allot=proportional(req,remaining)
   for j,v in enumerate(vals):
    v['ext']+=allot[j];apply(v,allot[j])
  water_stage(lambda v:v['c']['water'], lambda v,a:v.update(home=v['home']+a))
  water_stage(lambda v:v['irrig_req'],lambda v,a:v.update(irrig=v['irrig']+a))
  # replenishment of reserve uses local surplus first, then remaining external cap. No reserve demand on closed day.
  req=[]
  for j,v in enumerate(vals):
   cap=0 if closed else v['c']['water']*s['pipe']-v['ext']
   if s.get('road'):cap=min(cap,slots[j]*25-v['ext'])
   req.append(max(0,min(v['c']['water']*s['water_res']-v['avail'],cap)))
  allot=proportional(req,max(0,waterpool-sum(v['ext'] for v in vals)))
  for j,v in enumerate(vals):
   v['ext']+=allot[j];v['avail']+=allot[j]
   v['st']['water']=min(v['c']['water']*s['water_res'],v['avail']);v['spill']=v['avail']-v['st']['water']
   v['water_trucks']=math.ceil(max(0,v['ext']/25-1e-8)) if s.get('road') else 0
   assert v['water_trucks']<=slots[j]
   cp=v['crop'];stage=v['stage'];soil=v['soil']
   effective=v['irrig']*.7/(v['c']['crop']*10);et=v['rain_et']+effective
   if stage>=0:
    cp['potential'][stage]+=v['demand'];cp['realized'][stage]+=et
    cp['age']+=s['speed'];cp['gdd']+=max(0,min(v['T'],26))*s['speed']
    if stage in (1,2):cp['heat']+=max(0,v['T']-26)*s['speed'];cp['heat_days']+=s['speed']
    if (cp['gdd']>=2430 and cp['age']>=120) or cp['age']>=200:
     mature=cp['gdd']>=2430 and cp['age']>=120
     ratios=np.divide(cp['realized'],cp['potential'],out=np.zeros(4),where=cp['potential']>0)
     # FAO stage-sensitive stress concept; coefficients are explicitly experimental.
     water_factor=float(np.clip(1-1.15*np.dot(weights,1-np.clip(ratios,0,1)),0,1))
     heat_factor=float(np.clip(1-.04*cp['heat']/max(cp['heat_days'],1),0,1))
     v['harvest']=v['c']['crop']*4.229*.85*water_factor*heat_factor if mature else 0
     v['event']='harvest' if mature else 'crop_timeout'
     events.append(dict(country_id=v['c']['id'],scenario=s['id'],cycle=cp['cycle'],sow_day=cp['sow']+1,end_day=d+1,sow_year=cp['sow']//56+1,harvest_year=year,calendar_days=d-cp['sow']+1,physical_age_days=cp['age'],gdd=cp['gdd'],potential_ET_mm=cp['potential'].sum(),actual_ET_mm=cp['realized'].sum(),stage_water_ratios=';'.join(f'{x:.6f}' for x in ratios),water_factor=water_factor,heat_factor=heat_factor,cereal_harvest_t=v['harvest'],event=v['event'],actual_yield=None))
     cp['active']=False
   v['st']['soil']=soil;v['effective_irrig_mm']=effective;v['actual_et_mm']=et
  # allocate grain imports after water vehicle counts; food stock capped explicitly and overflows recorded.
  request=[]
  for j,v in enumerate(vals):
   available=v['hb']-v['hl']+v['harvest']
   maxtrip=(slots[j]-v['water_trucks'])*25
   request.append(max(0,min(v['c']['food']*(1+s['food_res'])-available,maxtrip)))
  allot=proportional(request,grainpool)
  for j,v in enumerate(vals):
   v['foodext']=allot[j];v['food_trucks']=math.ceil(max(0,allot[j]/25-1e-8))
   assert v['food_trucks']+v['water_trucks']<=slots[j]
   ava=v['hb']-v['hl']+v['harvest']+allot[j];eat=min(v['c']['food'],ava);left=ava-eat
   v['st']['grain']=min(left,v['c']['food']*s['food_res']);discard=left-v['st']['grain']
   er1=v['wb']-v['wl']+v['capture']+v['ext']-v['home']-v['irrig']-v['spill']-v['st']['water']
   er2=v['hb']-v['hl']+v['harvest']+allot[j]-eat-discard-v['st']['grain']
   er3=v['soil0']+v['pr']+v['effective_irrig_mm']-v['actual_et_mm']-v['dr']-v['st']['soil']
   assert abs(er1)<1e-6 and abs(er2)<1e-7 and abs(er3)<1e-7,(s['id'],d,j,er1,er2,er3)
   assert min(v['st']['soil'],v['st']['grain'],v['st']['water'])>=-1e-9
   cp=v['crop'];c=v['c']
   daily.append(dict(country_id=c['id'],scenario=s['id'],day=d+1,world_year=year,season=sn,climate_season=climsn,climate_season_days=climdays,hydro_source=v['tag'],plot_area_ha=c['crop'],temperature_C=v['T'],crop_cycle=cp['cycle'],sowed=v['sowed'],crop_active_end=cp['active'],crop_event=v['event'],stage=v['stage'],age_start=v['pre_age'],age_end=cp['age'],gdd_start=v['pre_gdd'],gdd_end=cp['gdd'],soil_start_mm=v['soil0'],rain_effective_mm=v['pr'],irrigation_effective_mm=v['effective_irrig_mm'],ET_demand_mm=v['demand'],actual_ET_mm=v['actual_et_mm'],soil_drain_mm=v['dr'],soil_end_mm=v['st']['soil'],grain_start_t=v['hb'],grain_loss_t=v['hl'],cereal_demand_t=c['food'],cereal_harvest_t=v['harvest'],cereal_import_t=allot[j],cereal_consumed_t=eat,cereal_unmet_t=c['food']-eat,grain_discard_t=discard,grain_end_t=v['st']['grain'],water_start_m3=v['wb'],water_stock_loss_m3=v['wl'],local_capture_m3=v['capture'],external_water_m3=v['ext'],gross_household_water_demand_m3=c['water'],gross_household_water_served_m3=v['home'],life_net_water_unmet_m3=(c['water']-v['home'])*.75,irrigation_gross_m3=v['irrig'],water_spill_m3=v['spill'],water_end_m3=v['st']['water'],food_trucks=v['food_trucks'],water_trucks=v['water_trucks'],route_slots=slots[j],actual_capacity=None))
  F=sum(v['foodext'] for v in vals);H=sum(v['ext'] for v in vals)
  ck(s['id']+' daily donor '+str(d+1),F<=grainpool+1e-7 and H<=waterpool+1e-6)
  donors.append(dict(scenario=s['id'],day=d+1,cereal_cap_t=grainpool,cereal_used_t=F,water_cap_m3=waterpool,water_used_m3=H,actual_donor=None))
 print(s['id'],'events',sum(x['scenario']==s['id'] for x in events),flush=True)
# aggregate exact daily ledgers, carry across years as explicit state
seasonrows=[];yearrows=[]
fields=['cereal_demand_t','cereal_harvest_t','cereal_import_t','cereal_unmet_t','grain_loss_t','grain_discard_t','gross_household_water_demand_m3','life_net_water_unmet_m3','external_water_m3','local_capture_m3','irrigation_gross_m3','water_stock_loss_m3','water_spill_m3','food_trucks','water_trucks','route_slots']
for s in sim:
 for c in C:
  r=[x for x in daily if x['scenario']==s['id'] and x['country_id']==c['id']]
  for j in range(1,len(r)):
   ck(s['id']+c['id']+' continuity '+str(j),abs(r[j]['grain_start_t']-r[j-1]['grain_end_t'])<1e-6 and abs(r[j]['water_start_m3']-r[j-1]['water_end_m3'])<1e-5 and abs(r[j]['soil_start_mm']-r[j-1]['soil_end_mm'])<1e-8)
  for j in range(1,len(r)):
   if r[j-1]['crop_active_end']:
    ck(s['id']+c['id']+' crop active continuity '+str(j),abs(r[j]['age_start']-r[j-1]['age_end'])<1e-8 and abs(r[j]['gdd_start']-r[j-1]['gdd_end'])<1e-8 and r[j]['crop_cycle']==r[j-1]['crop_cycle'] and not r[j]['sowed'])
  for year in range(1,Y+1):
   for group,sn in [(r[(year-1)*56:year*56],'YEAR')]+[(r[(year-1)*56+i*14:(year-1)*56+(i+1)*14],ss) for i,ss in enumerate(seasons)]:
    row=dict(country_id=c['id'],scenario=s['id'],world_year=year,season=sn,day_count=len(group),hydro_source=group[0]['hydro_source'],**{k:sum(x[k] for x in group) for k in fields},cereal_stock_start_t=group[0]['grain_start_t'],cereal_stock_end_t=group[-1]['grain_end_t'],water_stock_start_m3=group[0]['water_start_m3'],water_stock_end_m3=group[-1]['water_end_m3'],crop_active_end=group[-1]['crop_active_end'],crop_age_end=group[-1]['age_end'],actual_capacity=None)
    (yearrows if sn=='YEAR' else seasonrows).append(row)
ck('no literal first-year harvest',all(x['cereal_harvest_t']<1e-8 for x in yearrows if x['scenario']=='LITERAL_135' and x['world_year']==1))
ck('physical365 season mapping differs',any(x['scenario']=='PHYSICAL365' and x['season']!=x['climate_season'] for x in daily))
ck('literal crop later matures',any(x['scenario']=='LITERAL_135' and x['harvest_year']>1 and x['cereal_harvest_t']>0 for x in events))
ck('literal cycle carries over world years',any(x['scenario']=='LITERAL_135' and x['sow_year']<x['harvest_year'] for x in events))
ck('maturity requires physical age and GDD',all(x['physical_age_days']>=120 and x['gdd']>=2430 for x in events if x['event']=='harvest'))
ck('physical rain-only harvest lower than irrigated',sum(x['cereal_harvest_t'] for x in events if x['scenario']=='PHYSICAL365_RAIN')<sum(x['cereal_harvest_t'] for x in events if x['scenario']=='PHYSICAL365'))
ck('shared limited donor exposes shortages',sum(x['cereal_unmet_t'] for x in daily if x['scenario']=='LIMITED_DONOR')>0)
put('thermal-input.csv',thermal);put('daily.csv',daily);put('harvest-events.csv',events);put('shared-donors.csv',donors);put('seasonal.csv',seasonrows);put('annual.csv',yearrows)
(P/'assumptions.json').write_text(json.dumps(dict(world_days=56,world_years=Y,physical_wheat_days=[120,150],GDD_threshold=2430,GDD_base=0,GDD_upper=26,minimum_maturity_age=120,max_age=200,root_water_capacity_mm=80,effective_rain=.65,crop_ET_reference_mm=550,stage_thresholds=thresholds,stage_stress_weights=weights.tolist(),Kc_hypothesis=kc.tolist(),application_efficiency=.7,grain_recovery=.85,cereal_kg_per_person_day=.4,grain_daily_loss=.0015,water_daily_loss=.001,initial_stock=0,terminal_stock='carried, not forcibly spent',nominal_payload_t_or_m3=25,allocation='sequential daily household->crop->reserve; proportional within tier; no global optimum',scenarios=sim),indent=2))
(P/'validation.json').write_text(json.dumps(dict(checks_count=len(checks),passed=sum(v['passed'] for v in checks),daily_rows=len(daily),season_rows=len(seasonrows),harvest_events=len(events),world_population=500000000,owned_cells=4043,excluded_detached=697,hydro137_used=bool(new),checks=checks),indent=2))
files=['w136-food/integrity-sha256.txt','w136-hydro/country-seasonal-calibration.csv','w132-country/country-177-water-demand-and-conditions.csv','w132-country/new-five-cell-policy.csv.gz','w134-food/country-scenario-summary.csv','w131-country/source/climate.npz','w137-food/primary-sources.csv']
if new:files.append(str(newpath.relative_to(W)))
(P/'source-manifest.json').write_text(json.dumps([dict(path=f,sha256=sha(W/f)) for f in files],indent=2))

for name in ('daily.csv','validation.json'):
 with (P/name).open('rb') as inp, (P/(name+'.gz')).open('wb') as out:
  with gzip.GzipFile(filename='',mode='wb',fileobj=out,mtime=0) as gz:gz.write(inp.read())
