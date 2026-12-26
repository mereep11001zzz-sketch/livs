import csv,json,math,collections,hashlib
from pathlib import Path
import numpy as np
D=Path(__file__).resolve().parent
def read(p):return json.loads((D.parent/p).read_text())
def put(n,x):(D/n).write_text(json.dumps(x,ensure_ascii=False,separators=(',',':'))+'\n')
atlas=read('world-borders-r01/atlas-review.json')['id_grid_index']
a=np.load(D.parent/'world-minashiro-r01/effective-atlas-candidate.npz')['territorial_index'];H,W=a.shape
r=np.load(D.parent/'world-resources-r01/resources-candidate.npz')
soil=np.load(D.parent/'world-soil-r01/soil-candidate.npz')
cl=np.load(D.parent/'world-climate-fronts-r01/balanced/climate-candidate.npz')
n=np.load(D.parent/'world-minashiro-r01/nature-patch.npz')
y0,y1,x0,x1=n['crop'];sl=(slice(y0,y1),slice(x0,x1))
flags={k:r[k].astype(bool) for k in ['rainfed','water_limited','forest_potential','grazing_potential','coast_near','irrigation_context']}
for k,z in flags.items():z[sl]=n[k].astype(bool)
water=r['water_overlay']>0;water[sl]=n['water_overlay']>0
root=soil['root_depth_m'].copy();root[sl]=n['root_depth_m']
stone=soil['stone_fraction'].copy();stone[sl]=n['stone_fraction']
capacity=soil['capacity_mm'].copy();capacity[sl]=n['soil_capacity_mm']
terrain=r['terrain_eligible'].astype(bool);terrain[sl]=n['island_mask']&(n['slope']<.07)
temp=np.repeat(np.repeat(cl['temperature'].astype(np.float32),5,axis=1),5,axis=2)
# Apply effective island climate only for Minashiro and its corrected footprint.
for s in range(4):
 m=n['island_mask'];temp[s][sl][m]=n['temperature_seasonal_C'][s][m]
hubs=list(csv.DictReader(open(D.parent/'world-cities-r01/urban-centers.tsv'),delimiter='\t'))
cities={r['hub_id']:r for r in hubs}
dem={x['country_id']:x for x in csv.DictReader(open(D.parent/'world-business-generation-r01/national-demand-envelopes.tsv'),delimiter='\t')}
countries=list(csv.DictReader(open(D.parent/'world-cities-r01/countries.tsv'),delimiter='\t'))
u=read('world-utilities-r01/utility-zone-candidates.json')
# No land conversion: conservative design check holds forest potential, water overlays and known urban anchors aside.
excluded_city=np.zeros(a.shape,bool)
for s in hubs:
 y,x=divmod(int(s['cell_id']),W)
 for yy in range(max(0,y-1),min(H,y+2)):excluded_city[yy,[(x-1)%W,x,(x+1)%W]]=True
valid=(a>0)&(a<173)&terrain&~water&~flags['forest_potential']&~excluded_city
crop=valid&flags['rainfed']&~flags['water_limited']&(root>=.30)&(stone<=.65)&(capacity>=30)
bands=lambda lo,hi:((temp>=lo)&(temp<=hi)).sum(axis=0)
# These broad thermal screens are fictional crop-family candidates, not agronomic thresholds of a real variety.
masks=[crop&(bands(8,25)>=1),
       crop&(bands(17,32)>=1),
       crop&(bands(10,28)>=1)&(root>=.40),
       crop&(bands(12,30)>=1)&(capacity>=50),
       crop&(bands(15,31)>=2)&(root>=.65)&(capacity>=65),
       valid&flags['grazing_potential']&(bands(5,33)>=1)&~flags['water_limited']]
names=['cool_grain','warm_grain','root_crop','vegetables_pulses','orchard','pasture']
# Potential crop screens may overlap, but reserved candidate cells must be exclusive.
bits=np.zeros(a.shape,np.uint8)
for i,m in enumerate(masks):bits|=(m.astype(np.uint8)<<i)
eligible=bits>0
# Sensitivity only: forest potential is not measured forest cover. Do not allocate any of this layer; survey actual land-cover/rights before expanding.
forest_base=(a>0)&(a<173)&terrain&~water&flags['forest_potential']&~excluded_city
forest_crop=forest_base&flags['rainfed']&~flags['water_limited']&(root>=.30)&(stone<=.65)&(capacity>=30)&(bands(8,32)>=1)
forest_review=forest_crop|(forest_base&flags['grazing_potential']&(bands(5,33)>=1)&~flags['water_limited'])
# Illustrative planning scenario reserves <= 10% of eligible cells, never forces minimum in small territories.
# Larger suitability class diversity earns a share; preferences are not actual land use or yields.
assign=np.zeros(a.shape,np.uint8);flat=assign.ravel();bf=bits.ravel();territ=a.ravel()
# Deterministic score: soil rooting/water holding + local climate matching, no assumption of actual yield.
profiles=[]; cell_area=4*math.pi*1250**2/(H*W)
for c in countries:
 cid=c['id'];ci=atlas.index(cid);ids=np.flatnonzero((territ==ci)&(bf>0));limit=len(ids)//10
 avail=[int(np.count_nonzero((bf[ids]&(1<<i))!=0)) for i in range(6)]
 # weights combine variety and available land; retain at most limit cells total. A nonzero target not proof of production.
 weight=np.array([math.sqrt(x)*w for x,w in zip(avail,[1.15,1.15,.85,1.2,.8,.80])])
 if limit and weight.sum():
  frac=limit*weight/weight.sum();q=np.floor(frac).astype(int)
  for i in sorted(range(6),key=lambda i:(-(frac[i]-q[i]),i))[:limit-int(q.sum())]:q[i]+=1
 else:q=np.zeros(6,int)
 # Prefer least flexible land first, and soil water-holding/roots within eligibility. Unfilled quotas remain unallocated.
 for i in sorted(range(6),key=lambda i:(avail[i]/max(q[i],1),i)):
  local=ids[((bf[ids]&(1<<i))!=0)&(flat[ids]==0)]
  if not len(local) or not q[i]:continue
  # Sort by soil water holding then stable cell index; pasture favors cells with fewer crop alternatives.
  rootval=root.ravel()[local];cv=capacity.ravel()[local]
  if i==5:
   flexibility=np.array([int(v).bit_count() for v in bf[local]],np.float32)
   score=-flexibility*100+cv
  else:score=cv+40*rootval
  ordered=local[np.lexsort((local,-score))][:q[i]]
  flat[ordered]=i+1
 allocation=[int(np.count_nonzero(flat[ids]==i+1)) for i in range(6)]
 assert sum(allocation)<=limit and all(x<=y for x,y in zip(allocation,avail))
 landmask=(a==ci)
 coast=int(np.count_nonzero(landmask&flags['coast_near']));irri=int(np.count_nonzero(landmask&flags['irrigation_context']&~water))
 d=dem[cid]
 profiles.append(dict(country_id=cid,country_ja=c['country_ja'],population=int(c['population']),food_meal_envelope_14d=int(d['grocery'])+int(d['diner']),grocery_meal_envelope_14d=int(d['grocery']),restaurant_meal_envelope_14d=int(d['diner']),potential_cells=dict(zip(names,avail)),unique_eligible_cells=len(ids),forest_context_survey_only_cells=int(np.count_nonzero(landmask&forest_review)),comparison_cap_cells=limit,allocated_candidate_cells=dict(zip(names,allocation)),allocated_area_km2=round(sum(allocation)*cell_area,3),unused_comparison_cap_cells=limit-sum(allocation),coastal_context_cells=coast,irrigation_review_context_cells=irri,fishery_direction='marine_stock_and_landing_survey' if coast else 'inland_habitat_or_trade_review',actual_crop_yield=None,actual_harvest_mass=None,actual_livestock_capacity=None,actual_fishery_stock=None,actual_import_supply=None,actual_food_adequacy_verified=False))
assert len(profiles)==172 and sum(q['food_meal_envelope_14d'] for q in profiles)==21000000000
assert np.count_nonzero(assign)==sum(sum(z['allocated_candidate_cells'].values()) for z in profiles)
assert not np.any((assign>0)&~valid)
for i,m in enumerate(masks):assert not np.any((assign==i+1)&~m)
np.savez_compressed(D/'food-land-comparison.npz',eligibility_bits=bits,exclusive_candidate_use=assign,forest_context_survey_only=forest_review)
# Preserve WORLD79 grocery & diner totals; split 528 W86 zones via exact integer allocation.
from fractions import Fraction
zones=[];by=collections.defaultdict(list)
for z in u:by[z['country_id']].append(z)
for c in countries:
 cid=c['id'];zs=by[cid];grocery=int(dem[cid]['grocery']);restaurant=int(dem[cid]['diner']);pop=int(c['population'])
 assert sum(z['population'] for z in zs)==pop
 # All zones demand 42 per capita in matched scenario; split grocery by national basket, restaurant residual.
 desired=[Fraction(grocery*z['population'],pop) for z in zs];g=[int(v) for v in desired]
 for i in sorted(range(len(zs)),key=lambda i:(-(desired[i]-g[i]),zs[i]['zone_id']))[:grocery-sum(g)]:g[i]+=1
 for z,v in zip(zs,g):
  total=42*z['population'];zones.append(dict(zone_id=z['zone_id'],country_id=cid,population=z['population'],grocery_meal_envelope_14d=v,restaurant_meal_envelope_14d=total-v,total_meal_envelope_14d=total,actual_meals_served=None,actual_inventory_verified=False))
 assert sum(x['restaurant_meal_envelope_14d'] for x in zones if x['country_id']==cid)==restaurant
put('country-food-candidates.json',profiles);put('food-demand-zones.json',zones)
# Transport references for supply-chain investigation only, keep cross jurisdictions explicit.
P={z['country_id']:z for z in profiles}
routes=[]
for typ,file in [('road','road-corridors.json'),('sea','sea-corridors.json')]:
 for q in read('world-transport-r01/'+file):
  a1,b1=q['from_country'],q['to_country'];f=P[a1];t=P[b1]
  routes.append(dict(id='FOOD-'+q['id'],transport_reference=q['id'],mode=typ,from_hub=q['from_hub'],to_hub=q['to_hub'],from_country=a1,to_country=b1,country_transit_review=q.get('crossed_territories',[a1,b1]),from_food_production_candidate_cells=sum(f['allocated_candidate_cells'].values()),to_food_production_candidate_cells=sum(t['allocated_candidate_cells'].values()),potential_direction='two_way_supply_review',requires_actual_production_orders_transport_cold_chain=True,actual_trade_verified=False))
put('food-logistics-review.json',routes)
review={'countries':172,'zones':len(zones),'population':sum(x['population'] for x in zones),'meal_demand_14d':sum(x['total_meal_envelope_14d'] for x in zones),'grocery_meal_envelope_14d':sum(x['grocery_meal_envelope_14d'] for x in zones),'restaurant_meal_envelope_14d':sum(x['restaurant_meal_envelope_14d'] for x in zones),'unique_eligible_cells':int(np.count_nonzero(eligible)),'exclusive_candidate_cells':int(np.count_nonzero(assign)),'comparison_cap_cells_total':sum(z['comparison_cap_cells'] for z in profiles),'allocated_area_km2':round(np.count_nonzero(assign)*cell_area,3),'by_crop':{name:int(np.count_nonzero(assign==i+1)) for i,name in enumerate(names)},'countries_with_candidate_allocation':sum(sum(z['allocated_candidate_cells'].values())>0 for z in profiles),'countries_with_no_candidate_allocation':sum(sum(z['allocated_candidate_cells'].values())==0 for z in profiles),'countries_no_allowed_eligible_cells':sum(z['unique_eligible_cells']==0 for z in profiles),'countries_positive_eligible_but_cap_zero':sum(z['unique_eligible_cells']>0 and z['comparison_cap_cells']==0 for z in profiles),'forest_context_survey_only_cells':int(np.count_nonzero(forest_review)),'logistics_reviews':len(routes),'actual_production_confirmed':0,'actual_food_adequacy_verified':0,'world_cell_area_km2':cell_area,'status':'fictional geographic and demand screen; not land use, actual yields, nutrition or food self-sufficiency'}
put('food-review.json',review);print(json.dumps(review,ensure_ascii=False,indent=2))
