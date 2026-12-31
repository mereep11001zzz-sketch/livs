from pathlib import Path
import csv,json,math,collections as C,numpy as np
P=Path(__file__).resolve().parent;B=P.parent;A=B/'livs-agri-redesign-r01/monthly-fresh-optimized';S=B/'livs-minashiro-south-r02'
def read(p):return list(csv.DictReader(p.open(encoding='utf-8-sig'),delimiter='\t'))
def wr(n,rs):
 with (P/n).open('w',encoding='utf8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rs[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rs)
D=[31,28,31,30,31,30,31,31,30,31,30,31];start=np.r_[0,np.cumsum(D)[:-1]]
def arrive(m,lead):
 ds=(np.arange(start[m],start[m]+D[m])+lead)%365
 return np.bincount(np.searchsorted(np.cumsum(D),ds,side='right'),minlength=12)/D[m]
parent={(r['country_id'],int(r['month'])):int(r['net_harvest_kg']) for r in read(A/'monthly-food-harvest.tsv') if r['commodity']=='animal'}
liv=C.Counter()
for r in read(P/'livestock-species-monthly-plan.tsv'):liv[r['country_id'],int(r['month'])]+=int(r['parent_net_edible_kg'])
assert liv==parent
geo=np.load(S/'N08-geography-design-r02.npz');p=np.load(P/'water-resource-survey-partition.npz');m=p['marine_candidate'];l=p['lake_candidate'];assert not np.any((m>0)&(l>0));assert np.all(geo['sea'][m>0]) and np.all((geo['z'][m>0]>=-200)&(geo['z'][m>0]<0))
stocks=read(P/'conditional-wild-stock-monthly.tsv');wild=C.Counter();groups=C.defaultdict(list)
for r in stocks:
 v=lambda k:float(r[k]);assert abs(v('opening_biomass_kg')+v('recruitment_kg')-v('gross_catch_kg')-v('closing_biomass_kg'))<.005;assert v('closing_biomass_kg')>=v('reserve_floor_kg')-.002
 if r['spawning_closed']=='True':assert v('gross_catch_kg')==0
 wild[r['scenario'],r['country_id'],int(r['month'])]+=int(r['net_food_kg']);groups[r['scenario'],r['country_id'],r['habitat']].append(r)
for k,q in groups.items():
 q.sort(key=lambda x:int(x['month']));assert float(q[-1]['closing_biomass_kg'])>=float(q[0]['opening_biomass_kg'])-.002
for r in read(P/'conditional-wild-fish-monthly-supply.tsv'):assert wild[r['scenario'],r['country_id'],int(r['month'])]==int(r['wild_fish_net_kg'])
aq={ (r['country_id'],int(r['month'])):r for r in read(P/'conditional-aquaculture-reallocation.tsv')};w={(r['country_id'],int(r['month'])):float(r['overflow_m3']) for r in read(A/'monthly-land-water-feed-plan.tsv')}
for k,r in aq.items():
 assert float(r['feed_used_kg'])<=float(r['feed_reallocated_kg'])+.001
 assert float(r['makeup_water_m3'])<=w[k]+.001
 assert int(r['net_animal_total_after_reallocation_kg'])==parent[k]-int(r['livestock_net_reallocated_kg'])+int(r['net_aquaculture_food_kg'])
# audit cold monthly plan with departure / arrival and per-edge capacities, subtract non-animal reserved flow
E={}
for r in read(S/'overlay-grade12-borders.tsv'):
 if r['path_found']=='1':E['L-'+r['country_a']+'-'+r['country_b']]=(3723000*1000,float(r['distance_km'])/70+.5)
for r in read(S/'overlay-grade12-sea30.tsv'):
 h=(float(r['land_feeder_a_km'])+float(r['land_feeder_b_km']))/70+(float(r['sea_distance_km'])+float(r['coast_interface_km']))/25+1;E['S30-'+r['country_a']+'-'+r['country_b']]=(5584500*1000,h)
T={r['country_id']:int(r['capacity_t'])*1000 for r in read(S/'overlay-terminal-throughput.tsv') if r['scenario']=='CONDITIONAL_OPEN_TARGET'}
edge0=C.Counter();term0=C.Counter()
for r in read(A/'annual-flow-ceiling.tsv'):
 if r['commodity']=='animal':continue
 e=r['edge'];a=r['from_country'];b=r['to_country'];q=float(r['gross_t'])*1000;m0=int(r['departure_month'])
 if m0:
  m=m0-1;edge0[e,m]+=q;term0[a,m]+=q
  for j,v in enumerate(arrive(m,math.ceil(E[e][1]/(185/60)))):term0[b,j]+=q*v
 else:
  for m,day in enumerate(D):edge0[e,m]+=q*day/365;term0[a,m]+=q*day/365;term0[b,m]+=q*day/365
monthly=read(P/'monthly-animal-cold-plan.tsv');route=read(P/'monthly-animal-cold-routes.tsv');planrows=[]
for sc in sorted({r['scenario'] for r in monthly}):
 rows={(r['country_id'],int(r['month'])-1):r for r in monthly if r['scenario']==sc};dep=C.Counter();ar=C.Counter();ef=C.Counter();tf=C.Counter();ec=C.Counter();tc=C.Counter();fz=C.Counter()
 for (c,m),r in rows.items():
  src=parent[c,m+1];assert int(r['new_animal_food_kg'])==src-int(r['reallocated_livestock_kg'])+int(r['aquaculture_net_kg'])+int(r['wild_fish_kg'])
  assert int(r['freeze_input_kg'])<=int(r['freeze_capacity_kg'])+1
  for j,v in enumerate(arrive(m,1)):fz[c,j]+=int(r['freeze_input_kg'])*.98*v
 for r in route:
  if r['scenario']!=sc:continue
  a,b,e=r['from_country'],r['to_country'],r['edge'];m=int(r['departure_month'])-1;q=int(r['gross_kg']);k=r['kind'];lead=int(r['lead_world_days'])
  assert lead==max(1,math.ceil(E[e][1]/(185/60)));assert k!='fresh' or lead<10
  dep[a,m,k]+=q;ef[e,m]+=q;tf[a,m]+=q
  if k=='frozen':ec[e,m]+=q;tc[a,m]+=q
  for j,v in enumerate(arrive(m,lead)):
   ar[b,j,k]+=q*.95*v;tf[b,j]+=q*v
   if k=='frozen':tc[b,j]+=q*v
 maxfresh=maxfrozen=maxd=0.
 for (c,m),r in rows.items():
  f=lambda k:int(r[k])
  fres=f('new_animal_food_kg')+ar[c,m,'fresh']-f('planned_fresh_consumed_kg')-f('freeze_input_kg')-f('fresh_unused_kg')-dep[c,m,'fresh']
  fro=int(rows[c,(m-1)%12]['frozen_closing_stock_kg'])+ar[c,m,'frozen']+fz[c,m]-f('planned_frozen_consumed_kg')-f('frozen_unused_kg')-dep[c,m,'frozen']-f('frozen_closing_stock_kg')
  maxfresh=max(maxfresh,abs(fres));maxfrozen=max(maxfrozen,abs(fro));maxd=max(maxd,abs(f('planned_fresh_consumed_kg')+f('planned_frozen_consumed_kg')+f('planned_unmet_kg')-f('demand_kg')))
  assert f('frozen_closing_stock_kg')<=f('frozen_warehouse_cap_kg')+1 and f('planned_frozen_consumed_kg')<=f('demand_kg')*float(r['cold_acceptance'])+1
 share=float(next(iter(rows.values()))['cold_capacity_share'])
 edgeover=max([0]+[max(0,ef[e,m]-max(0,E[e][0]*D[m]/365-edge0[e,m])) for e,m in ef])
 termover=max([0]+[max(0,tf[c,m]-max(0,T[c]*D[m]/365-term0[c,m])) for c,m in tf])
 coldedge=max([0]+[max(0,ec[e,m]-max(0,E[e][0]*D[m]/365-edge0[e,m])*share) for e,m in ec])
 coldterm=max([0]+[max(0,tc[c,m]-max(0,T[c]*D[m]/365-term0[c,m])*share) for c,m in tc])
 assert maxfresh<50 and maxfrozen<50 and maxd<3 and max(edgeover,termover,coldedge,coldterm)<50,(sc,maxfresh,maxfrozen,maxd,edgeover,termover,coldedge,coldterm)
 planrows.append(dict(scenario=sc,monthly_country_rows=len(rows),max_fresh_mass_rounding_kg=round(maxfresh,4),max_frozen_mass_rounding_kg=round(maxfrozen,4),max_demand_rounding_kg=maxd,max_edge_capacity_rounding_kg=round(edgeover,4),max_terminal_capacity_rounding_kg=round(termover,4),max_cold_edge_rounding_kg=round(coldedge,4),max_cold_terminal_rounding_kg=round(coldterm,4),actual_supply=False))
wr('independent-cold-plan-audit.tsv',planrows)
# daily comparisons, include prior matched baseline. Main task result and case-only runs kept independently.
dirs=[P]+sorted([q for q in P.glob('case-*') if q.is_dir()]);dailys=[];outcomes=[];metrics=[]
for p in dirs:
 if not (p/'daily-case-audit.tsv').is_file():continue
 a=read(p/'daily-case-audit.tsv');r=read(p/'country-daily-food-outcomes.tsv');z=C.defaultdict(C.Counter)
 for q in r:
  assert int(q['demand_kg'])==int(q['consumed_kg'])+int(q['unmet_kg'])
  for k in ('production','demand','consumed','unmet','expired','overflow','travel_expired','transport_loss','sent','received','processed_input','process_loss','preserved_consumed'):z[q['scenario']][k]+=int(q[k+'_kg'])
 for q in a:
  sc=q['scenario'];assert all(v==int(q[k]) for k,v in z[sc].items())
  lhs=sum(int(q[k]) for k in ('opening_stock_kg','opening_transit_kg','opening_processing_kg','production'));rhs=sum(int(q[k]) for k in ('closing_stock_kg','closing_transit_kg','closing_processing_kg','consumed','expired','overflow','travel_expired','transport_loss','process_loss'));assert lhs==rhs and int(q['travel_expired'])==0
  if any(x['scenario']==sc for x in dailys):continue
  animal=[x for x in r if x['scenario']==sc and x['commodity']=='animal'];q['animal_unmet_kg']=sum(int(x['unmet_kg']) for x in animal);q['animal_consumed_kg']=sum(int(x['consumed_kg']) for x in animal);q['animal_frozen_consumed_kg']=sum(int(x['preserved_consumed_kg']) for x in animal)
  dailys.append(q);outcomes.extend(x for x in r if x['scenario']==sc);metrics.extend(x for x in read(p/'cold-equipment-and-energy-targets.tsv') if x['scenario']==sc)
wr('all-cold-daily-comparison.tsv',dailys);wr('all-country-cold-daily-outcomes.tsv',outcomes);wr('all-country-cold-equipment-targets.tsv',metrics)
print('stock rows',len(stocks),'fish cells',int((m if False else p if False else np.load(P/'water-resource-survey-partition.npz')['marine_candidate']>0).sum()))
for q in dailys:print(q['scenario'], 'unmet Mt',round(int(q['unmet'])/1e9,4),'animal Mt',round(int(q['animal_unmet_kg'])/1e9,4),'frozen consumed Mt',round(int(q['animal_frozen_consumed_kg'])/1e9,4))
