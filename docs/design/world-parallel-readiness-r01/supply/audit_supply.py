"""LIVS PK08 supply dependency and fixed-input audit. Stdlib, deterministic.
Run: python audit_supply.py. If originals absent, python acquire_sources.py first.
All design candidates only; no production authorization.
"""
from pathlib import Path
import csv,json,collections,hashlib,decimal
D=decimal.Decimal
S=Path('sources')
def tsv(name):
 return list(csv.DictReader((S/name).open(encoding='utf8'),delimiter='\t'))
def j(name):return json.loads((S/name).read_text())
def write_tsv(name,data):
 with open(name,'w',encoding='utf8',newline='') as o:
  w=csv.DictWriter(o,fieldnames=list(data[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(data)
def json_out(name,x):Path(name).write_text(json.dumps(x,ensure_ascii=False,indent=2,sort_keys=True)+'\n')
def index(rows,fields):
 result={}
 for r in rows:
  k=tuple(r[f] for f in fields)
  if k in result:raise ValueError(('duplicate',k))
  result[k]=r
 return result
def yes(r,k):return r[k].lower()=='true'
checks=[]
def check(name,actual,expected):
 checks.append({'name':name,'pass':actual==expected,'actual':actual,'expected':expected})
 if actual!=expected:raise AssertionError((name,actual,expected))
def num(x):return D(x)
def ir(r,k):return int(r[k])
def group_out(rows,demand='demand_kg',unmet='unmet_kg'):
 a=collections.defaultdict(lambda:[D(0),D(0)])
 for r in rows:a[r['country_id']][0]+=D(r[demand]);a[r['country_id']][1]+=D(r[unmet])
 return a
def stats_country(ag):
 dem=sum(v[0] for v in ag.values());lack=sum(v[1] for v in ag.values())
 return {'demand_kg':str(dem),'unmet_kg':str(lack),'served_kg':str(dem-lack),'served_pct':float((dem-lack)*100/dem),
         'countries_unmet':sum(v[1]>0 for v in ag.values()),'countries_unmet_over1pct':sum(v[1]*100>v[0] for v in ag.values())}
# Source lock check from fixed repository
lock=json.loads(Path('source-lock.json').read_text()); chk=0
for r in lock['records']:
 f=S/r['path'].removeprefix('workspace/');b=f.read_bytes()
 if r['status']!='exact' or len(b)!=r['bytes'] or hashlib.sha256(b).hexdigest()!=r['sha256']:raise ValueError(r['path'])
 chk+=1
check('source records exact',chk,len(lock['records']))
# Country versions and ID sets
co=[r for f in sorted((S/'livs-country-specific-r01').glob('country-setting-*.tsv')) for r in tsv(str(f.relative_to(S)))]
ci=index(co,['country_id']);ids={k[0] for k in ci}
names={k[0]:v['name_candidate'] for k,v in ci.items()}
p0={k[0]:ir(v,'W130_population') for k,v in ci.items()}
p1={k[0]:ir(v,'P1_total') for k,v in ci.items()}
check('177 country IDs',len(ci),177)
check('P0 global population',sum(p0.values()),500000000)
check('P1 global population',sum(p1.values()),500000000)
check('P1 global urban',sum(ir(r,'P1_urban') for r in co),350000000)
check('P1 urban+rural totals',sum(ir(r,'P1_urban')+ir(r,'P1_rural')==ir(r,'P1_total') for r in co),177)
check('no country marked formal',sum(r['formal_country']!='未採用' for r in co),0)
econ=tsv('livs-economy-r01/177-country-economy-candidates.tsv');ei=index(econ,['country_id'])
check('economy ID coverage',sorted(k[0] for k in ei),sorted(ids))
check('economy P0 country matches',sum(ir(r,'population_P0')==p0[r['country_id']] for r in econ),177)
check('economy name country matches',sum(r['name']==names[r['country_id']] for r in econ),177)
check('economy P0 urban',sum(ir(r,'urban_P0') for r in econ),350000000)
check('economy base employment',sum(ir(r,'employment_target') for r in econ),245000000)
check('economy unverified',sum(yes(r,'actual_economy_verified') or yes(r,'actual_currency_verified') for r in econ),0)
ed=tsv('livs-economy-r01/531-supply-demand-diagnostics.tsv');edi=index(ed,['scenario','country_id'])
check('economy 3 x 177 records',len(edi),531)
check('economy food formula rows',sum(ir(r,'annual_food_meals_required')==p0[r['country_id']]*1095 for r in ed),531)
check('economy aspiration stock quantities not confirmed',sum(any(yes(r,k) for k in ['actual_food_output_verified','actual_water_verified','actual_energy_verified','actual_transport_verified']) for r in ed),0)
prod=tsv('livs-production-logistics-r01/708-country-production-summary.tsv');pi=index(prod,['scenario','country_id'])
water=tsv('livs-production-logistics-r01/708-water-budget-sensitivities.tsv');wi=index(water,['scenario','country_id'])
check('upstream production 4 scenarios',len(pi),708);check('upstream water 4 scenarios',len(wi),708)
check('production P0 matches',sum(ir(r,'population_P0')==p0[r['country_id']] for r in prod),708)
check('production actual=false',sum(yes(r,'actual_supply') for r in prod),0)
check('water actual=false',sum(yes(r,'actual_water_supply') or yes(r,'actual_rainfall_verified') for r in water),0)
# 365-day natural input: both legacy calendar-based proxy and newer unqualified physical candidates
month_lengths=[31,28,31,30,31,30,31,31,30,31,30,31]
months=tsv('livs-climate-food-365-r01/country-month-climate.tsv');mi=index(months,['scenario','country_id','month'])
annual=tsv('livs-climate-food-365-r01/country-annual-integration.tsv');ai=index(annual,['scenario','country_id'])
nat_scenarios=['NORMAL','DRY_HOT','WET_COOL']
check('legacy 365 climate month keys',len(mi),3*177*12)
check('legacy 365 climate missing keys',sum((sc,c,str(m)) not in mi for sc in nat_scenarios for c in ids for m in range(1,13)),0)
check('legacy 365 climate month days',sum(ir(r,'days')==month_lengths[ir(r,'month')-1] for r in months),6372)
check('legacy 365 climate flag',sum(yes(r,'actual_climate') for r in months),0)
check('legacy annual P0',sum(ir(r,'population_P0')==p0[r['country_id']] for r in annual),531)
check('legacy annual supply flag',sum(yes(r,'actual_supply') for r in annual),0)
physical=tsv('livs-physical-climate-r02/RADIATIVE75-country-annual.tsv');phi=index(physical,['country_id'])
check('physical candidate 177-country keys',sorted(k[0] for k in phi),sorted(ids))
check('qualified physical 177-country keys',sum(yes(r,'qualified') for r in physical),0)
# annual and daily outcomes have independent product/version and units, never add together.
overlay=tsv('livs-minashiro-south-r02/177-country-overlay-food-outcomes.tsv');oi=index(overlay,['scenario','country_id','commodity'])
food=tsv('livs-priority-protein-r01/all-country-daily-food-outcomes.tsv');fi=index(food,['scenario','country_id','commodity'])
no='PRIORITY_TRADE_NO_NEW_SOURCE';yeswater='PRIORITY_TRADE_WATER25';food_sc=[no,yeswater]
grams={'staple':110,'pulse':25,'oil':8,'animal':45,'produce':160};check('basket g/meal',sum(grams.values()),348)
check('food 2x177x5',len(fi),1770)
check('food all exact keys',sum((sc,c,g) not in fi for sc in food_sc for c in ids for g in grams),0)
check('food actual flag',sum(yes(r,'actual_delivery') for r in food),0)
check('food demand=consumed+unmet',sum(ir(r,'demand_kg')==ir(r,'consumed_kg')+ir(r,'unmet_kg') for r in food),1770)
check('food rows P0 basket formula <1 kg round',sum(abs(D(r['demand_kg'])-D(p0[r['country_id']]*1095*grams[r['commodity']])/1000)<1 for r in food),1770)
check('annual overlay ID keys',len(oi),1770)
check('annual overlay actual flag',sum(yes(r,'actual_delivery') for r in overlay),0)
# Exact ledger world totals and row sums.
world=tsv('livs-priority-protein-r01/world-comparison.tsv');wsi=index(world,['scenario'])
ledger_facts={}
for sc in food_sc:
 r=wsi[sc,];a=[x for x in food if x['scenario']==sc]
 for fld,key in [('demand_kg','demand'),('consumed_kg','consumed'),('unmet_kg','unmet'),('production_kg','production'),('expired_kg','expired'),('overflow_kg','overflow'),('transport_loss_kg','transport_loss'),('process_loss_kg','process_loss'),('sent_kg','sent'),('received_kg','received'),('closing_stock_kg','closing_stock_kg'),('closing_in_transit_kg','closing_transit_kg')]:
  check(sc+' country sum '+fld,sum(ir(x,fld) for x in a),ir(r,key))
 vin=sum(ir(r,x) for x in ('production','opening_stock_kg','opening_transit_kg','opening_processing_kg'))
 vout=sum(ir(r,x) for x in ('consumed','expired','overflow','travel_expired','transport_loss','process_loss','closing_stock_kg','closing_transit_kg','closing_processing_kg'))
 check(sc+' integer mass balance',vin-vout,0)
 st=stats_country(group_out(a));check(sc+' country shortage count',st['countries_unmet'],ir(r,'unmet_countries'));check(sc+' countries >1pct',st['countries_unmet_over1pct'],ir(r,'unmet_over1pct_countries'))
 st['ledger_input_kg']=vin;st['ledger_output_kg']=vout;st['production_kg']=ir(r,'production');st['transport_loss_kg']=ir(r,'transport_loss');st['max_lead_world_days']=ir(r,'maximum_lead_world_days')
 st['by_commodity']={g:stats_country(group_out([x for x in a if x['commodity']==g])) for g in grams}
 ledger_facts[sc]=st
baseline=[r for r in food if r['scenario']==no]
case_no=tsv('livs-priority-protein-r01/case-PRIORITY_TRADE_NO_NEW_SOURCE/country-daily-food-outcomes.tsv')
check('no-new-source individual package matches merged',index(case_no,['country_id','commodity'])==index(baseline,['country_id','commodity']),True)
week=tsv('livs-priority-protein-r01/case-PRIORITY_TRADE_NO_NEW_SOURCE/weekly-food-outcomes.tsv')
check('53 weeks x five foods',len(index(week,['week','commodity'])),265)
check('weekly shortage sums to annual',sum(ir(r,'unmet_kg') for r in week),ir(wsi[no,],'unmet'))
weeks=collections.defaultdict(int)
for r in week:weeks[ir(r,'week')]+=ir(r,'unmet_kg')
# Existing alternate population P1 stress: keep per-country per-commodity
# consumed quantities pinned, not moving/reallocating stocks; exact source demand
# + exact rational (P1-P0)*1095*g/1000, so global demand total remains fixed.
stress=[]
for c in sorted(ids):
 for g,m in grams.items():
  r=fi[no,c,g];d0=D(r['demand_kg']);delkg=D((p1[c]-p0[c])*1095*m)/1000;d1=d0+delkg
  supply=D(r['consumed_kg']);served=min(d1,supply);gap=d1-served;stranded=max(D(0),supply-d1)
  assert min(d1,served,gap,stranded)>=0
  stress.append({'country_id':c,'name':names[c],'commodity':g,'P0_population':p0[c],'P1_population_sensitivity':p1[c],
                 'P0_demand_kg':str(d0),'P0_consumed_kg':str(supply),'P0_unmet_kg':r['unmet_kg'],
                 'delta_demand_kg':str(delkg),'P1_candidate_demand_kg':str(d1),'fixed_P0_delivery_cap_served_kg':str(served),'P1_frozen_supply_unmet_kg':str(gap),
                 'P1_outside_need_kg':str(stranded),'actual_supply':'False'})
check('population stress global net demand shift exactly zero',str(sum(D(r['delta_demand_kg']) for r in stress).normalize()),'0')
check('population stress fixed availability conservation',str(sum(D(r['fixed_P0_delivery_cap_served_kg'])+D(r['P1_outside_need_kg'])-D(r['P0_consumed_kg']) for r in stress).normalize()),'0')
stress_ag=group_out(stress,demand='P1_candidate_demand_kg',unmet='P1_frozen_supply_unmet_kg')
base_ag=group_out(baseline);water_ag=group_out([r for r in food if r['scenario']==yeswater])
stress_stats=stats_country(stress_ag);stress_stats['outside_need_not_reassigned_kg']=str(sum(D(r['P1_outside_need_kg']) for r in stress));stress_stats['net_moved_people_if_P1_selected']=sum(abs(p0[c]-p1[c]) for c in ids)//2
stress_stats['country_count_changed']=sum(p0[c]!=p1[c] for c in ids)
stress_stats['top_unmet']=[{'country_id':c,'name':names[c],'unmet_kg':str(v[1])} for c,v in sorted(stress_ag.items(),key=lambda j:-j[1][1])[:10]]
# Existing no-new-source -> WATER25 comparison by country. Not additive and not causal isolated.
shift=[]
for c in sorted(ids):
 shift.append({'country_id':c,'name':names[c],'no_new_source_gap_kg':str(base_ag[c][1]),'water25_gap_kg':str(water_ag[c][1]),'water25_minus_no_new_source_gap_kg':str(water_ag[c][1]-base_ag[c][1])})
# Earlier annual route throughput sensitivity: tonnes and kg kept separate.
overlay_stats={}
for sc in ['CONDITIONAL_OPEN_TARGET','CONDITIONAL_HALF_THROUGHPUT']:
 b=[r for r in overlay if r['scenario']==sc];d=collections.defaultdict(int)
 for r in b:d[r['country_id']]+=ir(r,'unmet_t')
 overlay_stats[sc]={'unmet_t':sum(d.values()),'countries_with_unmet':{k:v for k,v in sorted(d.items()) if v},'actual_delivery':False}
legacy_climate_stats={}
for sc in nat_scenarios:
 b=[r for r in annual if r['scenario']==sc];wg=sum(num(r['water_domestic_industry_unmet_m3']) for r in b);ig=sum(num(r['irrigation_unmet_m3']) for r in b)
 legacy_climate_stats[sc]={'domestic_industry_gap_m3':str(wg),'domestic_industry_gap_countries':sum(num(r['water_domestic_industry_unmet_m3'])>0 for r in b),'irrigation_gap_m3':str(ig),'irrigation_gap_countries':sum(num(r['irrigation_unmet_m3'])>0 for r in b),'local_food_kg':sum(ir(r,'annual_local_food_kg') for r in b),'actual_supply':False}
# South Nagi remains an N08 subregion and not a second population operator.
islands=tsv('livs-minashiro-south-r02/island-design.tsv');isl_food=tsv('livs-minashiro-south-r02/island-cargo-targets.tsv');isl_water=tsv('livs-minashiro-south-r02/water-resilience.tsv')
ili=index(isl_food,['island'])
iaudit=j('livs-minashiro-south-r02/audit.json')
check('South Nagi adopted subregion people',sum(ir(r,'population') for r in islands),120000)
check('N08 partition exact',iaudit['N08_other_population']+iaudit['population'],p0['N08'])
check('N08 present only once in base population',sum(p0.values()),500000000)
check('South Nagi town/transport capacity unverified',sum(yes(r,'actual_capacity') or yes(r,'actual_throughput') for r in isl_food),0)
check('South Nagi water source unverified',sum(yes(r,'actual_source') for r in isl_water),0)
island_stress=[]
# Existing water-resilience holds candidate module effective 850 m3/day in N-1.
# Additional stress: one more unavailable module, 90 candidate days zero rain,
# start at existing storage target; no import and no refill beyond installed assumed output.
for r in [x for x in isl_water if x['profile']=='nominal']:
 c=r['island'];dem=num(r['demand_m3_day']);nminus1=num(r['N_minus_1_supply_m3_day']);module=nminus1/(ir(r,'design_1000m3d_modules')-1);storage=num(r['storage_14d_m3'])
 for lost in [1,2,3]:
  out=max(D(0),nminus1-(lost-1)*module);stock=storage;unmet=D(0)
  for day in range(90):
   use=min(stock+out,dem);unmet+=dem-use;stock=min(storage,stock+out-use)
  closed= max(D(0),(dem-out)*90-storage);assert unmet==closed
  island_stress.append({'island':c,'lost_modules_sensitivity':lost,'assumed_effective_module_m3_per_day':str(module),'zero_rain_days':90,'demand_m3_day':str(dem),'conditional_output_m3_day':str(out),'opening_storage_m3':str(storage),'closing_storage_m3':str(stock),'unmet_m3':str(unmet),'actual_source':'False'})
 check(c+' source N-1 90d deficit',island_stress[-3]['unmet_m3'].split('.')[0],r['zero_rain_90d_deficit_m3'])
# Additional independent island cargo sensitivity at published 50 t trip:
# use stated 14-day target stock and daily scheduled cargo trips; count loss of one
# departure slot per day for 90 days. This is deliberate synthetic disruption.
island_cargo_stress=[]
for r in isl_food:
 dem=num(r['cargo_food_t_per_world_day']);cap0=D(ir(r,'food_cargo_50t_trips_per_world_day')*50);stock0=num(r['food_stock_14d_t'])
 for lost in [0,1]:
  out=max(D(0),cap0-50*lost);stock=stock0;unmet=D(0)
  for day in range(90):
   used=min(stock+out,dem);unmet+=dem-used;stock=min(stock0,stock+out-used)
  assert unmet==max(D(0),(dem-out)*90-stock0)
  island_cargo_stress.append({'island':r['island'],'lost_50t_daily_slot':lost,'world_days':90,'demand_t_per_day':str(dem),'candidate_cargo_t_per_day':str(out),'opening_stock_t':str(stock0),'closing_stock_t':str(stock),'unmet_t':str(unmet),'actual_supply':'False'})
# Country-level join with all dependency keys explicit; RADIATIVE75 is not qualified.
coverage=[]
for c in sorted(ids):
 a=ai['NORMAL',c];b=ai['DRY_HOT',c];q=phi[c,];e=ei[c,];t=pi['TARGET',c]
 coverage.append({'country_id':c,'name':names[c],'P0_W130_population':p0[c],'P1_population_alternative':p1[c],'P0_urban':e['urban_P0'],
    'P1_change_people':p1[c]-p0[c],'economy_employment_design_people':e['employment_target'],'economy_currency_id':e['local_currency_id'],
    'economy_currency_verified':e['actual_currency_verified'],'production_TARGET_T6_unresolved':t['T6_unresolved'],
    'legacy_normal_precip_mm':a['annual_precip_mm'],'legacy_dry_hot_precip_mm':b['annual_precip_mm'],
    'legacy_normal_domestic_water_unmet_m3':a['water_domestic_industry_unmet_m3'],'legacy_normal_irrigation_unmet_m3':a['irrigation_unmet_m3'],
    'physical_RADIATIVE75_rain_mm':q['rain_mm'],'physical_RADIATIVE75_qualified':q['qualified'],
    'monthly_legacy_rows':sum((sc,c,str(m)) in mi for sc in nat_scenarios for m in range(1,13)),
    'qualified_forcing_rows':0,'annual_food_overlay_unit':'t','latest_food_unit':'kg','latest_food_records':10,
    'no_new_source_demand_kg':str(base_ag[c][0]),'no_new_source_unmet_kg':str(base_ag[c][1]),
    'water25_unmet_kg':str(water_ag[c][1]),'P1_fixed_delivery_stress_unmet_kg':str(stress_ag[c][1]),
    'N08_subregion_not_additive':c=='N08','actual_supply':'False','F06_qualified_forcing':'BLOCKED','runtime_delivery':'NOT_TESTED'})
# Country repair priority: preserve national and commodity detail, no supplies added.
priority=sorted(base_ag.items(),key=lambda k:-k[1][1])
top=[]
for c,v in priority[:20]:
 top.append({'country_id':c,'name':names[c],'demand_kg':str(v[0]),'gap_kg':str(v[1]),'gap_pct':round(float(v[1]*100/v[0]),6),'global_gap_share_pct':round(float(v[1]*100/sum(x[1] for x in base_ag.values())),6),
       **{g+'_gap_kg':fi[no,c,g]['unmet_kg'] for g in grams},'water25_gap_kg':str(water_ag[c][1]),'P1_frozen_supply_gap_kg':str(stress_ag[c][1])})
# Negative controls: demonstrate gate refusal if candidate mistakenly promoted, duplicate key or missing quantity.
def can_recalculate_as_qualified(revision,qualified,unit,months_count,status,resolved_source_key):
 return revision=='R02_NAGI_ADOPTED' and qualified is True and unit=='mm_world_month' and months_count==12 and status=='QUALIFIED' and bool(resolved_source_key)
check('negative unqualified climate may not recalc',can_recalculate_as_qualified('R02_NAGI_ADOPTED',False,'mm_world_month',12,'CANDIDATE','N03:basin'),False)
check('negative wrong unit may not recalc',can_recalculate_as_qualified('R02_NAGI_ADOPTED',True,'m3_world_month',12,'QUALIFIED','N03:basin'),False)
check('negative missing month may not recalc',can_recalculate_as_qualified('R02_NAGI_ADOPTED',True,'mm_world_month',11,'QUALIFIED','N03:basin'),False)
check('negative wrong revision may not recalc',can_recalculate_as_qualified('W108_OLD',True,'mm_world_month',12,'QUALIFIED','N03:basin'),False)
check('negative unbound source may not recalc',can_recalculate_as_qualified('R02_NAGI_ADOPTED',True,'mm_world_month',12,'QUALIFIED',''),False)
check('positive synthetic complete gate shape only',can_recalculate_as_qualified('R02_NAGI_ADOPTED',True,'mm_world_month',12,'QUALIFIED','synthetic-only'),True)
write_tsv('country-dependency-177.tsv',coverage);write_tsv('P1-fixed-delivery-stress-885.tsv',stress);write_tsv('priority-shortage-top20.tsv',top);write_tsv('water25-country-comparison.tsv',shift);write_tsv('south-nagi-water-90day-stress.tsv',island_stress);write_tsv('south-nagi-cargo-90day-stress.tsv',island_cargo_stress)
result={'source_commit':lock['commit'],'source_exact_records':chk,'P0_people':sum(p0.values()),'P1_people_candidate':sum(p1.values()),'food_basket_g_per_meal':grams,
 'consumed_food_candidate_world':ledger_facts,
 'water25_sensitivity':{'global_unmet_change_kg':int(wsi[yeswater,]['unmet'])-int(wsi[no,]['unmet']),
 'country_improved':sum(D(r['water25_minus_no_new_source_gap_kg'])<0 for r in shift),'country_worsened':sum(D(r['water25_minus_no_new_source_gap_kg'])>0 for r in shift),'country_unchanged':sum(D(r['water25_minus_no_new_source_gap_kg'])==0 for r in shift),
 'extra_source_candidate_m3_year':next(r['focus_additional_source_m3'] for r in tsv('livs-priority-protein-r01/priority-world-replay-input-summary.tsv') if r['scenario']==yeswater),'actual_source':False},
 'earlier_annual_overlay_candidate':overlay_stats,'earlier_365_climate_candidate':legacy_climate_stats,
 'P1_fixed_P0_deliveries_sensitivity':stress_stats,'weekly_top5_unmet_kg': sorted(weeks.items(),key=lambda x:-x[1])[:5],
 'top_2_world_gap_share_pct':float(sum(v[1] for c,v in priority[:2])*100/sum(v[1] for c,v in priority)),
 'south_nagi':{'population_already_inside_N08':120000,'N08_P0':p0['N08'],'N08_other_population':iaudit['N08_other_population'],'world_population_unchanged':True,'candidate_island_food_t_year':str(sum(num(r['food_t_year']) for r in isl_food))},
 'qualified_global_forcing_rows':0,'actual_supply_verified_countries':0,'production_authorization':False,
 'checks_count':len(checks),'checks_passed':sum(c['pass'] for c in checks),'checks':checks}
json_out('audit-results.json',result)
print('PASS',len(checks),'assertion groups; countries',len(coverage),'food stress rows',len(stress))
print(json.dumps({'baseline':result['consumed_food_candidate_world'][no],'P1_fixed':stress_stats,'annual_overlay':overlay_stats,'legacy_climate':legacy_climate_stats,'top2_concentration_pct':result['top_2_world_gap_share_pct']},indent=2,ensure_ascii=False))
