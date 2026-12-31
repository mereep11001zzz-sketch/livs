from pathlib import Path
import csv,math,collections as C
P=Path(__file__).resolve().parent;B=P.parent
def t(p):return list(csv.DictReader(p.open(encoding='utf-8-sig'),delimiter='\t'))
def wr(n,rs):
 with (P/n).open('w',encoding='utf8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rs[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rs)
x={r['country_id']:r for r in t(P/'all-country-cold-daily-outcomes.tsv') if r['scenario']=='COLD_70_WILD_HIGH' and r['commodity']=='animal'}
area={r['country_id']:r for r in t(B/'livs-agri-redesign-r01/177-country-production-specialization.tsv')}
rows=[]
for c,a in sorted(x.items()):
 gap=int(a['unmet_kg']);gross=math.ceil(gap/.85);r=area[c];land=max(0,float(r['land_cap_ha'])-float(r['peak_field_area_ha']));lab=max(0,float(r['workers_limit'])-float(r['worker_use']))
 # Lower-bound additional production design alternatives, NOT added to actual supply.
 for group,yield_kg,fcr,workerkg,direct_water in [('existing_pasture_proxy',630,2.5,10206,.06),('conditional_local_poultry_egg',2000,2.2,12000,.07)]:
  feed=math.ceil(gross*fcr);facility_ha=gross/yield_kg;feed_area=feed/4800;worker=gross/workerkg
  rows.append(dict(country_id=c,name=r['name'],scenario=group,remaining_animal_gap_kg=gap,gross_output_target_kg=gross,additional_feed_dry_kg=feed,facility_area_ha=round(facility_ha,3),feed_harvest_area_equiv_ha=round(feed_area,3),direct_water_m3=round(gross*direct_water,3),worker_target=round(worker,3),prior_unused_peak_field_area_ha=round(land,3),prior_unused_food_workers=round(lab,3),field_area_shortfall_at_peak_ha=round(max(0,facility_ha+feed_area-land),3),worker_shortfall=round(max(0,worker-lab),3),frozen_14day_demand_buffer_kg=math.ceil(gap*14/365),additional_production_credited_kg=0,actual_capacity=False))
wr('177-country-remaining-protein-supply-targets.tsv',rows)
print('targets',len(rows))
