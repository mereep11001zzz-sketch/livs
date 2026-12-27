F=ROOT/'w138-food'
if (F/'validation.json').exists() or (F/'validation.json.gz').exists():
 fs=read(F/'assumptions.json');spec={s['id']:s for s in fs['scenarios']};daily=rows(F/'daily.csv') if (F/'daily.csv').exists() else rows(F/'daily.csv.gz');seas=rows(F/'seasonal.csv');ann=rows(F/'annual.csv');ev=rows(F/'harvest-events.csv');don=rows(F/'shared-donors.csv')
 for z in read(F/'source-manifest.json'):ck('food source '+z['path'],sha(ROOT/z['path'])==z['sha256'])
 grouped=collections.defaultdict(list);donors=collections.defaultdict(list)
 for x in daily:grouped[x['country_id'],x['scenario']].append(x);donors[x['scenario'],int(x['day'])].append(x)
 ck('food full day horizon rows',len(daily)==5*len(spec)*fs['world_days']*fs['world_years'])
 th={(x['country_id'],x['season']):x for x in rows(F/'thermal-input.csv')};hyd={}
 h=ROOT/'w137-hydro/country-seasonal-snowcoupling.csv'
 if h.exists():hyd={(x['country_id'],x['scenario'],x['season']):x for x in rows(h)}
 def report(n,flags):ck(n,not flags,{'failures':len(flags),'sample':flags[:3]})
 aggfields=['cereal_demand_t','cereal_harvest_t','cereal_import_t','cereal_unmet_t','grain_loss_t','grain_discard_t','gross_household_water_demand_m3','life_net_water_unmet_m3','external_water_m3','local_capture_m3','irrigation_gross_m3','water_stock_loss_m3','water_spill_m3','food_trucks','water_trucks','route_slots']
 for (cid,sc),rr in grouped.items():
  rr.sort(key=lambda x:int(x['day']));S=spec[sc];name='food '+cid+' '+sc;n=int(country[cid]['migration_candidate_total']);d=n*.4/1000;tot=fs['world_days']*fs['world_years']
  ck(name+' complete continuous dates',list(int(x['day']) for x in rr)==list(range(1,tot+1)))
  fail=collections.defaultdict(list);last=None;cycles=collections.defaultdict(list);queues={'pulse':[],'oil':[]}
  def f(t,ok,x):
   if not ok:fail[t].append(int(x['day']))
  for x in rr:
   q={k:float(v) for k,v in x.items() if v!='' and k not in ('country_id','scenario','season','climate_season','hydro_source','sowed','crop_active_end','crop_event','actual_capacity')}
   f('daily grain balance',abs(q['grain_start_t']-q['grain_loss_t']+q['cereal_harvest_t']+q['cereal_import_t']-q['cereal_consumed_t']-q['grain_discard_t']-q['grain_end_t'])<1e-7,x)
   f('daily water balance',abs(q['water_start_m3']-q['water_stock_loss_m3']+q['local_capture_m3']+q['external_water_m3']-q['gross_household_water_served_m3']-q['irrigation_gross_m3']-q['water_spill_m3']-q['water_end_m3'])<1e-5,x)
   f('daily soil balance',abs(q['soil_start_mm']+q['rain_effective_mm']+q['irrigation_effective_mm']-q['actual_ET_mm']-q['soil_drain_mm']-q['soil_end_mm'])<1e-7,x)
   f('daily demand losses/shortage',abs(q['cereal_demand_t']-d)<1e-8 and abs(q['cereal_demand_t']-q['cereal_consumed_t']-q['cereal_unmet_t'])<1e-7 and abs((q['gross_household_water_demand_m3']-q['gross_household_water_served_m3'])*.75-q['life_net_water_unmet_m3'])<1e-6 and abs(q['grain_loss_t']-.0015*q['grain_start_t'])<1e-7 and abs(q['water_stock_loss_m3']-.001*q['water_start_m3'])<1e-6,x)
   f('daily bounds no hidden supply',min(q[k] for k in ['grain_end_t','water_end_m3','soil_end_mm','cereal_unmet_t','life_net_water_unmet_m3','local_capture_m3','external_water_m3','actual_ET_mm'])>=-1e-7 and q['grain_end_t']<=d*S['food_res']+1e-6 and q['water_end_m3']<=q['gross_household_water_demand_m3']*S['water_res']+1e-5 and q['soil_end_mm']<=80+1e-8 and x['actual_capacity']=='',x)
   ft,wt,slots=q['food_trucks'],q['water_trucks'],q['route_slots']
   f('daily integer vehicle loads',ft==int(ft) and wt==int(wt) and ft>=0 and wt>=0 and ft+wt<=slots and q['cereal_import_t']<=ft*25+1e-6 and (not S.get('road') or q['external_water_m3']<=wt*25+1e-5),x)
   f('daily crop water application',abs(q['irrigation_effective_mm']*q['plot_area_ha']*10-q['irrigation_gross_m3']*.7)<1e-6,x)
   # temperature comes from independent thermal proxy, not coupled new snow weather
   f('daily temperature proxy exact',abs(q['temperature_C']-float(th[cid,x.get('climate_season',x['season'])]['temperature_proxy_C'])-S.get('temp_delta',0))<1e-8,x)
   if x['hydro_source'].startswith('W137:'):
    hs=hyd.get((cid,x['hydro_source'].split(':',1)[1],x.get('climate_season',x['season'])))
    if hs:
     f('daily local source bound',q['local_capture_m3']<=float(hs['generated_m3'])/float(x.get('climate_season_days',14))*S['rights']+1e-5,x)
   climate=x['hydro_source'].split(' fallback')[0];p=next((p for p in Fmap if p['country_id']==cid and p['climate']==climate and p['season']==x['climate_season']),None)
   f('daily climate partition exact provenance',p is not None,x)
   if p:
    cs=q['climate_season_days'];f('daily crop/back P and background E/R/delta source',all(abs(float(p[a])/cs-q[b])<.02 for a,b in [('crop_baseline_land_P_m3','crop_P_m3'),('background_land_P_m3','background_P_m3'),('background_land_E_m3','background_ET_m3'),('background_runoff_m3','background_R_m3'),('background_net_storage_m3','background_storage_delta_m3')]),x)
   f('daily household only background capture, no crop return',q['local_capture_m3']<=q['background_R_m3']*S['rights']+1e-5 and abs(q['background_uncaptured_R_m3']-q['background_R_m3']+q['local_capture_m3'])<1e-5 and q['crop_return_uncredited_m3']>=-1e-7,x)
   cb=q['crop_P_m3']+q['irrigation_gross_m3']-q['crop_ET_m3']-q['crop_soil_delta_m3']-q['crop_return_uncredited_m3'];bb=q['background_P_m3']-q['background_ET_m3']-q['background_R_m3']-q['background_storage_delta_m3']
   f('daily independently full parcel water closure',abs(cb)<1e-5 and abs(bb)<.5 and abs(cb+bb)<.5,x)
   if S.get('lead'):
    for co,lead,loss in [('pulse',3,.002),('oil',5,.001)]:
     get=lambda k:q[co+'_'+k+'_t'];qq=queues[co]
     f('daily '+co+' stock/transit mass',abs(get('start')-get('stock_loss')+get('arrive')-get('consume')-get('discard')-get('end'))<1e-7 and abs(get('transit_start')-get('transit_loss')+get('order')-get('arrive')-get('transit_end'))<1e-7 and abs(get('consume')+get('unmet')-get('demand'))<1e-7,x)
     f('daily '+co+' proper transit/stock loss',abs(get('stock_loss')-get('start')*loss)<1e-8 and abs(get('transit_loss')-sum(v for d,v in qq)*loss)<1e-7,x)
     if last:f('daily '+co+' continuous stock/transit',abs(get('start')-last[co+'_end_t'])<1e-8 and abs(get('transit_start')-last[co+'_transit_end_t'])<1e-8,x)
     qq[:]=[[d,v*(1-loss)] for d,v in qq];qq.append([int(x['day'])+lead,get('order')]);arr=get('arrive')
     f('daily '+co+' delivery after required lead',arr<=sum(v for d,v in qq if d<=int(x['day']))+1e-7,x)
     for lot in qq:
      if lot[0]<=int(x['day']):take=min(lot[1],arr);lot[1]-=take;arr-=take
     qq[:]=[v for v in qq if v[1]>1e-10]
    f('daily shared solid food payload',q['cereal_import_t']+q['pulse_arrive_t']+q['oil_arrive_t']<=q['food_trucks']*25+1e-7,x)
   if q['stage']>=0:
    f('daily active crop age and GDD',abs(q['age_end']-q['age_start']-S['speed'])<1e-8 and abs(q['gdd_end']-q['gdd_start']-max(0,min(q['temperature_C'],26))*S['speed'])<1e-7,x)
    cycles[int(q['crop_cycle'])].append((x,q))
   if last:
    f('daily cross-season/year inventory continuity',abs(q['grain_start_t']-last['grain_end_t'])<1e-7 and abs(q['water_start_m3']-last['water_end_m3'])<1e-5 and abs(q['soil_start_mm']-last['soil_end_mm'])<1e-7,x)
    if x['sowed']!='True' and q['stage']>=0:f('daily ongoing crop progression continuous',abs(q['age_start']-last['age_end'])<1e-8 and abs(q['gdd_start']-last['gdd_end'])<1e-7,x)
   last=q
  for t in ['daily climate partition exact provenance','daily crop/back P and background E/R/delta source','daily household only background capture, no crop return','daily independently full parcel water closure','daily grain balance','daily water balance','daily soil balance','daily demand losses/shortage','daily bounds no hidden supply','daily integer vehicle loads','daily local source bound','daily crop water application','daily temperature proxy exact','daily active crop age and GDD','daily cross-season/year inventory continuity','daily ongoing crop progression continuous']:report(name+' '+t,fail[t])
  if S.get('lead'):
   for co in ['pulse','oil']:
    for t in ['stock/transit mass','proper transit/stock loss','continuous stock/transit','delivery after required lead']:report(name+' daily '+co+' '+t,fail['daily '+co+' '+t])
   report(name+' daily shared solid food payload',fail['daily shared solid food payload'])
  for e in [e for e in ev if (e['country_id'],e['scenario'])==(cid,sc)]:
   q=cycles[int(e['cycle'])];last=q[-1][1];age=last['age_end'];gdd=last['gdd_end'];p=np.zeros(4);a=np.zeros(4);heat=0;days=0
   for x,r in q:
    k=int(r['stage']);p[k]+=r['ET_demand_mm'];a[k]+=r['actual_ET_mm']
    if k in (1,2):heat+=max(0,r['temperature_C']-26)*S['speed'];days+=S['speed']
   ratio=np.divide(a,p,out=np.zeros(4),where=p>0);wf=float(np.clip(1-1.15*np.dot(fs['stage_stress_weights'],1-np.clip(ratio,0,1)),0,1));hf=float(np.clip(1-.04*heat/max(days,1),0,1));yieldt=last['plot_area_ha']*4.229*.85*wf*hf if e['event']=='harvest' else 0
   ck(name+' crop '+e['cycle']+' event chronology/physical age',int(q[0][0]['day'])==int(e['sow_day']) and int(q[-1][0]['day'])==int(e['end_day']) and abs(age-float(e['physical_age_days']))<1e-7 and abs(gdd-float(e['gdd']))<1e-7 and ((age>=120 and gdd>=2430) if e['event']=='harvest' else age>=200))
   ck(name+' crop '+e['cycle']+' stage water/heat/yield independently',abs(wf-float(e['water_factor']))<1e-8 and abs(hf-float(e['heat_factor']))<1e-8 and abs(yieldt-float(e['cereal_harvest_t']))<1e-6)
  for a in [x for x in seas+ann if (x['country_id'],x['scenario'])==(cid,sc)]:
   rr2=[r for r in rr if r['world_year']==a['world_year'] and (a['season']=='YEAR' or r['season']==a['season'])]
   ck(name+' aggregate '+a['world_year']+' '+a['season'],len(rr2)==int(a['day_count']) and all(abs(sum(float(r[k]) for r in rr2)-float(a[k]))<1e-5 for k in aggfields) and abs(float(rr2[0]['grain_start_t'])-float(a['cereal_stock_start_t']))<1e-8 and abs(float(rr2[-1]['grain_end_t'])-float(a['cereal_stock_end_t']))<1e-8)
 bad=[]
 for a in don:
  q=donors[a['scenario'],int(a['day'])];grain=sum(float(r['cereal_import_t']) for r in q);water=sum(float(r['external_water_m3']) for r in q)
  if not(abs(sum(float(r.get('pulse_order_t') or 0) for r in q)-float(a['pulse_source_dispatch_t']))<1e-6 and abs(sum(float(r.get('oil_order_t') or 0) for r in q)-float(a['oil_source_dispatch_t']))<1e-6 and float(a['pulse_source_dispatch_t'])<=float(a['pulse_source_cap_t'])+1e-6 and float(a['oil_source_dispatch_t'])<=float(a['oil_source_cap_t'])+1e-6 and abs(grain-float(a['cereal_used_t']))<1e-6 and abs(water-float(a['water_used_m3']))<1e-5 and grain<=float(a['cereal_cap_t'])+1e-6 and water<=float(a['water_cap_m3'])+1e-5 and a['actual_donor']==''):bad.append((a['scenario'],a['day']))
 report('food actual shared daily donor cap',bad)
 pending('food physical grain lifecycle and donor actual rights','crop GDD and stress equations are hypothesis, source climate/plot/donor/transport not verified; mass accounting only.')
