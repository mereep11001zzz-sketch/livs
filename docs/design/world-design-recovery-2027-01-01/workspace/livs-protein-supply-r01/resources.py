from pathlib import Path
import csv,json,math,collections as C,numpy as np
P=Path(__file__).resolve().parent;B=P.parent;A=B/'livs-agri-redesign-r01/monthly-fresh-optimized';R=B/'livs-climate-food-365-r01';S=B/'livs-minashiro-south-r02'
def read(p):return list(csv.DictReader(p.open(encoding='utf8-sig' if False else 'utf-8-sig'),delimiter='\t'))
def wr(n,rs):
 with (P/n).open('w',encoding='utf8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rs[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rs)
E={r['country_id']:r for r in read(B/'livs-economy-r01/177-country-economy-candidates.tsv')};G={r['country_id']:r for r in read(B/'livs-history-society-r05/geo-177-crosswalk.tsv')};codes=sorted(E);idx={int(G[c]['stable_grid_index']):c for c in codes}
DAYS=np.array([31,28,31,30,31,30,31,31,30,31,30,31]);cl={(r['scenario'],r['country_id'],int(r['month'])):r for r in read(R/'country-month-climate.tsv')}
g=np.load(S/'N08-geography-design-r02.npz');own=g['territory'].astype(np.int32);sea=g['sea'].astype(bool);z=g['z'];lakeid=g['lake'];H,W=own.shape;area=4*math.pi*1250**2/(H*W);countryland=np.isin(own,list(idx))
# Shared water survey partition only: shallow cells <=200m, within 8 4-connected grid steps from a country coastal cell.
# Deterministic ties by lower index; never claims maritime borders or access rights.
def shift(x,dy,dx):
 y=np.roll(np.roll(x,dy,0),dx,1)
 if dy==1:y[0]=0
 elif dy==-1:y[-1]=0
 return y
def assign(mask,steps):
 mark=np.where(countryland,own,0).astype(np.int32);watermark=np.zeros(own.shape,np.int32);big=2**30
 for i in range(steps):
  cand=np.full(own.shape,big,np.int32)
  for dy,dx in [(1,0),(-1,0),(0,1),(0,-1)]:
   q=shift(mark,dy,dx);cand=np.minimum(cand,np.where(q>0,q,big))
  valid=mask&(watermark==0)&(cand<big)
  if not valid.any():break
  watermark[valid]=cand[valid];mark=np.where(valid,cand,0)
 return watermark
shelf=sea&(z<0)&(z>=-200);lakes=(lakeid>0)&~sea&~g['land'].astype(bool)
marine=assign(shelf,8);fresh=assign(lakes,12)
assert not np.any((marine>0)&(fresh>0));assert np.all(shelf[marine>0]);assert np.all(lakes[fresh>0])
np.savez_compressed(P/'water-resource-survey-partition.npz',marine_candidate=marine,lake_candidate=fresh)
# Stock is hypothetical, not known from geography: carrying density, growth and ecological harvest fraction sensitivities.
# kg edible equivalent biomass per km2; whole biomass conversion separately documented.
cases={'LOW':(.5,.20,.14),'SCREEN':(1.,.28,.22),'HIGH':(2.,.40,.30)}
water={ (r['country_id'],int(r['month'])):r for r in read(A/'monthly-land-water-feed-plan.tsv')}
food=read(A/'monthly-food-harvest.tsv');animal={(r['country_id'],int(r['month'])):int(r['net_harvest_kg']) for r in food if r['commodity']=='animal'}
demand={(r['country_id'],int(r['month'])):int(r['demand_kg']) for r in food if r['commodity']=='animal'}
farmplan=read(A/'country-crop-sowing-plan.tsv');spec={r['country_id']:r for r in read(B/'livs-agri-redesign-r01/177-country-production-specialization.tsv')}
eight={r['country_id'] for r in read(B/'livs-region-seat-site-r01/8-unresolved-conditions.tsv')}
# Livestock cohort profiles: specific life-cycle assumptions, matching already allocated gross/edible and resource budget.
# edible yield kg per marketed cohort / laying or dairy annual equivalent, life duration and feed share are design targets, not measured.
profiles=[
 ('肉牛・乳牛複合','ruminant',420,180,2.5, '放牧・粗飼料・繁殖・乳の年次回収'),
 ('豚','pig',180,55,2.5,'豚舎・繁殖群・離乳・肥育'),
 ('鶏・卵','poultry',90,3.0,2.5,'鶏舎・孵化・育成・採卵/出荷'),
 ('羊・山羊','small_ruminant',240,18,2.5,'草地・季節繁殖・育成'),
]
# All allocations retain conservative parent aggregate 2.5 feed/kg gross. Species-level exact feed rations, breeding fecundity TBD.
wr('livestock-species-profiles.tsv',[dict(profile=x[0],id=x[1],candidate_production_cycle_days=x[2],gross_edible_output_kg_per_marketing_equivalent=x[3],feed_kg_per_gross_edible_kg=x[4],role=x[5],actual_species=False) for x in profiles])
survey=[];stocks=[];livestock=[];aquac=[];supply=[];guards=[]
for c in codes:
 i=int(G[c]['stable_grid_index']);sea_cells=int((marine==i).sum());lakecells=int((fresh==i).sum());sarea=sea_cells*area;larea=lakecells*area
 # Temperature is land climate proxy; separate marine/fresh habitat qualification not yet available.
 temp=np.array([float(cl['NORMAL',c,m]['country_air_C']) for m in range(1,13)]);avg=float(np.average(temp,weights=DAYS));tropical=avg>=22;cool=avg<8
 # Country annual parent livestock production, planned land, labor and feed; no arbitrary increase.
 plan=[r for r in farmplan if r['country_id']==c and r['commodity']=='animal'];gross=sum(int(r['gross_kg']) for r in plan);net=sum(animal[c,m] for m in range(1,13));landha=sum(float(r['area_ha']) for r in plan);worker=sum(float(r['workers_candidate']) for r in plan)
 feed=sum(float(water[c,m]['feed_consumption_kg']) for m in range(1,13));spare=max(0,float(spec[c]['workers_limit'])-float(spec[c]['worker_use']))
 survey.append(dict(country_id=c,name=E[c]['name'],marine_shelf_cells=sea_cells,marine_survey_area_km2=round(sarea,6),lake_survey_cells=lakecells,lake_survey_area_km2=round(larea,6),coastal_land_contact=G[c]['open_ocean_contact_cells_4'],mean_land_temperature_proxy_C=round(avg,3),parent_livestock_net_kg=net,parent_livestock_gross_kg=gross,parent_livestock_area_ha=round(landha,3),parent_livestock_workers=round(worker,3),parent_feed_kg=round(feed,3),unallocated_food_workers_candidate=round(spare,3),actual_water_right=False,actual_fish_biomass=False))
 # Allocate to species according to climatic candidate mix; climate is not dietary preference.
 weights=np.array([.20,.20,.40,.20] if tropical else [.40,.25,.25,.10] if cool else [.35,.25,.30,.10])
 # cohorts based on steady staggered production: preserving monthly parent output and land/labor/feed by proportional allocation.
 for m in range(1,13):
  q=animal[c,m];parts=np.floor(q*weights).astype(np.int64);parts[0]+=q-int(parts.sum())
  for p,wv,v in zip(profiles,weights,parts):
   # annual cohort equivalents include multi-year cattle; initial breeding/cohort inventory is required before world starts.
   annual_eq=net*wv/.85/p[3];standing=math.ceil(annual_eq*p[2]/365) if annual_eq else 0
   livestock.append(dict(country_id=c,month=m,species_profile=p[0],parent_net_edible_kg=int(v),annual_marketing_equivalents=round(annual_eq,4),standing_growout_equivalent_target=standing,cycle_days=p[2],annual_feed_allocation_kg=round(feed*wv,3),annual_land_allocation_ha=round(landha*wv,3),annual_worker_allocation=round(worker*wv,3),initial_population_and_breeder_unverified=True,actual_production=False))
 # No fishing at 8 nonoperational sites. Conditional wild resource output: labor-limited by unallocated farm/food workers.
 # Stock density kg/km2 (edible biomass equivalent); sensitivity, not measured. Separate marine and lake stocks.
 # No catch in closed 2-month spawning seasons; choose seasonal proxy hemisphere from centroid.
 hemi=float(G[c]['centroid_lat_deg'])>=0;closed={4,5} if hemi else {10,11}
 for name,(scale,rate,quota) in cases.items():
  total_country=np.zeros(12,np.int64)
  # labor reserved separately each stock; do not double-use the same people. Conservative productivity design 8t net /year/worker
  # 50% surplus food workers reserve for other purposes, 70/30 allocation if both habitats.
  usable=spare*.5 if c not in eight else 0
  shares=[(.7 if lakecells else 1.),(.3 if sea_cells else 1.)]
  for typ,ar,density,share in [('marine',sarea,220000,shares[0]),('lake',larea,80000,shares[1])]:
   if ar<=0:continue
   K=ar*density*scale;stock=.65*K # conditional historical initial biomass, not a claim that biomass exists
   annual_cap=usable*share*8000/.85 # gross quota, net after field loss; labor is disjoint across habitats
   for year in range(3):
    yr_open=stock;yearcatch=0.
    for mi,day in enumerate(DAYS):
     m=mi+1;opening=stock
     # density-dependent renewal, no population supplied from another stock; thermal modifier only scenario.
     heat=max(.35,min(1.,1-abs(temp[mi]-(20 if typ=='marine' else 19))*.018))
     growth=max(0,rate*heat*day/365*stock*(1-stock/K))
     stock+=growth
     # limit catch to fraction of monthly recruitment and year effort; keep >=60% K.
     cap=0. if m in closed else min(growth*quota/.30,annual_cap*day/365,max(0,stock-.6*K))
     catch=max(0,cap);stock-=catch;yearcatch+=catch
     assert stock>=.6*K-1e-6 and stock<=K+1e-6 and abs(opening+growth-catch-stock)<1e-6
     if year==2:
      n=math.floor(catch*.85);total_country[mi]+=n
      stocks.append(dict(scenario=name,country_id=c,habitat=typ,month=m,area_km2=round(ar,4),stock_capacity_edible_equiv_kg=round(K,3),opening_biomass_kg=round(opening,3),recruitment_kg=round(growth,3),gross_catch_kg=round(catch,3),net_food_kg=n,closing_biomass_kg=round(stock,3),reserve_floor_kg=round(K*.60,3),spawning_closed=m in closed,worker_budget_candidate=round(usable*share,3),actual_biomass=False))
    assert stock+1e-6>=yr_open # catch <= recruitment; no depletion over year
  for m in range(1,13):supply.append(dict(scenario=name,country_id=c,month=m,wild_fish_net_kg=int(total_country[m-1]),actual_fish_supply=False))
 # Aquaculture substitution only: reassign up to 10% existing gross animal output/feed when geographical candidate and land/water permit.
 # Fish yield proxy 2.0kg feed/kg gross edible vs 2.5 parent. Limit by water (make-up 0.15m3/kg gross) and conservative labor cap.
 # Actual ponds/cages/permits/ecology not credited; month-by-month staged cohorts, no multiplication of feed.
 iseligible=(sea_cells>0 or lakecells>0) and c not in eight and gross>0
 # Aquaculture farm gross edible quota, max area reserved as 1% existing livestock farm area or 0.1% candidate survey water area.
 aqarea=min(landha*.01,(sarea+larea)*100*.001) if iseligible else 0.
 # Design intensity 4 t gross edible/ha/year. Candidate 180d, staggered cohorts, annual output no invented wild stock.
 maxgross=aqarea*4000
 aqshare=min(.10,maxgross*2.0/max(feed,1)) if iseligible else 0.
 # Bound by every month's surplus local freshwater, no dry-year water import. Existing released livestock water not credited.
 for m in range(1,13):
  monthlyfeed=float(water[c,m]['feed_consumption_kg']);avail=float(water[c,m]['overflow_m3'])
  if monthlyfeed>0:aqshare=min(aqshare,avail*2.0/(.15*monthlyfeed))
 # Aquaculture reallocates proportional prior livestock labor; same or less annual kilograms per worker as conditional?
 # Requirement 10t gross per assigned worker/year, limit by released prior livestock worker scale.
 if gross>0 and worker<=0:aqshare=0. # production uses released livestock labor only
 for m in range(1,13):
  parent=animal[c,m];replaced=min(parent,math.floor(parent*aqshare));releasedfeed=float(water[c,m]['feed_consumption_kg'])*aqshare
  # output after 15% primary loss, matched feed and gross plan; round downward per month.
  netaq=min(math.floor(releasedfeed/2*.85),math.floor(maxgross*DAYS[m-1]/365*.85),math.floor(worker*aqshare*12000*DAYS[m-1]/365*.85))
  # conserve feed even if prior plan rounded per month; only newly reallocated portion, no extra feed
  usedfeed=netaq/.85*2 if netaq else 0.;wreq=netaq/.85*.15 if netaq else 0.
  assert usedfeed<=releasedfeed+1e-6 and wreq<=float(water[c,m]['overflow_m3'])+1e-6
  aquac.append(dict(country_id=c,month=m,site_eligible=iseligible,candidate_aquaculture_area_ha=round(aqarea,3),livestock_net_reallocated_kg=replaced,feed_reallocated_kg=round(releasedfeed,3),feed_used_kg=round(usedfeed,3),net_aquaculture_food_kg=netaq,net_animal_total_after_reallocation_kg=parent-replaced+netaq,makeup_water_m3=round(wreq,3),annual_worker_reallocation_candidate=round(worker*aqshare,3),staggered_cycle_days=180,actual_pond_or_cage=False))
wr('177-country-aquatic-survey.tsv',survey);wr('livestock-species-monthly-plan.tsv',livestock);wr('conditional-wild-stock-monthly.tsv',stocks);wr('conditional-wild-fish-monthly-supply.tsv',supply);wr('conditional-aquaculture-reallocation.tsv',aquac)
print('marine cells',int((marine>0).sum()),'lake cells',int((fresh>0).sum()))
for sc in cases:print(sc,'wild food Mt',sum(r['wild_fish_net_kg'] for r in supply if r['scenario']==sc)/1e9)
print('aquaculture net Mt',sum(r['net_aquaculture_food_kg'] for r in aquac)/1e9,'replaced',sum(r['livestock_net_reallocated_kg'] for r in aquac)/1e9)
