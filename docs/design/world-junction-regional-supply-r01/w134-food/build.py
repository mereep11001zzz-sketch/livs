"""W134 conditional LP. No actual production/yield/supply/rights claims."""
import csv,gzip,json,math,hashlib,subprocess
from pathlib import Path
import numpy as np
from scipy.optimize import linprog
P=Path(__file__).resolve().parent; W=P.parent
BASE='45781b1303f221d1689632aa636aaeecbb51374d'
src={
'cells':('world-reference-production-evidence-r01','w132-country/new-five-cell-policy.csv.gz'),
'people':('world-reference-production-evidence-r01','w132-country/country-177-water-demand-and-conditions.csv'),
'housing':('world-local-mesh-and-supply-evidence-r01','w133-transport/housing-land-sensitivity.csv'),
'route':('world-local-mesh-and-supply-evidence-r01','w133-transport/corridor-screen.csv'),
'water':('world-local-mesh-and-supply-evidence-r01','w133-water/seasonal-requirement-bounds.csv'),
'transport_validation':('world-local-mesh-and-supply-evidence-r01','w133-transport/results.json')}
paths={k:W/v[1] for k,v in src.items()}
def read(p):return list(csv.DictReader(gzip.open(p,'rt') if p.suffix=='.gz' else p.open()))
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
manifest=[]
for k,(folder,f) in src.items():
 rpath='docs/design/'+folder+'/'+f
 blob=subprocess.check_output(['git','-C',str(W/'livs-geo-cache'),'rev-parse',BASE+':'+rpath],text=True).strip()
 local=subprocess.check_output(['git','hash-object',str(paths[k])],text=True).strip();assert blob==local
 manifest.append(dict(key=k,commit=BASE,path=rpath,git_blob=blob,sha256=digest(paths[k])))
(P/'source-manifest.json').write_text(json.dumps(manifest,indent=2))
newhydro=W/'w134-hydro/country-seasonal-water.csv'
if newhydro.exists():
 manifest.append(dict(key='hydro134',path='w134-hydro/country-seasonal-water.csv',sha256=digest(newhydro),scope='W109 L rerouted Hstrict candidate'))
 newwater=read(newhydro)
 (P/'source-manifest.json').write_text(json.dumps(manifest,indent=2))
else:newwater=[]
pop=read(paths['people']); cells=[x for x in read(paths['cells']) if x['scenario']=='BASE']
housing=read(paths['housing']); routes=read(paths['route']); water=read(paths['water'])
countries=['P143','P144','P145','P146','P147']
assert len(pop)==177 and sum(int(x['migration_candidate_total']) for x in pop)==500_000_000
assert len(cells)==len({x['cell_id'] for x in cells})==4043
tv=json.loads(paths['transport_validation'].read_text());assert tv['detached_excluded']==697
# Same economic assumptions, no physical calibration. Every scenario is a separate counterfactual.
scenarios=[
 dict(id='S0_RAIN70',rain=.042,irrig=0,water_per_meal=0,capture=.1,external_water_share=0,food_import_share=.7,slots_day=150,days_storage_food=3,days_storage_water=3,disrupt=False),
 dict(id='S1_IRRIG70',rain=.042,irrig=.084,water_per_meal=.50,capture=.1,external_water_share=.5,food_import_share=.7,slots_day=150,days_storage_food=3,days_storage_water=3,disrupt=False),
 dict(id='S2_IRRIG_FULL',rain=.042,irrig=.084,water_per_meal=.50,capture=.1,external_water_share=2,food_import_share=1,slots_day=400,days_storage_food=7,days_storage_water=7,disrupt=False),
 dict(id='S3_DISRUPT',rain=.042,irrig=.084,water_per_meal=.50,capture=.1,external_water_share=2,food_import_share=1,slots_day=400,days_storage_food=7,days_storage_water=7,disrupt=True),
 dict(id='S4_HIGH_WATER_CROP',rain=.021,irrig=.042,water_per_meal=2,capture=.1,external_water_share=.5,food_import_share=.7,slots_day=150,days_storage_food=3,days_storage_water=3,disrupt=False),
 dict(id='S5_ROAD_ONLY',rain=.042,irrig=.084,water_per_meal=.50,capture=.1,external_water_share=2,food_import_share=1,slots_day=400,days_storage_food=7,days_storage_water=7,disrupt=False,road_water=True)]
(P/'assumptions.json').write_text(json.dumps({'scope':'nominal LP not actual farm, supply, storage, routes or nutrition','land_fractions':{'housing':.15,'food':.45,'industry':.1,'protected':.3},'compact_m2_per_person':[60,180],'season_days':14,'water_loss_fraction':.25,'food_equiv_per_slot':5000,'road_water_m3_per_slot':25,'external_water_source':'separate hypothetical delivery infrastructure except S5 shared road trucks; no verified source/right/capacity','initial_storage':0,'food_storage_loss':0,'water_storage_loss':0,'scenario':scenarios},indent=2))
summary=[]; detail=[]; checks=[]
def ck(label,v): checks.append({'id':label,'pass':bool(v)});assert v,label
for cid in countries:
 pp=next(x for x in pop if x['country_id']==cid)
 cs=[x for x in cells if x['country_id']==cid]; e=[x for x in cs if x['eligible6']=='1']
 ck(cid+' assigned namespace',all(int(x['stable_grid_index'])==175+countries.index(cid) for x in cs))
 warm=[x for x in e if x['climate_warm_supported']=='1']; rain=[x for x in e if x['food_screen']=='1']
 A=lambda count:count*4*math.pi*1250**2/4500000 # km2
 food_area=A(len(e))*.45; warm_area=A(len(warm))*.45; rain_area=A(len(rain))*.45
 h=next(x for x in housing if x['country_id']==cid and x['domain']=='all' and x['mode']=='compact' and float(x['housing_fraction'])==.15)
 n=int(pp['migration_candidate_total']);urban=int(pp['migration_candidate_urban']);rural=int(pp['migration_candidate_rural'])
 ck(cid+' fixed demand',n==urban+rural and n==int(h['urban_placed'])+int(h['rural_placed'])+int(h['unplaced']))
 # external delivery hub route geometrically reachable, not foreign permission/capacity
 rr=[x for x in routes if x['country_id']==cid and x['threshold_pct']=='6' and x['status']=='geometry_corridor_only']
 # require at least one corridor; graph not actual transport. LP aggregate not allocation to all disconnected components.
 route_ok=bool(rr)
 wr=sorted([x for x in water if x['country_id']==cid and x['time_mapping']=='HYPOTHETICAL_14_WORLD_DAYS'],key=lambda x:int(x['season']))
 assert len(wr)==4
 if newwater:
  nr=sorted([x for x in newwater if x['country_id']==cid],key=lambda x:['N_spring','N_summer','N_autumn','N_winter'].index(x['season']))
  assert len(nr)==4
  local_generation=[float(x['generated_m3']) for x in nr]
 else:local_generation=[float(x['W109_C_runoff_potential_m3']) for x in wr]
 # scale quantities 1000 meals-equivalent and 1000m3; areas in km2
 D=n*3*14/1000
 G=float(pp['water_gross_required_L_day_loss25'])/1e6*14
 for s in scenarios:
  # seasonal vector rain meals, irrig meals, external food, food stock, food unmet,
  # local water, external water, water stock, gross life-water unmet
  k=9;N=4*k; bounds=[];eq=[];rhs=[];ineq=[];irhs=[]
  for t in range(4):
   drought=.5 if s['disrupt'] and t==1 else 1
   route_open=route_ok and not(s['disrupt'] and t==1)
   local=local_generation[t]/1000*s['capture']*drought
   # old forcing L when present; modeled generation, not intake; latest climate unverified.
   imax=min(D*s['food_import_share'],s['slots_day']*14*5) if route_open else 0
   ext=G*s['external_water_share'] if route_open else 0
   bounds += [(0,rain_area*s['rain']*1000*drought),(0,warm_area*s['irrig']*1000*drought),(0,imax),(0,D/14*s['days_storage_food']),(0,D),(0,local),(0,ext),(0,G/14*s['days_storage_water']),(0,G)]
   row=np.zeros(N);row[t*k:t*k+5]=[1,1,1,-1,1]
   if t:row[(t-1)*k+3]=1
   eq.append(row);rhs.append(D)
   row=np.zeros(N);row[t*k+5:t*k+9]=[1,1,-1,1];row[t*k+1]=-s['water_per_meal'] # m3 per meal-equivalent
   if t:row[(t-1)*k+7]=1
   eq.append(row);rhs.append(G)
   row=np.zeros(N);row[t*k]=1/(s['rain']*1000*drought)
   if s['irrig']>0:row[t*k+1]=1/(s['irrig']*1000*drought)
   ineq.append(row);irhs.append(warm_area)
   if s.get('road_water'):
    row=np.zeros(N);row[t*k+2]=1000/5000;row[t*k+6]=1000/25
    ineq.append(row);irhs.append(s['slots_day']*14 if route_open else 0) # all rain cells subset warm, no double cultivation
  # no pre-filled reserves, final stock zero (end of finite trial); 2 stages protect life water
  bounds[3*k+3]=(0,0);bounds[3*k+7]=(0,0)
  obj=np.zeros(N);obj[8::k]=1
  a=linprog(obj,A_ub=ineq,b_ub=irhs,A_eq=eq,b_eq=rhs,bounds=bounds,method='highs');assert a.success
  minwater=float(a.fun);ineq.append(obj.copy());irhs.append(minwater+1e-5)
  obj=np.zeros(N);obj[4::k]=1
  b=linprog(obj,A_ub=ineq,b_ub=irhs,A_eq=eq,b_eq=rhs,bounds=bounds,method='highs');assert b.success
  minfood=float(b.fun);ineq.append(obj.copy());irhs.append(minfood+1e-5)
  obj=np.zeros(N);obj[2::k]=1;obj[6::k]=1;obj[1::k]=.001;obj[5::k]=.00001
  c=linprog(obj,A_ub=ineq,b_ub=irhs,A_eq=eq,b_eq=rhs,bounds=bounds,method='highs');assert c.success,(cid,s["id"],c.message)
  x=c.x.reshape(4,k);eps=1e-4
  ck(cid+s['id']+' balance',np.max(abs(np.array(eq)@c.x-np.array(rhs)))<eps)
  ck(cid+s['id']+' exclusive crop land',np.max(np.array(ineq)@c.x-np.array(irhs))<eps)
  ck(cid+s['id']+' no invented storage',abs(x[-1,3])+abs(x[-1,7])<eps)
  ck(cid+s['id']+' nonnegative variables',x.min()>=-eps)
  if s['disrupt']:ck(cid+s['id']+' road closure',abs(x[1,2])+abs(x[1,6])<eps)
  for t,v in enumerate(x):
   drought=.5 if s['disrupt'] and t==1 else 1
   area_r=v[0]/(s['rain']*1000*drought);area_i=v[1]/(s['irrig']*1000*drought) if s['irrig'] else 0
   detail.append(dict(country_id=cid,scenario=s['id'],season=t+1,rain_area_km2=area_r,irrigated_area_km2=area_i,rain_food_equiv=v[0]*1000,irrigated_food_equiv=v[1]*1000,external_food_equiv=v[2]*1000,food_stock_equiv=v[3]*1000,food_unmet_equiv=v[4]*1000,local_gross_water_m3=v[5]*1000,external_gross_water_m3=v[6]*1000,water_stock_m3=v[7]*1000,life_net_water_unmet_m3=v[8]*1000*.75,irrigation_gross_water_m3=v[1]*s['water_per_meal']*1000,route_slots_equiv=math.ceil(max(0,v[2]*1000/5000)-1e-9),actual_capacity=None))
  sm=x.sum(axis=0)
  summary.append(dict(country_id=cid,scenario=s['id'],population=n,urban=urban,rural=rural,housing_unplaced=int(h['unplaced']),owned_cells=len(cs),eligible_cells=len(e),eligible_warm_cells=len(warm),rain_screen_cells=len(rain),food_reserved_km2=food_area,warm_food_reserved_km2=warm_area,rain_food_reserved_km2=rain_area,route_components=len(rr),food_demand_equiv=D*4000,food_unmet_equiv=sm[4]*1000,life_net_water_unmet_m3=sm[8]*1000*.75,irrigation_gross_water_m3=sm[1]*s['water_per_meal']*1000,food_external_equiv=sm[2]*1000,external_gross_water_m3=sm[6]*1000,local_gross_water_m3=sm[5]*1000,actual_supply=None,actual_yield=None,adopted=False))
ck('P147 rain food screen remains zero',next(z for z in summary if z['country_id']=='P147')['rain_screen_cells']==0)
ck('P147 rain case not feasible',next(z for z in summary if z['country_id']=='P147' and z['scenario']=='S0_RAIN70')['food_unmet_equiv']>1)
ck('all actual capacities null',all(z['actual_supply'] is None and z['actual_yield'] is None for z in summary))
for rows,name in [(summary,'country-scenario-summary.csv'),(detail,'seasonal-balance.csv')]:
 with (P/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
(P/'validation.json').write_text(json.dumps(dict(scope='conditional optimization only',hydro_input='W109 L rerouted Hstrict' if newwater else 'W109 C old comparison',checks=checks,passed=sum(v['pass'] for v in checks),owned_cells=4043,excluded_detached=697,population=500000000,scenarios=len(summary),seasons=len(detail)),indent=2))
for z in summary:
 if z['country_id']=='P147':print(z['scenario'],round(z['food_unmet_equiv']),round(z['life_net_water_unmet_m3']))
