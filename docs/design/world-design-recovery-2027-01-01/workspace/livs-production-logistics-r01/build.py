from pathlib import Path
import csv,json,hashlib,collections as C,math
from fractions import Fraction as F
P=Path(__file__).resolve().parent;B=P.parent
src={}
def read(p):
 b=(B/p).read_bytes();src[p]=hashlib.sha256(b).hexdigest();return b.decode('utf-8-sig')
def t(p,delim='\t'):return list(csv.DictReader(read(p).splitlines(),delimiter=delim))
def local(p):return list(csv.DictReader((P/p).open(encoding='utf8'),delimiter='\t'))
def idx(r,k='country_id'):
 d={x[k]:x for x in r};assert len(d)==len(r);return d
def wr(p,r):
 with (P/p).open('w',encoding='utf8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(r[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(r)
def frac(x):return F(str(x))
def bp(n,b):return n*b//10000
def ceilf(x):return math.ceil(x)
def floorf(x):return math.floor(x)
def r(x):return round(float(x),6)
S=json.loads((P/'physical-profiles.json').read_text());food=S['food'];scens=S['scenarios'];gen=S['generation']
E=idx(t('livs-economy-r01/177-country-economy-candidates.tsv'))
I=t('livs-economy-r01/6903-sector-employment-candidates.tsv')
D=t('livs-economy-r01/531-supply-demand-diagnostics.tsv')
Q=idx(t('livs-country-specific-r01/source/conditions.csv',','))
G=idx(t('livs-history-society-r05/geo-177-crosswalk.tsv'))
T=idx(t('livs-modern-geography-r01/country-terrain-177.tsv'))
R=idx(t('livs-region-seat-site-r01/177-region-ledger.tsv'))
U=idx(t('livs-region-seat-site-r01/8-unresolved-conditions.tsv'))
BORDER=t('livs-international-design-r01/bilateral-integrated-pairs.tsv')
TIME=json.loads(read('livs-time-adopted-r01/standard.json'))
assert len(E)==len(Q)==len(G)==len(T)==len(R)==177 and len(I)==6903 and len(D)==531 and len(U)==8
assert TIME['year_days']==365 and TIME['real_minutes_per_world_day']==185
assert sum(int(x['population_P0']) for x in E.values())==500000000
workers={(x['country_id'],x['scenario'],x['sector']):int(x['workers']) for x in I}
demand={(x['country_id'],x['scenario']):x for x in D}
# Required high-condition technical improvement (both worker output and yield per ha) by exact country constraints.
# This search is a necessary aggregate condition, not a forecast or permission to invent capacity.
high=scens['HIGH'];tar=S['target_sensitivity'];target_expect=ceilf(F(500000000*365*3*tar['aggregate_required_net_margin_bp'],10000))
def cap_for(co,mult):
 x=E[co];q=Q[co];terrain=T[co];old=demand[co,'HIGH'];area=frac(q['design_land_km2']);screen=max(F(0),area*int(terrain['screen6_cells'])/int(terrain['current_cells'])-frac(q['footprint_proxy_km2']))
 ag='AGR' in x['priority_sectors'].split(';');land=screen*100*F(high['agri_priority_land_bp'] if ag else high['agri_nonpriority_land_bp'],10000)
 if '外部調達' in x['industry_source']:land*=F(1,2)
 cap=area*high['rain_mm']*1000*F(high['capture_bp'],10000);muni=F(int(old['annual_water_L_demand_proxy']),1000)*10000/(10000-high['municipal_loss_bp']);ind=sum(F(workers[co,'HIGH',k]*l[0]*365,1000) for k,l in S['industry_utility_per_worker_world_day'].items() if k!='AGR')*F(high['water_efficiency_bp'],10000);water=max(F(0),cap-muni-ind)
 per={k:frac(y['kg_per_meal'])/bp(y['yield_kg_ha'][2],mult) for k,y in food.items()}
 per['staple']+=frac(food['animal']['kg_per_meal'])*frac(S['meal']['feed_staple_kg_per_kg_animal'])/bp(food['staple']['yield_kg_ha'][2],mult)
 rain=F(high['rain_mm']*high['rain_effective_bp'],10000)
 irrig=sum(per[k]*max(F(0),F(food[k]['crop_water_mm'])-rain)*10*10000/high['irrigation_efficiency_bp'] for k in food)+frac(food['animal']['kg_per_meal'])*S['meal']['animal_direct_water_L_per_kg']/1000
 target=int(old['food_worker_target'])*bp(high['gross_meals_per_food_worker'],mult)
 gross=min(target,floorf(land/sum(per.values())),floorf(water/irrig) if irrig else target)
 return bp(max(0,gross),8500)
def targettotal(mult):return sum(cap_for(c,mult) for c in E if c not in U)
scan=[];chosen=None
for multi in range(10000,tar['max_multiplier_bp']+1,tar['joint_worker_productivity_and_yield_step_bp']):
 total=targettotal(multi);scan.append(dict(technical_improvement_pct=(multi-10000)/100,net_food_equivalent_with_unresolved_excluded=total,required_net_with_5pct_margin=target_expect,condition_met=total>=target_expect,actual_production=False))
 if total>=target_expect:
  chosen=multi;break
if chosen is None:chosen=tar['max_multiplier_bp']
wr('food-technical-improvement-threshold.tsv',scan)
scens['TARGET']={**high,'gross_meals_per_food_worker':bp(high['gross_meals_per_food_worker'],chosen),'yield_multiplier_bp':chosen}
for c in E:
 demand[c,'TARGET']=demand[c,'HIGH']
 for k in S['industry_utility_per_worker_world_day']:workers[c,'TARGET',k]=workers[c,'HIGH',k]
W=[];PF=[];FP=[];MATS=[];POWER=[];STORE=[];SUM=[];AUD=[];findings=[]
foodbases={}
def ck(c,sc,k,got,expect):AUD.append(dict(country_id=c,scenario=sc,check=k,observed=str(got),expected=str(expect),passed=got==expect))
for co,x in sorted(E.items()):
 q=Q[co];g=G[co];terrain=T[co];pop=int(x['population_P0']);assert pop==int(q['migration_candidate_total'])
 land=frac(q['design_land_km2']);screen_area=land*int(terrain['screen6_cells'])/int(terrain['current_cells']);foot=frac(q['footprint_proxy_km2']);screen_avail=max(F(0),screen_area-foot);priority='AGR' in x['priority_sectors'].split(';')
 external='外部調達' in x['industry_source'];coastal=int(g['open_ocean_contact_cells_4'])>0;unresolved=co in U
 for sc,v in scens.items():
  old=demand[co,sc];worker= int(old['food_worker_target']);mreq=pop*365*3;assert mreq==int(old['annual_food_meals_required'])
  # Rainfall is an explicit independent annual sensitivity, NOT reconstructed 365-day climate.
  precip=frac(v['rain_mm']);capture=land*precip*1000*F(v['capture_bp'],10000)
  water_muni=F(int(old['annual_water_L_demand_proxy']),1000);water_muni_gross=water_muni*10000/(10000-v['municipal_loss_bp'])
  # industrial water is incremental to old household proxy only for non-home equipment operation
  industrial_m3=sum(F(workers[co,sc,k]*l[0]*365,1000) for k,l in S['industry_utility_per_worker_world_day'].items() if k!='AGR')*F(v['water_efficiency_bp'],10000)
  industrial_kwh=sum(workers[co,sc,k]*l[1]*365 for k,l in S['industry_utility_per_worker_world_day'].items())*F(v['industrial_load_bp'],10000)
  # water priority municipal then industry; irrigation gets only residual
  municipal_served=min(capture,water_muni_gross);after_muni=max(0,capture-municipal_served)
  industry_served=min(after_muni,industrial_m3);irrigation_available=max(0,after_muni-industry_served)
  predeficit=water_muni_gross+industrial_m3-municipal_served-industry_served
  desal_need=predeficit if coastal else F(0)
  additional_inland_import=predeficit if not coastal else F(0)
  # labor productivity target. Land is not a physical cadastral assignment; crop land fractions are sensitivity.
  target=worker*v['gross_meals_per_food_worker']
  land_budget=screen_avail*100*F(v['agri_priority_land_bp'] if priority else v['agri_nonpriority_land_bp'],10000)
  if external:land_budget*=F(1,2)
  effective_rain=precip*F(v['rain_effective_bp'],10000)
  kg_per_gross_meal={k:frac(y['kg_per_meal']) for k,y in food.items()}
  # animal feed from extra staple harvested, not taken from human edible output.
  feed=kg_per_gross_meal['animal']*frac(S['meal']['feed_staple_kg_per_kg_animal'])
  yields={k:bp(food[k]['yield_kg_ha'][v['index']],v.get('yield_multiplier_bp',10000)) for k in food}
  areaper={k:kg_per_gross_meal[k]/yields[k] for k in food}
  areaper['staple']+=feed/yields['staple']
  irrigation_per={k:areaper[k]*max(F(0),F(food[k]['crop_water_mm'])-effective_rain)*10*10000/v['irrigation_efficiency_bp'] for k in food}
  direct_animal=kg_per_gross_meal['animal']*S['meal']['animal_direct_water_L_per_kg']/1000
  ir_per=sum(irrigation_per.values())+direct_animal
  ha_per=sum(areaper.values())
  land_limit=floorf(land_budget/ha_per);water_limit=floorf(irrigation_available/ir_per) if ir_per else target
  scale=min(target,land_limit,water_limit)
  # physical planning diagnostic only. For 8 unverified settlement anchors, no operating output counted in limited trade fixture.
  gross=max(0,scale);used_land=ha_per*gross;needed_ir=ir_per*gross;ir_served=min(irrigation_available,needed_ir)
  remaining_water=capture-municipal_served-industry_served-ir_served
  limits=[]
  for k,u in [('labor',target),('land',land_limit),('water',water_limit)]:
   if u==scale:limits.append(k)
  W.append(dict(country_id=co,name=x['name'],scenario=sc,area_km2=r(land),rain_mm_assumed=v['rain_mm'],capture_fraction_bp=v['capture_bp'],local_capture_m3=r(capture),municipal_delivery_m3=r(water_muni),municipal_gross_required_m3=r(water_muni_gross),industrial_required_m3=r(industrial_m3),municipal_gross_served_proxy_m3=r(municipal_served),industry_served_proxy_m3=r(industry_served),irrigation_available_m3=r(irrigation_available),irrigation_used_m3=r(ir_served),unallocated_capture_m3=r(remaining_water),municipal_industry_deficit_m3=r(predeficit),coastal_desal_required_m3_sensitivity=r(desal_need),inland_external_water_m3_sensitivity=r(additional_inland_import),actual_water_supply=False,actual_rainfall_verified=False))
  PF.append(dict(country_id=co,name=x['name'],scenario=sc,food_workers_candidate=worker,annual_meals_demand=mreq,labor_gross_meal_target=target,terrain_screen6_area_km2=r(screen_area),urban_footprint_proxy_km2=r(foot),farm_land_budget_ha=r(land_budget),crop_and_pasture_ha_per_gross_meal=r(ha_per),irrigation_m3_per_gross_meal=r(ir_per),land_gross_meal_limit=land_limit,water_gross_meal_limit=water_limit,gross_meals_after_constraints=gross,net_equivalent_after_15pct_loss=bp(gross,8500),land_used_ha=r(used_land),water_used_m3=r(needed_ir),binding_proxy=';'.join(limits),T6_unresolved=unresolved,actual_food_production=False))
  nettotal=0;demandtotal=0;deficit_total=0;surplus_total=0
  for k,y in food.items():
   dkg=ceilf(mreq*kg_per_gross_meal[k]);grosskg=floorf(gross*kg_per_gross_meal[k]);netkg=bp(grosskg,8500);loss=grosskg-netkg;dkg_t=ceilf(F(dkg,1000));netkg_t=netkg//1000
   # tonnes for routes: round demand up, available down; kg data exact integer.
   nettotal+=netkg;demandtotal+=dkg;deficit_total+=max(0,dkg-netkg);surplus_total+=max(0,netkg-dkg)
   FP.append(dict(country_id=co,name=x['name'],scenario=sc,commodity=k,commodity_ja=y['name'],kg_per_meal=y['kg_per_meal'],yield_kg_ha=yields[k],gross_food_kg=grosskg,field_storage_loss_kg=loss,net_food_kg=netkg,demand_kg=dkg,local_deficit_kg=max(0,dkg-netkg),local_surplus_kg=max(0,netkg-dkg),farm_ha=r(areaper[k]*gross),irrigation_m3=r(irrigation_per[k]*gross+(direct_animal*gross if k=='animal' else 0)),additional_feed_staple_kg=floorf(feed*gross) if k=='staple' else 0,actual_resource_verified=False))
   foodbases[co,sc,k]=(dkg_t,netkg_t)
   # Storage sizing on demand, not actual warehouses. Cold chain only perishables.
   buffer_kg=ceilf(F(dkg*y['storage_days'],365));usable_m3=ceilf(F(buffer_kg,y['bulk_kg_m3']));grosswarehouse=ceilf(F(usable_m3*100,65)) # 65% effective fill, pallet aisles separate
   STORE.append(dict(country_id=co,scenario=sc,commodity=k,demand_buffer_days=y['storage_days'],buffer_target_kg=buffer_kg,usable_volume_m3=usable_m3,gross_warehouse_volume_m3=grosswarehouse,cold_required=k in ('produce','animal'),actual_warehouse=False))
   ck(co,sc,k+'_food_mass_balance',grosskg,netkg+loss)
  # Energy: lifestyle plus incremental industrial equipment and irrigation. Optional desal energy separate.
  residential_kwh=F(int(old['annual_power_Wh_demand_proxy']),1000);pump=needed_ir*frac(gen['irrigation_pump_kWh_m3']);desal_kwh=desal_need*gen['desal_energy_kWh_m3']
  delivered=residential_kwh+industrial_kwh+pump;gross_kwh=(delivered+desal_kwh)*10000/(10000-v['grid_loss_bp'])
  solar_kwh=gross_kwh*F(gen['solar_share_bp'],10000);wind_kwh=gross_kwh*F(gen['wind_share_bp'],10000);firm_kwh=gross_kwh*F(gen['firm_share_bp'],10000)
  solar_mw=solar_kwh/(365*24*1000*F(gen['solar_capacity_factor_bp'],10000));wind_mw=wind_kwh/(365*24*1000*F(gen['wind_capacity_factor_bp'],10000));firm_mw=firm_kwh/(365*24*1000*F(gen['firm_capacity_factor_bp'],10000))
  energy_area=solar_mw/gen['solar_MW_per_km2']+wind_mw/gen['wind_MW_per_km2'];avg=gross_kwh/(365*24*1000);peak=avg*F(gen['peak_factor_bp'],10000);reliable_peak=peak*F(10000+gen['reserve_margin_bp'],10000)
  rest_land=max(F(0),screen_avail-used_land/100)
  POWER.append(dict(country_id=co,name=x['name'],scenario=sc,residential_kWh_proxy=r(residential_kwh),industry_increment_kWh=r(industrial_kwh),irrigation_pumping_kWh=r(pump),desal_conditional_kWh=r(desal_kwh),net_without_desal_kWh=r(delivered),gross_generation_kWh_if_desal=r(gross_kwh),solar_MW_nameplate_target=r(solar_mw),wind_MW_nameplate_target=r(wind_mw),firm_MW_nameplate_target=r(firm_mw),peak_reliable_MW_target=r(reliable_peak),firm_nameplate_shortfall_at_peak_MW=r(max(F(0),reliable_peak-firm_mw)),battery_12h_MWh_target=r(avg*gen['battery_hours']),renewable_land_km2_proxy=r(energy_area),remaining_screened_land_km2=r(rest_land),land_proxy_sufficient=energy_area<=rest_land,actual_generation=False,dispatchability_verified=False))
  # Materials: industry employment drives demand, no deposit/production assumed. Recovery only target and is not counted as real.
  material_total=0
  for k,multipliers in S['materials_t_per_worker_year'].items():
   req=ceilf(sum(workers[co,sc,j]*frac(f)*1000 for j,f in multipliers.items()));recovery=bp(req,S['recovery_design_fraction_bp'][k])
   mi=S['material_inputs'][k];virgin=req-recovery;raw=ceilf(virgin*frac(mi['virgin_input_kg_per_product_kg']));scrap_in=ceilf(F(recovery*10000,mi['recovery_yield_bp']));process_kwh=ceilf(F(req*mi['process_kWh_per_t'],1000));warehouse_kg=ceilf(F(req*mi['storage_days'],365))
   MATS.append(dict(country_id=co,name=x['name'],scenario=sc,material=k,annual_material_demand_kg=req,target_recovered_material_kg=recovery,virgin_requirement_if_recovery_target_kg=virgin,virgin_material_input_kind=mi['virgin_input'],virgin_raw_input_kg=raw,collection_required_kg_for_recovery_target=scrap_in,conditional_processing_kWh=process_kwh,warehouse_buffer_kg=warehouse_kg,actual_recovered_kg=0,actual_extraction_kg=0,actual_resource_stock_verified=False,resource_survey_only=True,actual_supply_verified=False));material_total+=req
  SUM.append(dict(country_id=co,name=x['name'],scenario=sc,population_P0=pop,food_demand_meals=mreq,food_gross_meal_limit=gross,food_net_meal_equivalent=bp(gross,8500),food_demand_kg=demandtotal,food_net_kg=nettotal,local_food_deficit_kg=deficit_total,local_food_surplus_kg=surplus_total,binding_food_condition=';'.join(limits),water_muni_industry_deficit_m3=r(predeficit),water_capture_m3=r(capture),annual_power_gross_kWh=r(gross_kwh),renewable_land_proxy_sufficient=energy_area<=rest_land,raw_material_demand_kg=material_total,annual_rides_demand_proxy=old['annual_rides_demand_proxy'],actual_supply=False,T6_unresolved=unresolved))
  ck(co,sc,'water_conservation',capture==municipal_served+industry_served+ir_served+remaining_water,True)
  ck(co,sc,'water_nonnegative',min(municipal_served,industry_served,ir_served,remaining_water)>=0,True)
  ck(co,sc,'food_labor_bound',gross<=target,True);ck(co,sc,'food_land_bound',used_land<=land_budget,True);ck(co,sc,'food_water_bound',needed_ir<=irrigation_available,True)
  ck(co,sc,'food_stock_conservation',nettotal+deficit_total-surplus_total,demandtotal)
  ck(co,sc,'energy_mix_sum',solar_kwh+wind_kwh+firm_kwh==gross_kwh,True)
  ck(co,sc,'industrial_no_extraction',material_total>=0,True)
  ck(co,sc,'gross_generation_ge_net',gross_kwh>=delivered,True)
 if unresolved:findings.append(dict(country_id=co,kind='unresolved_T6',reason='生活拠点8国のため物流ノード開設は条件付きケースからも除外。生産可能量の幾何感度のみ残す。'))
wr('708-country-production-summary.tsv',SUM);wr('708-farm-land-water-labor-limits.tsv',PF);wr('3540-food-commodity-production.tsv',FP);wr('708-water-budget-sensitivities.tsv',W);wr('708-generation-capacity-targets.tsv',POWER);wr('3540-material-demand-candidates.tsv',MATS);wr('3540-storage-capacity-targets.tsv',STORE)
# Finite undirected edge capacity, node throughput, sequential commodity fixture. No real transport or international permissions.
class Dinic:
 def __init__(self,n):self.g=[[] for _ in range(n)]
 def add(self,a,b,k):
  p=[b,k,len(self.g[b]),k];q=[a,0,len(self.g[a]),0];self.g[a].append(p);self.g[b].append(q);return p
 def go(self,s,t):
  total=0
  while True:
   level=[-1]*len(self.g);level[s]=0;q=C.deque([s])
   while q:
    u=q.popleft()
    for v,c,rev,orig in self.g[u]:
     if c and level[v]<0:level[v]=level[u]+1;q.append(v)
   if level[t]<0:return total
   cur=[0]*len(self.g)
   def dfs(u,m):
    if u==t:return m
    while cur[u]<len(self.g[u]):
     e=self.g[u][cur[u]];v,c,rev,orig=e
     if c and level[v]==level[u]+1:
      got=dfs(v,min(m,c))
      if got:e[1]-=got;self.g[v][rev][1]+=got;return got
     cur[u]+=1
    return 0
   while True:
    v=dfs(s,10**30)
    if not v:break
    total+=v
 def used(self,e):return e[3]-e[1]
CODES=sorted(E);node={c:i for i,c in enumerate(CODES)};N=len(node)
routes=[];flows=[];end=[];ports=[];trade_summary=[]
# production and route throughput sensitivities. Tonnes are integer, demand rounded up and supply down.
for spec in S['logistics']['scenarios']:
 name=spec['id'];sc=spec['production'];grade=spec['grade'];depth=spec['min_depth'];unlimited=spec.get('unlimited',False)
 land_edges=local(grade+'-borders.tsv');sea_edges=local(f'{grade}-sea{depth}.tsv');edges={}
 open_nodes=set(CODES)-set(U) if spec['exclude_unresolved_seats'] else set(CODES)
 for e in land_edges:
  a,b=e['country_a'],e['country_b'];key='L-'+a+'-'+b
  if e['path_found']!='1':continue
  cap=10**15 if unlimited else bp(spec['trucks_day']*spec['truck_t']*365,spec['availability_bp'])
  if a not in open_nodes or b not in open_nodes:cap=0
  foodcap=bp(cap,spec.get('food_capacity_share_bp',10000));edges[key]=[a,b,'land',foodcap,foodcap,float(e['distance_km'])]
 for e in sea_edges:
  a,b=e['country_a'],e['country_b'];key=f'S{depth}-'+a+'-'+b
  cap=10**15 if unlimited else bp(spec['ships_day']*spec['ship_t']*365,spec['availability_bp'])
  if a not in open_nodes or b not in open_nodes:cap=0
  dist=float(e['sea_distance_km'])+float(e['land_feeder_a_km'])+float(e['land_feeder_b_km'])+float(e['coast_interface_km'])
  foodcap=bp(cap,spec.get('food_capacity_share_bp',10000));edges[key]=[a,b,'sea',foodcap,foodcap,dist]
 node_total={c:(10**15 if unlimited else bp(workers[c,sc,'LOG'],spec['terminal_workers_bp'])*spec['terminal_t_worker_year']) if c in open_nodes else 0 for c in CODES};nodecap={c:bp(v,spec.get('food_capacity_share_bp',10000)) for c,v in node_total.items()};original_nodecap=nodecap.copy()
 for k in S['logistics']['food_priority']:
  net={c:foodbases[c,sc,k] for c in CODES}
  # Isolated unresolved nodes: do not assume operational domestic crop production. Preserve hypothetical gross in production table.
  for c in U:net[c]=(net[c][0],0)
  supplies={c:max(0,p-d) for c,(d,p) in net.items()};needs={c:max(0,d-p) for c,(d,p) in net.items()};loss=food[k]['transport_loss_bp']
  # destination gross target to cover loss; rounding surplus at destination remains loss/handling.
  grossneed={c:ceilf(F(n*10000,10000-loss)) for c,n in needs.items()}
  st=2*N;en=st+1;m=Dinic(2*N+2);np={};se={};te={};ehandles={}
  for c,i in node.items():
   np[c]=m.add(2*i,2*i+1,nodecap[c])
   se[c]=m.add(st,2*i,supplies[c]);te[c]=m.add(2*i+1,en,grossneed[c])
  for id,(a,b,mode,cap,left,dist) in sorted(edges.items()):
   if left>0:
    ehandles[id]=(m.add(2*node[a]+1,2*node[b],left),m.add(2*node[b]+1,2*node[a],left))
  out=m.go(st,en)
  incoming=C.Counter();outgoing=C.Counter()
  for id,(a,b,mode,cap,left,dist) in edges.items():
   if id not in ehandles:continue
   ab,ba=map(m.used,ehandles[id]); # directions accounted separately; capacity within this fixture conserved by netting cancellation
   if ab>ba:source,dest,amount=a,b,ab-ba
   else:source,dest,amount=b,a,ba-ab
   if not amount:continue
   assert amount<=left;edges[id][4]-=amount;incoming[dest]+=amount;outgoing[source]+=amount
   flows.append(dict(logistics_scenario=name,commodity=k,edge_id=id,from_country=source,to_country=dest,mode=mode,shipment_t=amount,remaining_shared_edge_capacity_t=edges[id][4],route_shape_distance_km=dist,actual_trade=False))
  exported=arrived=delivered=unmet=leftover=0
  for c in CODES:
   s=m.used(se[c]);g=m.used(te[c]);h=m.used(np[c]);assert h<=nodecap[c]
   nodecap[c]-=h
   assert incoming[c]+s==outgoing[c]+g
   deliver=min(needs[c],bp(g,10000-loss));waste=g-deliver;remain=needs[c]-deliver
   assert s<=supplies[c] and remain>=0
   exported+=s;arrived+=g;delivered+=deliver;unmet+=remain;leftover+=supplies[c]-s
   end.append(dict(logistics_scenario=name,commodity=k,country_id=c,domestic_demand_t=net[c][0],operating_local_supply_proxy_t=net[c][1],domestic_deficit_before_trade_t=needs[c],export_injected_t=s,gross_arrival_t=g,delivery_net_t=deliver,transport_loss_t=waste,unmet_t=remain,unused_exportable_t=supplies[c]-s,terminal_used_t=h,terminal_capacity_left_t=nodecap[c],T6_unresolved=c in U,actual_delivery=False))
  assert exported==arrived==out
  trade_summary.append(dict(logistics_scenario=name,commodity=k,global_domestic_deficit_t=sum(needs.values()),potential_export_t=sum(supplies.values()),gross_shipments_t=out,net_delivered_t=delivered,transfer_loss_t=out-delivered,remaining_unmet_t=unmet,unused_potential_export_t=leftover,global_mass_conserved=True,actual_supply_verified=False))
 for id,(a,b,mode,cap,left,dist) in sorted(edges.items()):
  routes.append(dict(logistics_scenario=name,edge_id=id,country_a=a,country_b=b,mode=mode,capacity_t_if_constructed=cap,food_share_bp=spec.get('food_capacity_share_bp',10000),used_t=cap-left,remaining_t=left,shape_distance_km=dist,transport_capacity_verified=False,actual_crossing_permission=False,actual_operational_route=False))
 for c in CODES:ports.append(dict(logistics_scenario=name,country_id=c,terminal_t_if_constructed=node_total[c],food_terminal_t_if_constructed=original_nodecap[c],nonfood_reserved_t=node_total[c]-original_nodecap[c],used_t=original_nodecap[c]-nodecap[c],remaining_t=nodecap[c],T6_unresolved=c in U,actual_terminal=False))
wr('trade-edge-capacity-scenarios.tsv',routes);wr('food-flow-shipments.tsv',flows);wr('5310-country-food-flow-outcomes.tsv',end);wr('trade-commodity-summary.tsv',trade_summary);wr('1062-country-terminal-capacity-scenarios.tsv',ports)
wr('physical-production-guard-checks.tsv',AUD);wr('site-conditions-findings.tsv',findings)
assert len(FP)==3540 and len(PF)==708 and len(end)==6*5*177 and all(x['passed'] for x in AUD)
a={'countries':177,'scenario_country_rows':len(SUM),'commodity_rows':len(FP),'water_rows':len(W),'energy_rows':len(POWER),'material_rows':len(MATS),'storage_rows':len(STORE),'physical_checks':len(AUD),'physical_check_pass':sum(x['passed'] for x in AUD),'technical_improvement_multiplier_bp':chosen,'aggregate_target_net_meal_equiv':target_expect,'target_threshold_achieved_aggregate':targettotal(chosen)>=target_expect,'base_meal_demand':sum(x['food_demand_meals'] for x in SUM if x['scenario']=='BASE'),'scenarios':{},'logistics_scenarios':{},'actual_harvest_verified':0,'actual_water_verified':0,'actual_generation_verified':0,'actual_resource_extraction_verified':0,'actual_crossing_rights_verified':0,'production_authorization':False}
for sc in scens:
 rows=[x for x in SUM if x['scenario']==sc];a['scenarios'][sc]=dict(net_food_equiv=sum(x['food_net_meal_equivalent'] for x in rows),gross_food_after_constraints=sum(x['food_gross_meal_limit'] for x in rows),food_shortage_countries=sum(x['local_food_deficit_kg']>0 for x in rows),water_shortage_countries=sum(x['water_muni_industry_deficit_m3']>0 for x in rows),renewable_land_proxy_shortage_countries=sum(not x['renewable_land_proxy_sufficient'] for x in rows),binding_conditions=dict(C.Counter(x['binding_food_condition'] for x in rows)),global_net_food_kg=sum(x['food_net_kg'] for x in rows),global_food_demand_kg=sum(x['food_demand_kg'] for x in rows))
for spec in S['logistics']['scenarios']:
 name=spec['id'];rows=[x for x in trade_summary if x['logistics_scenario']==name];country_rows=[x for x in end if x['logistics_scenario']==name]
 a['logistics_scenarios'][name]=dict(total_domestic_deficit_t=sum(x['global_domestic_deficit_t'] for x in rows),potential_export_t=sum(x['potential_export_t'] for x in rows),gross_shipments_t=sum(x['gross_shipments_t'] for x in rows),net_delivered_t=sum(x['net_delivered_t'] for x in rows),remaining_unmet_t=sum(x['remaining_unmet_t'] for x in rows),unmet_countries=len({x['country_id'] for x in country_rows if x['unmet_t']>0}),active_edges=sum(x['logistics_scenario']==name and x['capacity_t_if_constructed']>0 for x in routes),used_edges=sum(x['logistics_scenario']==name and x['used_t']>0 for x in routes))
(P/'audit.json').write_text(json.dumps(a,ensure_ascii=False,indent=2)+'\n');(P/'source-hashes.json').write_text(json.dumps(src,ensure_ascii=False,indent=2)+'\n');print(json.dumps(a,ensure_ascii=False,indent=2))
