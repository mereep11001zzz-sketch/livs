from pathlib import Path
import csv,json,math,collections as C
from fractions import Fraction as F
P=Path(__file__).parent
def t(n):return list(csv.DictReader((P/n).open(),delimiter='\t'))
def wr(p,r):
 with (P/p).open('w',encoding='utf8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(r[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(r)
S=json.loads((P/'physical-profiles.json').read_text());specs={x['id']:x for x in S['logistics']['scenarios']}
# Design-only cycle assumptions: physical motion at 1x; 24 in-world hours = 185 real minutes.
# No teleportation, overnight asset relocation, or real transport verification.
day_h=F(185,60);truck_speed=F(70);ship_speed=F(25);avail=F(85,100)
out=[];co=C.defaultdict(lambda:{'truck':0,'ship':0,'terminal_nonfood':0})
g={}
for grade in ('grade06','grade12'):
 g[grade]={f"L-{x['country_a']}-{x['country_b']}":x for x in t(grade+'-borders.tsv') if x['path_found']=='1'}
 for dep in (0,30):g[grade].update({f"S{dep}-{x['country_a']}-{x['country_b']}":x for x in t(f'{grade}-sea{dep}.tsv')})
for x in t('trade-edge-capacity-scenarios.tsv'):
 sc=x['logistics_scenario'];sp=specs[sc];ton=int(x['used_t'])
 if ton==0:continue
 route=g[sp['grade']][x['edge_id']];payload=sp.get('truck_t',20);ship_payload=sp.get('ship_t',15000 if sp['production']=='TARGET' or sp['production']=='HIGH' else 4000)
 if x['mode']=='land':
  truck_legs=F(ton,365*payload);landcycle=2*(F(route['distance_km'])/truck_speed+F(1,2));marinecycle=F(0);ship_legs=F(0)
  trucks=math.ceil(truck_legs*landcycle/(day_h*avail));ships=0
 else:
  # Land feeders from both seat proxies to coast; two separate vehicle cycles.
  truck_legs=F(ton,365*payload)
  landcycle=2*(F(route['land_feeder_a_km'])/truck_speed+F(1,2))+2*(F(route['land_feeder_b_km'])/truck_speed+F(1,2))
  # One hour loading/unloading in each port as an assumption, then round-trip.
  marinecycle=2*(F(route['sea_distance_km'])/ship_speed+2)
  ship_legs=F(ton,365*ship_payload)
  trucks=math.ceil(truck_legs*landcycle/(day_h*avail));ships=math.ceil(ship_legs*marinecycle/(day_h*avail))
 assert trucks>=0 and ships>=0
 out.append(dict(logistics_scenario=sc,edge_id=x['edge_id'],mode=x['mode'],country_a=x['country_a'],country_b=x['country_b'],annual_food_shipment_t=ton,world_day_real_h=round(float(day_h),6),truck_speed_physical_kmh=70,ship_speed_physical_kmh=25,truck_payload_t=payload,ship_payload_t=ship_payload,truck_roundtrip_cycle_real_h=round(float(landcycle),6),ship_roundtrip_cycle_real_h=round(float(marinecycle),6),average_truck_loads_per_world_day=round(float(truck_legs),6),average_ship_loads_per_world_day=round(float(ship_legs),6),dedicated_trucks_min_proxy=trucks,dedicated_ships_min_proxy=ships,actual_vehicle_fleet_verified=False,actual_schedule_verified=False))
 # dedicated fleets per route counted once (not national ownership)
 co[sc]['truck']+=trucks;co[sc]['ship']+=ships
wr('used-route-physical-fleet-sizing.tsv',out)
mat=t('3540-material-demand-candidates.tsv');pwr={x['country_id']:x for x in t('708-generation-capacity-targets.tsv') if x['scenario']=='TARGET'}
store=t('3540-storage-capacity-targets.tsv');term={x['country_id']:x for x in t('1062-country-terminal-capacity-scenarios.tsv') if x['logistics_scenario']=='TARGET_SHARED_FREIGHT'}
mr=[]
for c in sorted(term):
 x=[y for y in mat if y['country_id']==c and y['scenario']=='TARGET']
 w=[y for y in store if y['country_id']==c and y['scenario']=='TARGET']
 demand_t=math.ceil(sum(int(y['annual_material_demand_kg']) for y in x)/1000)
 virgin_t=math.ceil(sum(int(y['virgin_raw_input_kg']) for y in x)/1000)
 rec=math.ceil(sum(int(y['collection_required_kg_for_recovery_target']) for y in x)/1000)
 proc=sum(int(y['conditional_processing_kWh']) for y in x)
 reserve=int(term[c]['nonfood_reserved_t'])
 cold=sum(int(y['gross_warehouse_volume_m3']) for y in w if y['cold_required']=='True')
 # Cold warehouse operation sensitivity: 0.10 kWh per gross m3 per world day (no actual energy performance).
 cold_kwh=math.ceil(F(cold*365,10))
 mr.append(dict(country_id=c,annual_material_demand_t=demand_t,virgin_raw_input_target_t=virgin_t,recovery_collection_target_t=rec,annual_material_processing_kWh_target=proc,industry_equipment_kWh_proxy=pwr[c]['industry_increment_kWh'],additional_processing_if_not_included_kWh=max(0,math.ceil(proc-float(pwr[c]['industry_increment_kWh']))),annual_nonfood_terminal_reserve_t=reserve,all_material_imports_stress_exceeds_reserved_terminal=demand_t>reserve,food_cold_storage_gross_m3=cold,cold_storage_kWh_sensitivity=cold_kwh,actual_material_supply_verified=False,actual_cold_chain_verified=False))
wr('177-material-and-cold-chain-logistics-targets.tsv',mr)
# Annual water budget does not prove dry-season continuity. 90-day storage target if
# no new collection in window; 80% of yearly irrigation occurs in a 120-day crop window.
season=[]
for x in t('708-water-budget-sensitivities.tsv'):
 if x['scenario']!='TARGET':continue
 muni=F(x['municipal_gross_required_m3']);ind=F(x['industrial_required_m3']);ir=F(x['irrigation_used_m3'])
 dry=(muni+ind)*90/365+ir*F(8,10)*90/120
 reservoir=math.ceil(dry*100/90) # 10% storage loss and reserve sensitivity
 season.append(dict(country_id=x['country_id'],dry_period_world_days=90,annual_capture_proxy_m3=x['local_capture_m3'],dry_period_municipal_industrial_m3=round(float((muni+ind)*90/365),6),dry_period_irrigation_m3=round(float(ir*F(8,10)*90/120),6),minimum_storage_volume_m3_if_no_new_capture=reservoir,reservoir_site_verified=False,seasonal_water_yield_verified=False))
wr('177-dry-season-water-storage-targets.tsv',season)
summary={sc:dict(dedicated_truck_proxy=z['truck'],dedicated_ship_proxy=z['ship']) for sc,z in sorted(co.items())}
summary['target_material_import_stress_countries']=sum(x['all_material_imports_stress_exceeds_reserved_terminal'] for x in mr)
summary['target_industry_processing_energy_gap_sensitivity_countries']=sum(x['additional_processing_if_not_included_kWh']>0 for x in mr)
summary['target_world_cold_storage_m3']=sum(x['food_cold_storage_gross_m3'] for x in mr)
summary['target_world_cold_energy_kWh']=sum(x['cold_storage_kWh_sensitivity'] for x in mr)
summary['target_dry_season_storage_m3']=sum(x['minimum_storage_volume_m3_if_no_new_capture'] for x in season)
summary['actual_fleet_verified']=False
(P/'fleet-summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n');print((P/'fleet-summary.json').read_text())
