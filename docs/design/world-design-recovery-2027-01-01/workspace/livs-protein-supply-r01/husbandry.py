from pathlib import Path
import csv,math,collections as C,json
P=Path(__file__).resolve().parent;B=P.parent;A=B/'livs-agri-redesign-r01/monthly-fresh-optimized';R=B/'livs-agri-redesign-r01'
def read(p):return list(csv.DictReader(p.open(encoding='utf-8-sig'),delimiter='\t'))
def wr(n,rs):
 with (P/n).open('w',encoding='utf8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rs[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rs)
survey={r['country_id']:r for r in read(P/'177-country-aquatic-survey.tsv')};q=read(P/'livestock-species-monthly-plan.tsv');aq=read(P/'conditional-aquaculture-reallocation.tsv');farm=read(A/'country-crop-sowing-plan.tsv')
# Lifecycle parameters are candidate LIVS profiles; not real animal husbandry prescriptions.
life={
 '肉牛・乳牛複合':(.82,.91,420,6,.12,'母畜・子牛・育成・泌乳・更新の別グループ'),
 '豚':(14.,.88,180,3,.25,'母豚・子豚・離乳・育成・成体'),
 '鶏・卵':(45.,.90,90,1.5,.45,'親群・卵・孵化・育雛・採卵・成体'),
 '羊・山羊':(1.35,.88,240,4,.18,'母群・子群・放牧・育成・更新'),
}
# Feed recipe mass-share hypotheses. No nutritional or species-specific feed formulation has passed.
recipe={
 '肉牛・乳牛複合':(.50,.30,.16,.035,.005),
 '豚':(.05,.68,.22,.045,.005),
 '鶏・卵':(.02,.63,.28,.065,.005),
 '羊・山羊':(.60,.22,.14,.035,.005),
 '養殖魚':(0.,.35,.50,.14,.01),
}
for r in recipe.values():assert abs(sum(r)-1)<1e-10
wr('feed-material-profiles.tsv',[dict(species=k,forage_dry_fraction=v[0],grain_fraction=v[1],protein_meal_fraction=v[2],oil_coproduct_fraction=v[3],mineral_other_fraction=v[4],actual_feed_ration_approved=False) for k,v in recipe.items()])
breeders=[];feedrows=[];aqsites=[]
for c in sorted(survey):
 rows=[r for r in q if r['country_id']==c and r['month']=='1'];af=[r for r in aq if r['country_id']==c];feed_total=sum(float(r['annual_feed_allocation_kg']) for r in rows);feedrelease=sum(float(r['feed_reallocated_kg']) for r in af);aquafeed=sum(float(r['feed_used_kg']) for r in af)
 frac=max(0.,1-feedrelease/max(feed_total,1))
 comps=[0.]*5
 for r in rows:
  s=r['species_profile'];n=float(r['annual_marketing_equivalents']);offs,surv,cycle,life_y,replace,notes=life[s]
  # Reserve enough annual survivors for marketed cohorts plus breeder replacements.
  productive=max(offs*surv-replace,.001);breeder=math.ceil(n/productive) if n else 0;repl=math.ceil(breeder*replace);birth=math.ceil((n+repl)/surv) if n else 0;grow=math.ceil(birth*cycle/365) if birth else 0
  breeders.append(dict(country_id=c,species=s,target_marketing_equivalents=round(n,3),breeder_animals_candidate=breeder,annual_offspring_candidate=birth,annual_replacement_candidate=repl,growout_cohort_target=grow,cycle_days=cycle,offspring_per_breeder_year_assumed=offs,juvenile_survival_assumed=surv,breeding_service_years_assumed=life_y,cohort_description=notes,initial_historical_births_required=True,actual_breeding=False))
  for i,v in enumerate(recipe[s]):comps[i]+=float(r['annual_feed_allocation_kg'])*frac*v
 for i,v in enumerate(recipe['養殖魚']):comps[i]+=aquafeed*v
 # Existing grain feed may not be usable as a balanced ration. Estimate annual harvest-area equivalence for diversification.
 # This is acreage sensitivity (not simultaneous land availability); no human pulse/oil output reassigned automatically.
 old=[r for r in farm if r['country_id']==c and r['commodity']=='feed'];ha=sum(float(r['area_ha']) for r in old);net=sum(int(r['net_kg']) for r in old)
 grain_yield=net/max(ha,1) if ha else 0.;grain_area=comps[1]/grain_yield if grain_yield>0 else 0.
 # Dry equivalent forage 5 t/ha, protein meal 2.4 t/ha, oil coproduct 1.2 t/ha; synthetic candidates.
 extra_ha=comps[0]/5000+comps[2]/2400+comps[3]/1200
 feedrows.append(dict(country_id=c,prior_aggregate_feed_kg=round(feed_total,3),reallocated_livestock_feed_kg=round(feedrelease,3),aquaculture_feed_kg=round(aquafeed,3),candidate_forage_dry_kg=round(comps[0],3),candidate_grain_kg=round(comps[1],3),candidate_protein_meal_kg=round(comps[2],3),candidate_oil_coproduct_kg=round(comps[3],3),candidate_mineral_other_kg=round(comps[4],3),prior_feed_crop_harvest_area_ha=round(ha,3),candidate_grain_area_equiv_ha=round(grain_area,3),candidate_alternative_crop_area_equiv_ha=round(extra_ha,3),extra_harvest_area_equiv_ha=max(0,round(grain_area+extra_ha-ha,3)),actual_nutritional_adequacy=False,actual_feed_crops=False))
 a=survey[c];marine=int(a['marine_shelf_cells'])>0;lake=int(a['lake_survey_cells'])>0
 # Existing aquaculture budget split across marine cages and freshwater ponds. RAS and bivalves remain survey only.
 # 4 t edible gross / hectare/year, 180 day staggered cohort, edible ratio .5. Component feed/water preserved.
 for r in af:
  n=int(r['net_aquaculture_food_kg']);parts=[('marine_cage',.7 if lake else 1.),('freshwater_pond',.3 if marine else 1.)] if marine and lake else [('marine_cage',1.)] if marine else [('freshwater_pond',1.)] if lake else []
  if not parts:continue
  aa=[]
  for k,f in parts:
   aa.append((k,f,math.floor(n*f)))
  if aa:aa[0]=(aa[0][0],aa[0][1],aa[0][2]+n-sum(z[2] for z in aa))
  for k,f,mass in aa:
   aqsites.append(dict(country_id=c,month=r['month'],aquaculture_type=k,net_edible_food_kg=mass,candidate_surface_ha=round(float(r['candidate_aquaculture_area_ha'])*f,5),feed_allocated_kg=round(float(r['feed_used_kg'])*f,3),freshwater_makeup_m3=round(float(r['makeup_water_m3'])*f,3),whole_fish_output_equivalent_kg=round(mass/.85/.5,3),cycle_days=180,oxygen_water_quality_disease_and_discharge_qualified=False,actual_farm=False))
wr('livestock-breeder-cohort-targets.tsv',breeders);wr('177-country-feed-formulation-targets.tsv',feedrows);wr('aquaculture-system-split.tsv',aqsites)
print('breeder profiles',len(breeders),'feed rows',len(feedrows),'aq rows',len(aqsites))
for k in ['candidate_forage_dry_kg','candidate_grain_kg','candidate_protein_meal_kg','candidate_oil_coproduct_kg','candidate_mineral_other_kg','extra_harvest_area_equiv_ha']:print(k,round(sum(float(r[k]) for r in feedrows),2))
