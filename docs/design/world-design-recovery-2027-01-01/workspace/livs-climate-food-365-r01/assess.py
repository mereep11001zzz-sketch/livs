from pathlib import Path
import csv,json,math,heapq,collections as C,numpy as np,hashlib
P=Path(__file__).resolve().parent;B=P.parent
def read(p):return list(csv.DictReader(p.open(encoding='utf-8-sig'),delimiter='\t'))
def wr(n,rs):
 with (P/n).open('w',encoding='utf8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rs[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rs)
S=json.loads((B/'livs-production-logistics-r01/physical-profiles.json').read_text());food=S['food'];K=list(food)
q=read(P/'crop-production.tsv');annual=read(P/'country-annual-integration.tsv');water=read(P/'monthly-water-ledger.tsv');ends=read(P/'country-food-logistics-year2.tsv');sdir=B/'livs-minashiro-south-r02';G=read(B/'livs-history-society-r05/geo-177-crosswalk.tsv');country={r['country_id']:r for r in G};codes=sorted(country)
graph=C.defaultdict(list)
for r in read(sdir/'overlay-grade12-borders.tsv'):
 if r['path_found']!='1':continue
 a,b=r['country_a'],r['country_b'];hrs=float(r['distance_km'])/70+.5;graph[a].append((b,hrs));graph[b].append((a,hrs))
for r in read(sdir/'overlay-grade12-sea30.tsv'):
 a,b=r['country_a'],r['country_b'];hrs=(float(r['land_feeder_a_km'])+float(r['land_feeder_b_km']))/70+(float(r['sea_distance_km'])+float(r['coast_interface_km']))/25+1;graph[a].append((b,hrs));graph[b].append((a,hrs))
need=[];paths=[];infra=[]
for sc in ['NORMAL','DRY_HOT','WET_COOL']:
 for k in K:
  rows={r['country_id']:r for r in q if r['scenario']==sc and r['commodity']==k};assert len(rows)==177
  s=sum(int(r['net_food_kg']) for r in rows.values());d=sum(int(r['demand_kg']) for r in rows.values());need.append(dict(scenario=sc,commodity=k,net_kg=s,demand_kg=d,physical_annual_gap_kg=max(0,d-s),necessary_5pct_margin_additional_kg=max(0,math.ceil(d*1.05)-s),necessary_multiplier=round(d*1.05/max(1,s),5),operating_capacity_verified=False))
  # Multi-source Dijkstra, only annual net exporters are seeds; ignores shared capacity and exact harvest month.
  seed={c for c,r in rows.items() if int(r['net_food_kg'])>int(r['demand_kg'])}
  best={c:0. for c in seed};orig={c:c for c in seed};heap=[(0.,c,c) for c in sorted(seed)];heapq.heapify(heap)
  while heap:
   dist,src,c=heapq.heappop(heap)
   if dist>best[c]+1e-9:continue
   for v,h in graph[c]:
    nd=dist+h
    if nd<best.get(v,float('inf'))-1e-9:best[v]=nd;orig[v]=src;heapq.heappush(heap,(nd,src,v))
  shelf={'produce':21,'animal':14}.get(k)
  for c,r in rows.items():
   deficit=max(0,int(r['demand_kg'])-int(r['net_food_kg']));h=best.get(c)
   lead=math.ceil(h/(185/60)) if h is not None else None
   paths.append(dict(scenario=sc,country_id=c,commodity=k,local_annual_deficit_kg=deficit,closest_annual_surplus_country=orig.get(c,''),shortest_travel_real_h=round(h,3) if h is not None else '',shortest_world_days=lead if lead is not None else '',candidate_life_days=shelf if shelf else '',fresh_lifetime_screen=('passes' if lead is not None and lead<shelf else 'fails') if shelf and deficit else 'not_applicable',actual_delivery=False))
 for c in codes:
  a=next(r for r in annual if r['scenario']==sc and r['country_id']==c);ww=[r for r in water if r['scenario']==sc and r['country_id']==c];gap=[max(0,float(r['municipal_required_m3'])+float(r['industry_required_m3'])-float(r['municipal_served_m3'])-float(r['industry_served_m3'])) for r in ww];peak=max(g/[31,28,31,30,31,30,31,31,30,31,30,31][int(r['month'])-1] for g,r in zip(gap,ww));coast=int(country[c]['open_ocean_contact_cells_4'])>0
  ir=max(0,int(a['irrigation_unmet_m3']))
  infra.append(dict(scenario=sc,country_id=c,name=a['name'],domestic_water_gap_m3=round(sum(gap),3),peak_extra_water_m3_per_day=round(peak,3),conditional_desal_1000m3d_Nminus1=math.ceil(peak/850)+1 if peak>.001 and coast else 0,conditional_inland_intake_gap_m3_day=round(peak,3) if not coast else 0,unmet_irrigation_m3=ir,desal_energy_kWh_if_all_annual_gap=round(sum(gap)*4) if coast else 0,water_source_verified=False))
wr('commodity-necessary-improvement.tsv',need);wr('shortest-perishable-supply-screen.tsv',paths);wr('national-water-infrastructure-targets.tsv',infra)
# Country-level shipment and storage results, and independent aggregate reconciliation.
E=C.defaultdict(lambda:C.Counter())
for r in ends:
 a=E[r['scenario'],r['country_id']]
 for k in ('production','demand','consumed','unmet','expired','overflow','travel_expired','transport_loss','sent','received','warehouse_limit','closing_stock','closing_in_transit'):a[k]+=int(r[k+'_kg'])
countries=[]
for (sc,c),a in sorted(E.items()):
 assert a['demand']==a['consumed']+a['unmet']
 countries.append(dict(scenario=sc,country_id=c,name=country[c]['LIVS_name'],**{k+'_kg':v for k,v in a.items()},unmet_pct=round(100*a['unmet']/a['demand'],5),actual_supply=False))
wr('country-food-outcomes-summary.tsv',countries)
audit=read(P/'scenario-audit.tsv')
for r in audit:
 sc=r['scenario'];a=[v for (s,c),v in E.items() if s==sc]
 for k in ('production','demand','consumed','unmet','expired','overflow','travel_expired','transport_loss','sent','received'):assert sum(v[k] for v in a)==int(r[k]),(sc,k)
 assert int(r['opening_stock_kg'])+int(r['opening_transit_kg'])+int(r['production'])==sum(int(r[k]) for k in ('closing_stock_kg','closing_transit_kg','consumed','expired','overflow','travel_expired','transport_loss'))
 assert sum(v['unmet']>0 for v in a)==int(r['countries_unmet'])
 # No capacity inferred physical. Compare earlier geometry+flows only.
summary={'countries':177,'calendar_days':365,'climate_cells':1476900,'food_demand_kg':190530000409,'climate_cases':3,'logistics_cases':len(audit),'annual_country_outcome_rows':len(countries),'crop_rows':len(q),'perishable_screen_rows':len(paths),'balance_error_kg_all_cases':0,'actual_climate_water_or_food_supply_verified':False,'production_authorization':False}
(P/'integration-audit.json').write_text(json.dumps(summary,indent=2))
for sc in ['NORMAL','DRY_HOT','WET_COOL']:
 p=[r for r in paths if r['scenario']==sc]
 print(sc,'fresh supply screen failures', {k:sum(r['commodity']==k and r['fresh_lifetime_screen']=='fails' for r in p) for k in ['produce','animal']})
for r in sorted([r for r in countries if r['scenario']=='NORMAL_BASE'],key=lambda r:r['unmet_kg'],reverse=True)[:10]:print(r['country_id'],r['name'],r['unmet_kg']/1e9,r['unmet_pct'])
print(summary)
