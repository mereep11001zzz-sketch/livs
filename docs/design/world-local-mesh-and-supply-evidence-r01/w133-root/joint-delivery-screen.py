"""Arithmetic delivery lower bound on actual candidate network screen, not road/pipe design."""
import csv,json,math,hashlib
from pathlib import Path
P=Path(__file__).resolve().parent;W=P.parent
paths={'water':W/'w133-water/annual-other-source-bounds.csv','corridors':W/'w133-transport/corridor-screen.csv','food':W/'w133-transport/imports-throughput.csv','storage':W/'w133-water/storage-outage-14d.csv'}
def read(p):return list(csv.DictReader(open(p)))
aw=read(paths['water']);route=read(paths['corridors']);food=read(paths['food']);storage=read(paths['storage'])
results=[];checks=[]
def ck(name,v):checks.append({'id':name,'pass':bool(v)});assert v,name
for cid in ['P143','P144','P145','P146','P147']:
    raw=next(x for x in aw if x['country_id']==cid and x['time_mapping']=='HYPOTHETICAL_14_WORLD_DAYS' and float(x['capture_fraction'])==1 and float(x['drought_fraction'])==1)
    gross=float(raw['gross_demand_m3'])/56
    bound=float(raw['minimum_daily_other_source_m3'])
    f=next(x for x in food if x['country_id']==cid and x['nominal_equivalents_per_delivery']=='5000')
    meal=int(f['meal_equivalent_daily'])
    food_n=math.ceil(meal/5000)
    ck(cid+' food slot arithmetic agrees',food_n==int(f['required_delivery_count']))
    ck(cid+' nonnegative bound within gross demand',0<=bound<=gross)
    rr=[x for x in route if x['country_id']==cid and x['threshold_pct']=='6' and x['status']=='geometry_corridor_only']
    main=max(rr,key=lambda x:int(x['component_size'])) if rr else None
    dist=float(main['distance_km']) if main else None
    # 1 delivery slot may carry either 5000 food-equivalents or 20 cubic m water
    # purely hypothetical units; no physical truck weight, actual roads or permission inferred.
    for scenario,road_water in [('pipeline_all_other_source',0),('road_annual_lower_bound',bound),('road_half_daily_gross_outage',gross/2),('road_all_daily_gross_outage',gross)]:
        water_n=math.ceil(road_water/20)
        total=food_n+water_n
        results.append({'country_id':cid,'scenario':scenario,'food_equivalents_per_day':meal,'food_slot_5000_equiv':food_n,'road_water_m3_day':road_water,'water_slot_20m3':water_n,'combined_delivery_slots':total,
                        'candidate_nearest_main_hub':main['nearest_hub'] if main else None,'one_way_coarse_km':dist,
                        'illustrative_roundtrip_slot_km':2*dist*total if main else None,
                        'actual_capacity':None,'actual_road':None,'actual_source':None,'status':'arithmetic lower-bound/conditional reference only'})
    ck(cid+' simulated actual capacities blank',all(not x['actual_capacity'] for x in aw if x['country_id']==cid))
    ck(cid+' simulated route capacity blank',all(not x['actual_capacity'] and not x['boundary_permission'] for x in rr))
ck('P147 annual lower bound positive',next(x['road_water_m3_day'] for x in results if x['country_id']=='P147' and x['scenario']=='road_annual_lower_bound')>0)
ck('P147 road full outage larger than pipeline-only',next(x['combined_delivery_slots'] for x in results if x['country_id']=='P147' and x['scenario']=='road_all_daily_gross_outage')>next(x['combined_delivery_slots'] for x in results if x['country_id']=='P147' and x['scenario']=='pipeline_all_other_source'))
out={'scope':'hypothetical shared delivery-slot arithmetic only','source_sha256':{k:hashlib.sha256(p.read_bytes()).hexdigest() for k,p in paths.items()},'results':results,'tests':checks,'passed':len(checks),'limitations':['W109 old modeled runoff not recoupled to Hstrict or actual water supply','14 world-day mapping hypothetical','food proxy area residual not measured meal mass, external vendor or route','5000 meal-equivalents and 20m3 nominal slots assumed and mutually exclusive, not vehicle specifications','single largest component route bound hypothetical, other components, source and destination not chosen','round-trip distance not actual road/time/capacity, legal cross-border access unverified','pipeline case assumes external sources delivered separately, no actual pipe']}
(P/'joint-delivery-results.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
with open(P/'joint-delivery-screen.csv','w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(results[0]));w.writeheader();w.writerows(results)
print(len(checks),'checks')
print(*[x for x in results if x['country_id']=='P147'],sep='\n')
