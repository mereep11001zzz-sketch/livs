"""W135: seasonal cereal-only conditional capacity model, not actual production or complete diet."""
import csv,json,hashlib,math
from pathlib import Path
import numpy as np
from scipy.optimize import linprog
P=Path(__file__).resolve().parent; W=P.parent
def rows(p):return list(csv.DictReader(p.open()))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def savecsv(name,r):
 with (P/name).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(r[0]));w.writeheader();w.writerows(r)
pop=rows(W/'w132-country/country-177-water-demand-and-conditions.csv')
base=rows(W/'w134-food/country-scenario-summary.csv')
hydro=rows(W/'w134-hydro/country-seasonal-water.csv')
newhydro=rows(W/'w135-hydro/country-seasonal-water-sensitivity.csv')
for line in (W/'w134-food/integrity-sha256.txt').read_text().splitlines():
 checksum,name=line.split(None,1);assert sha(W/'w134-food'/name.strip())==checksum
assert len(pop)==177 and sum(int(r['migration_candidate_total']) for r in pop)==500_000_000
origin={'P143':('Oman',27672,2024),'P144':('United Arab Emirates',22474,2024),'P145':('Kuwait',14196,2024),'P146':('Qatar',14977,2024),'P147':('West Bank and Gaza',2465,2023)}
season=['N_spring','N_summer','N_autumn','N_winter']
# Game design hypotheses, not Earth country data transfer. One cycle, winter harvest, 10/30/40/20% demand split.
# Raw harvested crop proxy; 0.85 recovery permits crop seed/processing losses as assumed aggregate.
# all water gross before assumed 25% distribution loss; irrigation application 70%, separately.
# hypothesis alternative water service is independently capacity-limited, grants no rights; basic no-rights case zeros it.
scenarios=[
 dict(id='A_NO_RIGHTS',rights=0,pipe=0,truck=12,slots=40,import_share=.0,store=7,water_store=3,ry=2.465,iy=4.229,et=550,climate='BASE'),
 dict(id='B_LIMITED',rights=.1,pipe=.5,truck=12,slots=40,import_share=.7,store=7,water_store=3,ry=2.465,iy=4.229,et=550,climate='BASE'),
 dict(id='C_SEPARATE',rights=.1,pipe=1.5,truck=25,slots=100,import_share=1,store=21,water_store=14,ry=2.465,iy=4.229,et=550,climate='BASE'),
 dict(id='D_DRY_OUTAGE',rights=.1,pipe=1.5,truck=25,slots=100,import_share=1,store=21,water_store=14,ry=2.465,iy=4.229,et=650,climate='SEASON_DRY',outage=1),
 dict(id='E_ROAD_SHARED',rights=.1,pipe=1.5,truck=25,slots=400,import_share=1,store=21,water_store=14,ry=2.465,iy=4.229,et=550,climate='BASE',road=True),
 dict(id='F_LOWYIELD',rights=.1,pipe=1.5,truck=25,slots=100,import_share=1,store=21,water_store=14,ry=1.5,iy=2.465,et=650,climate='LOW50'),
 dict(id='G_HIGHYIELD',rights=.1,pipe=1.5,truck=25,slots=100,import_share=1,store=21,water_store=14,ry=4.229,iy=8.414,et=450,climate='HIGH25'),
 dict(id='H_RESERVE',rights=.1,pipe=2.5,truck=25,slots=100,import_share=2.1,store=21,water_store=14,ry=2.465,iy=4.229,et=650,climate='SEASON_DRY',outage=1),
 dict(id='I_UPSTREAM',rights=.1,pipe=2.5,truck=25,slots=100,import_share=2.1,store=21,water_store=14,ry=2.465,iy=4.229,et=650,climate='UPSTREAM_DRY',outage=1),
 dict(id='J_LOCAL25',rights=.1,pipe=4,truck=25,slots=100,import_share=1,store=21,water_store=14,ry=2.465,iy=4.229,et=550,climate='BASE',domestic_share=.25)]
# national cereal yield figures are contextual only (world 4229 from WDI source); explicit higher/lower field scenarios.
(P/'assumptions.json').write_text(json.dumps(dict(scope='conditional cereal only',season_days=14,cereal_kg_person_day=.4,harvest_cycle=1,harvest_season=4,processed_recovery=.85,irrigation_efficiency=.7,water_fraction=[.1,.3,.4,.2],food_stock_loss_each_season=.02,water_stock_loss_each_season=.01,initial_stock=0,final_stock=0,irrigation_effective_rain_mm=0,land_fraction=.45,external_sources='hypothetical per-destination right and capacity; not donor surplus proved',scenarios=scenarios),indent=2))
checks=[]; det=[]; summ=[]; cal=[]
def ck(k,v):
 checks.append(dict(id=k,pass_=bool(v)));assert v,k
for cid,(name,actual_yield,year) in origin.items():
 b=next(x for x in base if x['country_id']==cid); p=next(x for x in pop if x['country_id']==cid)
 n=int(p['migration_candidate_total']); assert n==int(b['population']) and int(b['housing_unplaced'])==0
 hw=[next(x for x in hydro if x['country_id']==cid and x['season']==s) for s in season]
 runoff=np.array([float(r['generated_m3']) for r in hw])
 area=float(b['warm_food_reserved_km2'])*100; rain_area=float(b['rain_food_reserved_km2'])*100
 D=n*.4*14/1000; G=float(p['water_gross_required_L_day_loss25'])*14/1e6 # t of cereal, 1000m3
 cal.append(dict(country_id=cid,real_model=name,real_cereal_yield_kg_ha=actual_yield,year=year,game_net_L_person_day=float(p['water_net_required_L_day'])/n,game_cereal_t_demand56d=4*D,game_warm_food_ha=area,game_rain_screen_ha=rain_area,actual_production=None))
 for s in scenarios:
  # x[0:2]=crop ha (divided by1000), then season cereal import, cereal stock, cereal shortage, captured water, ext water, water stock, gross life water shortage
  k=7; N=2+4*k; bounds=[(0,rain_area/1000),(0,area/1000)];eq=[];rhs=[];ub=[];ur=[]
  F=np.array([1.,1.]); a=np.zeros(N);a[:2]=F;ub.append(a);ur.append(area/1000)
  climate={'BASE':'L_recovered_baseline','LOW50':'all_seasons_dry_50','HIGH25':'all_seasons_wet_125','SEASON_DRY':'P145_P147_local_summer_autumn_dry50','UPSTREAM_DRY':'P145_P147_upstream_summer_autumn_dry50'}[s['climate']]
  water=np.array([float(next(r for r in newhydro if r['country_id']==cid and r['scenario']==climate and r['season']==t)['generated_m3']) for t in season])
  if s.get('domestic_share'):
   a=np.zeros(N);a[:2]=-np.array([s['ry'],s['iy']])*1000*.85
   ub.append(a);ur.append(-D*4*s['domestic_share'])
  for t in range(4):
   j=2+t*k; closed=s.get('outage',-1)==t
   route=int(b['route_components'])>0 and not closed
   imp=min(D*s['import_share'],s['slots']*14*s['truck']) if route else 0
   ext=G*s['pipe'] if route else 0
   bounds.extend([(0,imp),(0,D*s['store']/14),(0,D),(0,water[t]*s['rights']/1000),(0,ext),(0,G*s['water_store']/14),(0,G)])
   a=np.zeros(N);a[j:j+3]=[1,-1,1]
   if t:a[j-k+1]=.98
   if t==3:a[:2]=np.array([s['ry'],s['iy']])*1000*.85
   eq.append(a);rhs.append(D)
   a=np.zeros(N);a[j+3:j+7]=[1,1,-1,1]
   if t:a[j-k+5]=.99
   # water per ha 10*ET mm /0.7; area 1000ha units converts automatically to 1000m3.
   a[1]=-s['et']*10/.7*[.1,.3,.4,.2][t]
   eq.append(a);rhs.append(G)
   if s.get('road'):
    a=np.zeros(N);a[j]=1/s['truck'];a[j+4]=1000/25;ub.append(a);ur.append(s['slots']*14 if route else 0)
  bounds[-6]=(0,0);bounds[-2]=(0,0)
  def solve(key):
   obj=np.zeros(N);obj[key]=1
   v=linprog(obj,A_ub=ub,b_ub=ur,A_eq=eq,b_eq=rhs,bounds=bounds,method='highs')
   assert v.success,(cid,s['id'],v.message)
   ub.append(obj);ur.append(v.fun+1e-5)
   return v
  solve(np.arange(8,N,k)); solve(np.arange(4,N,k))
  o=np.zeros(N);o[np.arange(2,N,k)]=.001;o[np.arange(6,N,k)]=1;o[np.arange(5,N,k)]=.01;o[:2]=.000001
  res=linprog(o,A_ub=ub,b_ub=ur,A_eq=eq,b_eq=rhs,bounds=bounds,method='highs');assert res.success,(cid,s['id'],res.message)
  x=res.x;z=x[2:].reshape(4,k)
  ck(cid+s['id']+'_balances',max(abs(np.array(eq)@x-rhs))<1e-4)
  ck(cid+s['id']+'_constraints',max(np.array(ub)@x-ur)<1e-4)
  ck(cid+s['id']+'_terminal_no_hidden_stock',abs(z[-1,1])+abs(z[-1,5])<1e-5)
  ck(cid+s['id']+'_bounds',all((lo-1e-5<=v<=hi+1e-5) for v,(lo,hi) in zip(x,bounds)))
  if s.get('outage') is not None: ck(cid+s['id']+'_outage',abs(z[s['outage'],0])+abs(z[s['outage'],4])<1e-6)
  h=(x[0]*s['ry']+x[1]*s['iy'])*1000*.85
  for t,v in enumerate(z):
   det.append(dict(country_id=cid,scenario=s['id'],season=season[t],days=14,cereal_demand_t=D,harvest_t=h if t==3 else 0,cereal_import_t=v[0],cereal_storage_t=v[1],cereal_unmet_t=v[2],gross_life_water_demand_m3=G*1000,local_gross_water_m3=v[3]*1000,external_gross_water_m3=v[4]*1000,water_storage_m3=v[5]*1000,life_net_water_unmet_m3=v[6]*1000*.75,irrigation_gross_water_m3=x[1]*s['et']*10/.7*[.1,.3,.4,.2][t]*1000,food_payload_vehicles=math.ceil(max(0,v[0]/s['truck']-1e-9)),water_vehicles_if_trucked=math.ceil(max(0,v[4]*1000/25-1e-9)),hypothetical_water_generation_m3=water[t],actual_capacity=None))
  sm=z.sum(0)
  summ.append(dict(country_id=cid,scenario=s['id'],population=n,housing_unplaced=0,rain_crop_ha=x[0]*1000,irrigated_crop_ha=x[1]*1000,harvest_net_cereal_t=h,cereal_demand_t=D*4,cereal_unmet_t=sm[2],cereal_import_t=sm[0],net_water_unmet_m3=sm[6]*750,gross_external_water_m3=sm[4]*1000,gross_irrigation_m3=x[1]*s['et']*10/.7*1000,peak_grain_stock_t=max(z[:,1]),grain_storage_floor_proxy_m2=max(z[:,1])*.48,peak_water_storage_m3=max(z[:,5])*1000,actual_food_capacity=None,actual_water_capacity=None,rights_verified=False,adopted=False))
savecsv('calibration.csv',cal);savecsv('seasonal.csv',det);savecsv('summary.csv',summ)
ck('five owners 4043',sum(int(next(x for x in base if x['country_id']==cid)['owned_cells']) for cid in origin)==4043)
ck('P147 no rain farm',all(x['rain_crop_ha']<1e-6 for x in summ if x['country_id']=='P147'))
ck('P147 separate scenario conditional closure',next(x for x in summ if x['country_id']=='P147' and x['scenario']=='C_SEPARATE')['cereal_unmet_t']<.001)
ck('P147 outage must fail',next(x for x in summ if x['country_id']=='P147' and x['scenario']=='D_DRY_OUTAGE')['cereal_unmet_t']>1000)
ck('P147 reserve closure',next(x for x in summ if x['country_id']=='P147' and x['scenario']=='H_RESERVE')['cereal_unmet_t']<.001)
ck('actual capacities never claimed',all(x['actual_food_capacity'] is None and x['actual_water_capacity'] is None and not x['rights_verified'] for x in summ))
(P/'validation.json').write_text(json.dumps(dict(passed=len(checks),checks=checks,cases=len(summ),season_rows=len(det),world_population=500000000,detached_excluded=697),indent=2))
manifest=[]
for f in ['w132-country/country-177-water-demand-and-conditions.csv','w134-food/country-scenario-summary.csv','w134-hydro/country-seasonal-water.csv','w135-hydro/country-seasonal-water-sensitivity.csv','w135-food/source-references.csv']:
 manifest.append(dict(path=f,sha256=sha(W/f)))
(P/'source-manifest.json').write_text(json.dumps(manifest,indent=2))
for x in summ:
 if x['country_id']=='P147':print(x['scenario'],round(x['cereal_unmet_t'],2),round(x['net_water_unmet_m3']),round(x['cereal_import_t'],2))
