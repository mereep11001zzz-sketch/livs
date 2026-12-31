from pathlib import Path
import csv,math,json,collections as C,numpy as np
P=Path(__file__).resolve().parent;B=P.parent;S=B/'livs-minashiro-south-r02'
def t(p):return list(csv.DictReader(p.open(encoding='utf-8-sig'),delimiter='\t'))
def wr(n,rs):
 with (P/n).open('w',encoding='utf8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rs[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rs)
aud=[]
for d in [P,P/'regional-target',P/'trade-investment-target']:
 w=t(d/'priority-monthly-land-water-animal.tsv');f=t(d/'priority-feed-material-inventory.tsv');s=t(d/'priority-country-scenario-summary.tsv');errs=[0.,0.,0.,0.]
 g=C.Counter()
 for r in w:
  v=lambda k:float(r[k]);errs[0]=max(errs[0],abs(v('water_open_m3')+v('capture_m3')+v('conditional_extra_source_m3')-v('domestic_industry_served_m3')-v('human_herd_feed_water_m3')+v('unmet_protected_human_irrigation_m3')-v('water_overflow_m3')-v('water_close_m3')));errs[1]=max(errs[1],max(0,v('land_total_ha')-v('land_limit_ha')))
  assert v('water_close_m3')<=v('water_capacity_m3')+.002
  g[r['case'],r['country_id']]+=int(r['animal_net_candidate_kg'])
 for r in f:
  v=lambda k:float(r[k]);errs[2]=max(errs[2],abs(v('opening_kg')+v('harvest_kg')+float(r.get('conditional_import_kg',0))-v('feed_used_kg')-float(r.get('unused_feed_kg',0))-v('closing_kg')))
  assert v('closing_kg')<=v('storage_cap_kg')+.002
 for r in s:
  errs[3]=max(errs[3],max(0,float(r['food_workers_used'])-float(r['prior_worker_cap'])-float(r['conditional_training_transfer_worker_cap'])))
  assert g[r['case'],r['country_id']]==int(r['total_local_animal_candidate_kg'])
 assert errs[0]<2 and errs[1]<.02 and errs[2]<2 and errs[3]<.02,(d,errs)
 aud.append(dict(plan=d.name,monthly_water_rows=len(w),monthly_feed_rows=len(f),country_scenario_rows=len(s),max_water_rounding_m3=round(errs[0],5),max_land_over_ha=round(errs[1],5),max_feed_rounding_kg=round(errs[2],5),max_worker_over=round(errs[3],5),actual_supply=False))
wr('independent-local-resource-audit.tsv',aud)
for r in t(P/'daily-regional-feed-mass-audit.tsv'):
 lhs=sum(int(r[k]) for k in ('opening_inventory_kg','opening_in_transit_kg','harvest'));rhs=sum(int(r[k]) for k in ('closing_inventory_kg','closing_in_transit_kg','used','expired','transport_loss','overflow'))+int(r.get('expired_transit',0))
 assert lhs==rhs and int(r['mass_error_kg'])==0
# independently confirm geographic fractions, ownership, disjoint cells and domestic contiguous path grade <=12%.
g=np.load(S/'N08-geography-design-r02.npz');own=g['territory'].ravel();z=g['z'].ravel();H,W=1500,3000;R=1250;HA=4*math.pi*R*R/H/W*100
cidx={'N06':6,'N03':3};seen=set();a=C.Counter()
for r in t(P/'priority-geographic-field-envelope.tsv'):
 u=int(r['cell_id']);assert u not in seen and own[u]==cidx[r['country_id']];seen.add(u);v=float(r['allocated_total_ha']);assert v<=HA*.6+.00001;assert abs(v-sum(float(r[k]) for k in ('poultry_area_ha','retained_herd_area_ha','feed_crop_area_ha','human_food_area_ha')))<.001;a[r['country_id']]+=v
for r in t(P/'geographic-envelope-audit.tsv'):assert abs(float(r['allocated_envelope_ha'])-a[r['country_id']])<.05
lat=np.arcsin(1-2*(np.arange(H)+.5)/H);ew=2*R*np.arcsin(np.cos(lat)*np.sin(np.pi/W));ns=R*abs(np.diff(lat));routes=C.defaultdict(list)
for r in t(P/'priority-local-route-shapes.tsv'):routes[r['country_id'],r['hub_id'],r['route_kind']].append((int(r['seq']),int(r['cell_id'])))
for (c,h,k),rr in routes.items():
 pp=[u for _,u in sorted(rr)];assert all(own[u]==cidx[c] for u in pp)
 for u,v in zip(pp,pp[1:]):
  y,x=divmod(u,W);yy,xx=divmod(v,W);assert (y==yy and abs(x-xx) in (1,W-1)) or (x==xx and abs(y-yy)==1)
  km=ew[y] if y==yy else ns[min(y,yy)];assert abs(int(z[u])-int(z[v]))/(1000*km)<=.1200001
# Daily all-food mass audit, include comparable prior high case.
dirs=[q for q in sorted(P.glob('case-*')) if (q/'daily-case-audit.tsv').is_file()];items=[];full=[];cold=[]
for p in dirs:
 r=t(p/'country-daily-food-outcomes.tsv');d=t(p/'daily-case-audit.tsv')[0];summ=C.Counter();ct=C.Counter()
 for x in r:
  assert int(x['demand_kg'])==int(x['consumed_kg'])+int(x['unmet_kg'])
  for k in ['production','demand','consumed','unmet','expired','overflow','travel_expired','transport_loss','sent','received','processed_input','process_loss','preserved_consumed']:summ[k]+=int(x[k+'_kg'])
  ct[x['commodity']]+=int(x['unmet_kg'])
 assert all(int(d[k])==v for k,v in summ.items())
 lhs=sum(int(d[k]) for k in ('opening_stock_kg','opening_transit_kg','opening_processing_kg','production'));rhs=sum(int(d[k]) for k in ('closing_stock_kg','closing_transit_kg','closing_processing_kg','consumed','expired','overflow','travel_expired','transport_loss','process_loss'))
 assert lhs==rhs and int(d['travel_expired'])==0 and int(d['world_mass_error_kg'])==0
 d.update(animal_unmet_kg=ct['animal'],supply_pct=round(100*int(d['consumed'])/int(d['demand']),6));items.append(d);full.extend(r);cold.extend(t(p/'cold-equipment-and-energy-targets.tsv'))
wr('world-comparison.tsv',items);wr('all-country-daily-food-outcomes.tsv',full);wr('all-country-cold-equipment-targets.tsv',cold)
print('audits',aud,'geo cells',len(seen),'route count',len(routes),'route cells',sum(map(len,routes.values())))
print([(r['scenario'],r['supply_pct'],r['animal_unmet_kg']) for r in items])
summary=dict(local_cases=sum(r['country_scenario_rows'] for r in aud),monthly_water_rows=sum(r['monthly_water_rows'] for r in aud),monthly_feed_rows=sum(r['monthly_feed_rows'] for r in aud),geographic_cells=len(seen),validated_route_shapes=len(routes),route_cells=sum(map(len,routes.values())),feed_daily_mass_error_kg=0,food_daily_mass_error_kg=0,actual_conditions_verified=False,production_authorization=False)
(P/'audit.json').write_text(json.dumps(summary,indent=2))
