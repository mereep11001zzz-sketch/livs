F=ROOT/'w136-food'
if (F/'validation.json').exists():
 fs=read(F/'assumptions.json');spec={x['id']:x for x in fs['scenarios']};frows=rows(F/'seasonal.csv');sm=rows(F/'summary.csv')
 oldland={x['country_id']:x for x in rows(ROOT/'w134-food/country-scenario-summary.csv') if x['scenario']=='S0_RAIN70'}
 for z in read(F/'source-manifest.json'):ck('food source '+z['path'],sha(ROOT/z['path'])==z['sha256'])
 ck('food expected rows',len(sm)==5*len(spec) and len(frows)==20*len(spec))
 seasons=['N_spring','N_summer','N_autumn','N_winter']
 hy35=rows(ROOT/'w135-hydro/country-seasonal-water-sensitivity.csv')
 hy36=rows(ROOT/'w136-hydro/country-seasonal-calibration.csv') if (ROOT/'w136-hydro/country-seasonal-calibration.csv').exists() else []
 for x in sm:
  cid=x['country_id'];sc=x['scenario'];s=spec[sc];name='food '+cid+' '+sc;n=int(x['population']);cl=oldland[cid]
  rain=float(x['rain_crop_ha']);irr=float(x['irrig_crop_ha']);d=n*fs['cereal_kg_per_person_day']*14/1000
  ck(name+' population and land',n==int(country[cid]['migration_candidate_total']) and rain<=float(cl['rain_food_reserved_km2'])*100+.0001 and rain+irr<=float(cl['warm_food_reserved_km2'])*100+.0001 and rain>=0 and irr>=0 and x['actual_capacity']=='' and x['rights_verified']==x['adopted']=='False')
  harvest=(rain*2.465+irr*4.229)*s.get('recovery',.85);ck(name+' annual harvest',abs(harvest-float(x['harvest_t']))<.001 and (not s.get('literal') or harvest<1e-7))
  oldf=oldw=0
  for k,season in enumerate(seasons):
   y=next(y for y in frows if y['country_id']==cid and y['scenario']==sc and y['season']==season)
   q={a:float(v) for a,v in y.items() if a not in ('country_id','scenario','season','actual_capacity','hydro_source')};g=q['gross_life_water_demand_m3'];lbl=name+' '+season
   tag,hy=y['hydro_source'].split(':',1);tab=hy36 if tag=='W136' else hy35
   run=next((float(r['generated_m3']) for r in tab if r['country_id']==cid and r['scenario']==hy and r['season']==season),None)
   ck(lbl+' exact regional input',run is not None and abs(run-q['generated_m3'])<.001)
   ext=q['external_pipe_water_m3']+q['external_road_water_m3']
   balancef=oldf*.98+q['harvest_t']+q['cereal_import_t']-q['cereal_storage_t']+q['cereal_unmet_t'];balancew=oldw*.99+q['local_gross_water_m3']+ext-q['water_storage_m3']+q['life_net_water_unmet_m3']/.75-q['irrigation_gross_water_m3']
   ck(lbl+' cereal conservation',abs(balancef-d)<.001 and abs(d-q['cereal_demand_t'])<.001 and abs(q['harvest_t']-(harvest if k==3 else 0))<.001)
   ck(lbl+' water conservation',abs(balancew-g)<.05,abs(balancew-g))
   ck(lbl+' irrigation gross requirement',abs(q['irrigation_gross_water_m3']-irr*s.get('et',550)*10/s.get('eff',.7)*[.1,.3,.4,.2][k])<.001)
   ck(lbl+' captured local cap',q['local_gross_water_m3']<=q['generated_m3']*s['rights']+.01)
   ck(lbl+' stocks & imports',q['cereal_storage_t']<=d*s['store']/14+.001 and q['water_storage_m3']<=g*s['wstore']/14+.01 and ext<=g*s['pipe']+.01 and q['cereal_import_t']<=d*s['food']+.001)
   if s.get('outage')==k:ck(lbl+' outage cap',abs(ext)+abs(q['cereal_import_t'])<.001)
   ft,wt,slots=[q[i] for i in ('integer_food_trucks','integer_water_trucks','available_vehicle_slots')]
   ck(lbl+' integer shared vehicle cap',ft==int(ft) and wt==int(wt) and ft>=0 and wt>=0 and ft+wt<=slots and q['cereal_import_t']<=ft*25+.001 and q['external_road_water_m3']<=wt*25+.01)
   oldf=q['cereal_storage_t'];oldw=q['water_storage_m3']
  ck(name+' no final stock',abs(oldf)+abs(oldw)<.01)
 for y in rows(F/'shared-donors.csv'):
  q=[r for r in frows if r['scenario']==y['scenario'] and r['season']==y['season']];food=sum(float(r['cereal_import_t']) for r in q);wat=sum(float(r['external_pipe_water_m3'])+float(r['external_road_water_m3']) for r in q);s=spec[y['scenario']]
  ck('food shared donor '+y['scenario']+' '+y['season'],abs(food-float(y['donor_cereal_used_t']))<.001 and food<=s['pool_grain']+.001 and abs(wat-float(y['donor_water_used_m3']))<.01 and wat<=s['pool_water']*1000+.05 and y['actual_donor']=='')
 neg=rows(F/'negative-w135-rounding.csv')
 ck('food W135 three counterexamples retained',len(neg)==3 and all(int(r['old_combined'])>int(r['old_slots']) for r in neg))
 pending('food historical local yields, nutrition, donor physical right and route capacity','MILP integral and finite regional donor cap checks are design hypotheses, no donor identity/rights/availability.')
