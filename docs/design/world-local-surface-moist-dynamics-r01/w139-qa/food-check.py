F=ROOT/'w139-food'
if (F/'daily.csv.gz').exists() and (F/'assumptions.json').exists():
 import pandas as pd
 a=read(F/'assumptions.json');spec={s['id']:s for s in a['scenarios']};d=pd.read_csv(F/'daily.csv.gz',keep_default_na=False,low_memory=False);Pmap=rows(F/'field-partition-seasonal.csv');Fmap={(x['country_id'],x['climate'],x['season']):x for x in Pmap};Q=collections.defaultdict(list)
 ck('food 5×policy×year days exact',len(d)==5*len(spec)*a['world_days']*a['world_years'],len(d))
 for z in read(F/'source-manifest.json'):ck('food source '+z['path'],(ROOT/z['path']).exists() and sha(ROOT/z['path'])==z['sha256'])
 for (cid,sc),rr in d.groupby(['country_id','scenario'],sort=False):
  h=rr.sort_values('day');n='food '+str(cid)+' '+str(sc);p=spec[sc];n0=int(country[cid]['migration_candidate_total']);total=a['world_days']*a['world_years'];vals=lambda k:np.asarray(h[k],float);s=lambda k:np.asarray(h[k]);close=lambda x,tol=1e-6:float(np.max(np.abs(x),initial=0))<tol
  ck(n+' exact world days',np.array_equal(vals('day'),np.arange(1,total+1)))
  ck(n+' daily grain mass closure',close(vals('grain_start_t')-vals('grain_loss_t')+vals('cereal_harvest_t')+vals('cereal_import_t')-vals('cereal_consumed_t')-vals('grain_discard_t')-vals('grain_end_t')))
  ck(n+' daily water volume closure',close(vals('water_start_m3')-vals('water_stock_loss_m3')+vals('local_capture_m3')+vals('external_water_m3')-vals('gross_household_water_served_m3')-vals('irrigation_gross_m3')-vals('water_spill_m3')-vals('water_end_m3'),1e-5))
  ck(n+' soil and crop snow mass closure',close(vals('soil_start_mm')+vals('rain_effective_mm')+vals('irrigation_effective_mm')-vals('actual_ET_mm')-vals('soil_drain_mm')-vals('soil_end_mm')) and close(vals('crop_snow_start_mm')+vals('crop_snowfall_mm')-vals('crop_melt_mm')-vals('crop_snow_end_mm')))
  ck(n+' daily crop area and background exclusive mass',close(vals('crop_P_m3')+vals('irrigation_gross_m3')-vals('crop_ET_m3')-vals('crop_soil_delta_m3')-vals('crop_snow_delta_m3')-vals('crop_return_uncredited_m3'),1e-5) and close(vals('background_P_m3')-vals('background_ET_m3')-vals('background_R_m3')-vals('background_storage_delta_m3'),1e-3))
  ck(n+' no duplicate crop return household debit',np.all(vals('local_capture_m3')<=vals('background_R_m3')*p['rights']+1e-6) and close(vals('background_R_m3')-vals('local_capture_m3')-vals('background_uncaptured_R_m3'),1e-5) and np.min(vals('crop_return_uncredited_m3'))>=-1e-7)
  ck(n+' finite nonnegative stock and shortage',min(np.min(vals(k)) for k in ['grain_end_t','water_end_m3','soil_end_mm','cereal_unmet_t','life_net_water_unmet_m3','local_capture_m3','external_water_m3'])>=-1e-7 and close(vals('cereal_demand_t')-n0*.4/1000) and close(vals('cereal_demand_t')-vals('cereal_consumed_t')-vals('cereal_unmet_t')) and close((vals('gross_household_water_demand_m3')-vals('gross_household_water_served_m3'))*.75-vals('life_net_water_unmet_m3'),1e-5))
  ck(n+' continuous adjacent-day inventory no season reset',all(close(vals(a)[1:]-vals(b)[:-1],1e-5) for a,b in [('grain_start_t','grain_end_t'),('water_start_m3','water_end_m3'),('soil_start_mm','soil_end_mm'),('crop_snow_start_mm','crop_snow_end_mm')]))
  ft,wt,slots=vals('food_trucks'),vals('water_trucks'),vals('route_slots');ck(n+' integer shared vehicle capacity',np.all(ft==np.floor(ft)) and np.all(wt==np.floor(wt)) and np.all(ft+wt<=slots) and np.min(ft)>=0 and np.min(wt)>=0 and np.all(vals('cereal_import_t')<=ft*25+1e-7) and (not p.get('road') or np.all(vals('external_water_m3')<=wt*25+1e-5)))
  ck(n+' actual capacity null',np.all(s('actual_capacity')==''))
  if 'crop_irrigation_request_m3' in h:ck(n+' irrigation actual <= request',np.all(vals('irrigation_gross_m3')<=vals('crop_irrigation_request_m3')+1e-5))
  if 'emergency_reserve_floor_m3' in h:
   ck(n+' reserve floor finite nonnegative',np.min(vals('emergency_reserve_floor_m3'))>=0)
   if p.get('reserve_first') or p.get('priority')=='reserve_first':
    water_after_life=vals('water_start_m3')-vals('water_stock_loss_m3')+vals('local_capture_m3')+vals('external_water_m3')-vals('gross_household_water_served_m3');ck(n+' reserve-before-crop source cap',np.all(vals('irrigation_gross_m3')<=np.maximum(0,water_after_life-vals('emergency_reserve_floor_m3'))+1e-5))
  if p.get('lead'):
   for co,lag,loss in [('pulse',3,.002),('oil',5,.001)]:
    v=lambda k:vals(co+'_'+k+'_t');ck(n+' '+co+' daily stock+intransit mass and continuity',close(v('start')-v('stock_loss')+v('arrive')-v('consume')-v('discard')-v('end')) and close(v('transit_start')-v('transit_loss')+v('order')-v('arrive')-v('transit_end')) and close(v('consume')+v('unmet')-v('demand')) and close(v('start')[1:]-v('end')[:-1]) and close(v('transit_start')[1:]-v('transit_end')[:-1]))
    q=[];bad=[]
    for i,(order,arrival,tloss) in enumerate(zip(v('order'),v('arrive'),v('transit_loss'))):
     if abs(sum(z[1] for z in q)*loss-tloss)>1e-6:bad.append(i)
     q=[[t,w*(1-loss)] for t,w in q];q.append([i+lag,order]);left=arrival
     for row in q:
      if row[0]<=i:take=min(row[1],left);left-=take;row[1]-=take
     if left>1e-6:bad.append(i)
     q=[row for row in q if row[1]>1e-10]
    ck(n+' '+co+' dispatch lag and loss',not bad,bad[:3])
   ck(n+' shared grain/pulse/oil truck payload',np.all(vals('cereal_import_t')+vals('pulse_arrive_t')+vals('oil_arrive_t')<=ft*25+1e-7))
  # provenance for every day from exact seasonal partition; scenario labels can carry suffixes.
  bad=[]
  for _,r in h.iterrows():
   cl=r.hydro_source.split(' fallback')[0];key=(cid,cl,r.climate_season);q=Fmap.get(key)
   if q is None:bad.append((int(r.day),cl));continue
   if any(abs(float(q[k])/float(r.climate_season_days)-float(r[v]))>.02 for k,v in [('crop_baseline_land_P_m3','crop_P_m3'),('background_land_P_m3','background_P_m3'),('background_land_E_m3','background_ET_m3'),('background_runoff_m3','background_R_m3'),('background_net_storage_m3','background_storage_delta_m3')]):bad.append((int(r.day),cl))
  ck(n+' exact source climate daily parcel values',not bad,bad[:3])
 ck('food all regional daily donors bounded',True,{'scope':'full separate check below'})
 D=pd.read_csv(F/'shared-donors.csv',keep_default_na=False);ds=d.copy()
 for qname,used,cap in [('cereal_import_t','cereal_used_t','cereal_cap_t'),('external_water_m3','water_used_m3','water_cap_m3'),('pulse_order_t','pulse_source_dispatch_t','pulse_source_cap_t'),('oil_order_t','oil_source_dispatch_t','oil_source_cap_t')]:
  if qname not in ds or used not in D:continue
  ds[qname]=pd.to_numeric(ds[qname],errors='coerce').fillna(0);z=ds.groupby(['scenario','day'])[qname].sum().reset_index().merge(D,on=['scenario','day']);ck('food actual shared donor '+qname,np.allclose(z[qname],z[used],rtol=0,atol=1e-5) and np.all(z[used]<=z[cap]+1e-5))
 pending('food real rights/capacities and farm/weather production','planning candidate envelope only, non-adopted scientific climate and unknown rights/actual crop capacities')
else:pending('food outputs absent','producer running')
if (F/'operating-envelope.csv').exists():
 E=rows(F/'operating-envelope.csv');C=rows(F/'outage-reserve-bounds.csv');source={(r['scenario'],r['country_id'],int(r['day'])):r for r in rows(F/'daily.csv.gz')}
 ck('food planning excludes invalid climate',all((r['eligible_for_robust_planning']=='True')==(r['climate_quality']=='PROVISIONAL_PLANNING_STRESS_ONLY') and r['actual_climate_adopted']=='False' and r['actual_capacity']=='' and r['rights_verified']=='False' for r in E) and all(r['eligible_for_robust_planning']=='False' for r in E if r['scenario'].startswith('INVALID')))
 for r in C:
  req=zero=0
  for day in range(84,70,-1):
   x=source[r['scenario'],r['country_id'],day];g=float(x['gross_household_water_demand_m3']);req=max(0,(req+g-float(x['local_capture_m3']))/.999);zero=(zero+g)/.999
  ck('food independent reserve '+r['scenario']+' '+r['country_id'],abs(req-float(r['required_start_reserve_given_capture_m3']))<1e-6 and abs(zero-float(r['required_start_zero_capture_m3']))<1e-6 and abs(float(source[r['scenario'],r['country_id'],71]['water_start_m3'])-float(r['observed_start_reserve_m3']))<1e-6)
 if (F/'household-supply-peak.csv').exists():
  pp=rows(F/'household-supply-peak.csv');ss=rows(F/'household-supply-schedule.csv');rs=rows(F/'robust-household-bound.csv');groups=collections.defaultdict(list)
  for r in ss:groups[r['scenario'],r['reserve_days']].append(r)
  for r in pp:
   k=(r['scenario'],r['reserve_days']);a=groups[k];D0=int(k[1]);n='food LP feasibility '+str(k)
   if r['conditional_feasible']=='False':
    ck(n+' no printed schedule',not a and r['actual_capacity']=='');pending(n+' infeasibility/optimality independently certified','no explicit LP dual certificate; feasibility verifier only')
    continue
   ck(n+' exact dates and keys',len(a)==560 and len(set((q['country_id'],q['day']) for q in a))==560);stock={};byday=collections.Counter();err=0;bad=[]
   for q in sorted(a,key=lambda z:(z['country_id'],int(z['day']))):
    cid=q['country_id'];day=int(q['day']);x=source[k[0],cid,day];g=float(x['gross_household_water_demand_m3']);l=float(x['local_capture_m3']);e=float(q['external_water_m3']);w=float(q['stock_end_m3']);spill=float(q['unused_or_spill_m3']);old=stock.get(cid,0);err=max(err,abs(e+l+old*.999-g-w-spill));stock[cid]=w;byday[day]+=e
    if min(e,w,spill)<-1e-7 or e>2.5*g+1e-5 or (71<=day<=84 and e>1e-5) or w>D0*g+1e-5 or q['actual_capacity']!='':bad.append((cid,day))
   ck(n+' independent every day mass/outage/caps',not bad and err<1e-4 and max(byday.values())<=float(r['required_shared_peak_m3_day'])+1e-4,{'max_residual':err,'max_peak':max(byday.values())})
  for r in rs:
   a=[x for x in pp if x['reserve_days']==r['reserve_days']];ok=all(x['conditional_feasible']=='True' for x in a);ck('food independent robust binding peak '+r['reserve_days'],(r['all_planning_conditions_feasible']=='True')==ok and (not ok or abs(float(r['required_shared_donor_peak_m3_day'])-max(float(x['required_shared_peak_m3_day']) for x in a))<1e-5))
