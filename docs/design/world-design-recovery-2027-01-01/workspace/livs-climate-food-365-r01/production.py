from pathlib import Path
import numpy as np,csv,json,math,collections as C
P=Path(__file__).resolve().parent;B=P.parent
def read(p):return list(csv.DictReader(p.open(encoding='utf-8-sig'),delimiter='\t'))
def wr(n,rs):
 with (P/n).open('w',encoding='utf8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rs[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rs)
S=json.loads((B/'livs-production-logistics-r01/physical-profiles.json').read_text());food=S['food'];K=list(food);cases=['NORMAL','DRY_HOT','WET_COOL']
annual={r['country_id']:r for r in read(B/'livs-economy-r01/177-country-economy-candidates.tsv')};codes=sorted(annual)
farm={r['country_id']:r for r in read(B/'livs-production-logistics-r01/708-farm-land-water-labor-limits.tsv') if r['scenario']=='TARGET'}
water={r['country_id']:r for r in read(B/'livs-production-logistics-r01/708-water-budget-sensitivities.tsv') if r['scenario']=='TARGET'}
oldfood={(r['country_id'],r['commodity']):r for r in read(B/'livs-production-logistics-r01/3540-food-commodity-production.tsv') if r['scenario']=='TARGET'}
capacity={r['country_id']:float(r['minimum_storage_volume_m3_if_no_new_capture']) for r in read(B/'livs-production-logistics-r01/177-dry-season-water-storage-targets.tsv')}
eight={r['country_id'] for r in read(B/'livs-region-seat-site-r01/8-unresolved-conditions.tsv')}
cl={(r['scenario'],r['country_id'],int(r['month'])-1):r for r in read(P/'country-month-climate.tsv')}
th={(r['scenario'],r['country_id'],r['commodity'],int(r['month'])-1):float(r['thermal_activity']) for r in read(P/'crop-month-thermal.tsv')}
days=np.array([31,28,31,30,31,30,31,31,30,31,30,31])
monthly_water=[];monthly_food=[];crop=[];summary=[];storage_rows=[];guard=[]
def check(test,ok,detail=''):
 assert ok,(test,detail);guard.append(dict(test=test,passed=True,detail=detail))
for sc in cases:
 for c in codes:
  cr=[cl[sc,c,m] for m in range(12)];r=water[c];fo=farm[c];pop=int(annual[c]['population_P0']);area=float(cr[0]['area_km2']);land_budget=float(fo['farm_land_budget_ha']);land_budget=min(land_budget,area*100)
  farm_liq=np.array([float(x['farm_liquid_mm']) for x in cr]);capture_mm=np.array([float(x['nonfarm_capture_mm']) for x in cr]);farm_capture=np.array([float(x['farm_capture_mm']) for x in cr])
  # Crop target plan inherited from TARGET tech, not expanded. Remove South prior old island footprint fraction; land budget conserved.
  # South share of N08 is excluded from national productive land, and separately modeled for water.
  area_by=np.array([float(oldfood[c,k]['farm_ha']) for k in K]);fac=min(1,land_budget/max(area_by.sum(),1))
  if c=='N08':fac=min(fac,1-301.069296/(area+301.069296))
  if c in eight:fac=0
  area_by*=fac
  # For each crop, sowing/harvest distribution derived from the preceding continuous thermal window.
  harvest=[];grow=[];thermal=[];potential=[];dryir=[]
  cycle={'staple':120,'produce':75,'pulse':110,'animal':365,'oil':130}
  activity={k:np.array([th[sc,c,k,m] for m in range(12)]) for k in K}
  for i,k in enumerate(K):
   v=activity[k];length=cycle[k];eligible_days=float(np.sum(v*days));tf=min(1,eligible_days/(length if k!='animal' else 280))
   # use 365-day continuous thermal suitability; heat/cold stress reduces yield not invented extra crop cycles
   if k=='animal':tf=max(.20,tf);h=days/365;g=h.copy()
   else:
    spans=int(math.ceil(length/30.4));w=np.array([min(v[(m-a)%12] for a in range(spans)) for m in range(12)])
    h=w*days; h=h/h.sum() if h.sum()>1e-12 else h
    tf=min(tf,float(np.max(w))) if h.sum()>0 else 0.
    g=np.zeros(12)
    for m in range(12):
     for a in range(spans):g[(m-a)%12]+=h[m]/spans
   thermal.append(tf);harvest.append(h);grow.append(g)
   # old land area explicitly includes feed land on staple. Human and feed scale together.
   gross=float(oldfood[c,k]['gross_food_kg'])*fac*tf
   potential.append(gross)
   demandmm=float(food[k]['crop_water_mm'])*g
   rain_eff=np.minimum(demandmm,farm_liq*.5) # effective farm rain is min crop demand and liquid rain, excluded from reservoir
   ir=area_by[i]*np.maximum(0,demandmm-rain_eff)*10/.85
   if k=='animal':ir+=gross*60/1000*days/365
   dryir.append(ir)
  harvest=np.array(harvest);grow=np.array(grow);potential=np.array(potential);dryir=np.array(dryir)
  # Reserve all active fields' local capture: no reuse of crop rain. Remaining water only national-owned area.
  inflow=np.maximum(0,(area*capture_mm-(area_by.sum()/100)*farm_capture)*1000)
  # South uses separate R02 water budget. Remove its population share from national domestic/industrial water inputs.
  frac=1-(120000/pop if c=='N08' else 0)
  muni=float(r['municipal_gross_required_m3'])*days/365*frac;industry=float(r['industrial_required_m3'])*days/365*frac
  cap=capacity[c]*frac;stock=0.;first=0.;ys=[]
  for yr in range(2):
   for m in range(12):
    opening=stock;avail=stock+inflow[m];ms=min(avail,muni[m]);avail-=ms;ins=min(avail,industry[m]);avail-=ins;req=dryir[:,m];irr=min(avail,float(req.sum()));avail-=irr
    irserved=req*irr/req.sum() if req.sum()>0 else np.zeros(len(K))
    stock=min(cap,avail);spill=avail-stock
    check('water_mass',abs(opening+inflow[m]-ms-ins-irr-stock-spill)<max(.001,(opening+inflow[m])*1e-12),f'{sc}/{c}/{yr}/{m+1}')
    if yr==1:
     ys.append(irserved);monthly_water.append(dict(scenario=sc,country_id=c,month=m+1,opening_m3=round(opening,3),new_local_capture_m3=round(inflow[m],3),municipal_required_m3=round(muni[m],3),municipal_served_m3=round(ms,3),industry_required_m3=round(industry[m],3),industry_served_m3=round(ins,3),irrigation_required_m3=round(float(req.sum()),3),irrigation_served_m3=round(irr,3),overflow_m3=round(spill,3),closing_m3=round(stock,3),reservoir_capacity_m3=round(cap,3),local_only=True,actual_supply=False))
  served=np.array(ys).T
  # Use worst water adequacy over growing months plus weighted annual ratio; explicit no retrospective water invented.
  ratios=np.divide(served,dryir,out=np.ones_like(served),where=dryir>1e-9)
  # Annual output water response, weighted by demanded irrigation; water limitations only where crop demand positive.
  annualratio=np.divide(served.sum(1),dryir.sum(1),out=np.ones(len(K)),where=dryir.sum(1)>1e-9)
  # Severe dry stages cause extra stress: 25% dependence on the least-watered active irrigation month.
  minratio=np.min(np.where(dryir>1e-9,ratios,1.),axis=1)
  wf=.75*annualratio+.25*minratio
  gross=potential*wf
  # Animal feed is produced from reserved additional staple crop, never from human edible staple.
  si=K.index('staple');ai=K.index('animal')
  feedold=float(oldfood[c,'staple']['additional_feed_staple_kg'])*fac
  feednet=feedold*thermal[si]*wf[si]*.85
  gross[ai]=min(gross[ai],feednet/2.5)
  # No import of livestock feed credited. Human edible production after inherited 15% field/primary storage loss.
  net=np.floor(gross*.85).astype(np.int64)
  for i,k in enumerate(K):
   actual_month=np.floor(net[i]*harvest[i]).astype(np.int64)
   if harvest[i].sum()>0:actual_month[np.argmax(harvest[i])]+=int(net[i]-actual_month.sum())
   else:assert net[i]==0
   demand=int(oldfood[c,k]['demand_kg']);dmd=np.floor(demand*days/365).astype(np.int64);dmd[-1]+=demand-dmd.sum()
   check('crop_area',area_by.sum()<=land_budget+1e-6,f'{sc}/{c}')
   check('crop_output',net[i]<=int(oldfood[c,k]['net_food_kg']) and actual_month.sum()==net[i],f'{sc}/{c}/{k}')
   crop.append(dict(scenario=sc,country_id=c,commodity=k,prior_TARGET_net_kg=oldfood[c,k]['net_food_kg'],candidate_land_ha=round(area_by[i],4),cycle_days=cycle[k],thermal_factor=round(thermal[i],5),water_factor=round(wf[i],5),net_food_kg=int(net[i]),demand_kg=demand,feed_net_kg=round(feednet) if k=='staple' else 0,actual_production=False))
   for m in range(12):
    monthly_food.append(dict(scenario=sc,country_id=c,commodity=k,month=m+1,days=int(days[m]),net_harvest_kg=int(actual_month[m]),demand_kg=int(dmd[m]),harvest_fraction=round(harvest[i,m],7),irrigation_m3=round(dryir[i,m],3),irrigation_served_m3=round(served[i,m],3),actual_production=False))
  check('feed_bound',gross[ai]*2.5<=feednet+1e-5,f'{sc}/{c}')
  rr=[x for x in monthly_water[-12:]]
  summary.append(dict(scenario=sc,country_id=c,name=annual[c]['name'],population_P0=pop,annual_precip_mm=round(sum(float(x['precip_mm']) for x in cr),3),annual_capture_m3=round(float(inflow.sum())),water_domestic_industry_unmet_m3=round(sum(x['municipal_required_m3']+x['industry_required_m3']-x['municipal_served_m3']-x['industry_served_m3'] for x in rr)),irrigation_unmet_m3=round(float(dryir.sum()-served.sum())),reservoir_year2_opening_m3=rr[0]['opening_m3'],reservoir_year2_closing_m3=rr[-1]['closing_m3'],annual_local_food_kg=int(net.sum()),annual_demand_kg=sum(int(oldfood[c,k]['demand_kg']) for k in K),prior_target_food_kg=sum(int(oldfood[c,k]['net_food_kg']) for k in K),eight_operating_output_excluded=c in eight,actual_supply=False))
wr('monthly-water-ledger.tsv',monthly_water);wr('monthly-food-harvest.tsv',monthly_food);wr('crop-production.tsv',crop);wr('country-annual-integration.tsv',summary);wr('production-checks.tsv',guard)
# South archipelago water is part of N08 demand, not new demand. Separate 12-month R02 utility fixture, including one-module outage.
r2water=read(B/'livs-minashiro-south-r02/water-resilience.tsv');r2cl=read(B/'livs-minashiro-south-r02/monthly-climate-design.tsv');isrows=[]
for sc,factor in [('NORMAL',1),('DRY_HOT',.55),('WET_COOL',1.25)]:
 for name in sorted({r['island'] for r in r2water}):
  r=next(x for x in r2water if x['island']==name and x['profile']=='nominal');rc=sorted([x for x in r2cl if x['island']==name],key=lambda x:int(x['month']))
  # Rain capture fixed by roof area; local desal conditional, not counted as natural water.
  roof=float(r['captured_roof_m3_year'])/float(r['rain_mm']);daily=float(r['demand_m3_day']);maxdesal=float(r['N_minus_1_supply_m3_day'])
  for m in range(12):
   rain=float(rc[m]['rain_mm'])*factor;capt=min(roof*rain,daily*days[m]);demand=daily*days[m];desal=min(maxdesal*days[m],max(0,demand-capt));unmet=max(0,demand-capt-desal)
   isrows.append(dict(scenario=sc,island=name,month=m+1,days=int(days[m]),roof_capture_m3=round(capt,3),conditional_desal_m3=round(desal,3),demand_m3=round(demand,3),unmet_m3=round(unmet,3),desal_kWh=round(desal*4,2),initial_source_verified=False))
wr('N08-island-water-separate.tsv',isrows)
print('rows',len(monthly_water),len(monthly_food),len(crop),len(summary),len(guard))
for sc in cases:
 a=[r for r in summary if r['scenario']==sc];print(sc,'food produced Mt',sum(r['annual_local_food_kg'] for r in a)/1e9,'demand',sum(r['annual_demand_kg'] for r in a)/1e9,'water shortage countries',sum(r['water_domestic_industry_unmet_m3']>0 for r in a))
