from pathlib import Path
import csv,math,collections as C,numpy as np
P=Path(__file__).resolve().parent;B=P.parent;A=B/'livs-agri-redesign-r01/monthly-fresh-optimized';PR=B/'livs-protein-supply-r01'
def t(p):return list(csv.DictReader(p.open(encoding='utf-8-sig'),delimiter='\t'))
def wr(n,rs):
 with (P/n).open('w',encoding='utf8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rs[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rs)
old={(r['country_id'],int(r['month'])):r for r in t(A/'monthly-food-harvest.tsv') if r['commodity']=='animal'}
w={(r['country_id'],int(r['month'])):r for r in t(A/'monthly-land-water-feed-plan.tsv')};sp={r['country_id']:r for r in t(B/'livs-agri-redesign-r01/177-country-production-specialization.tsv')}
aqua={(r['country_id'],int(r['month'])):r for r in t(PR/'conditional-aquaculture-reallocation.tsv')};fish={(r['country_id'],int(r['month'])):int(r['wild_fish_net_kg']) for r in t(PR/'conditional-wild-fish-monthly-supply.tsv') if r['scenario']=='HIGH'}
base=[r for r in t(P/'priority-country-scenario-summary.tsv') if r['case']=='INTEGRATED_NORMAL'];bm={(r['country_id'],int(r['month'])):r for r in t(P/'priority-monthly-land-water-animal.tsv') if r['case']=='INTEGRATED_NORMAL'}
iv=t(P/'trade-investment-target/priority-country-scenario-summary.tsv');im=t(P/'trade-investment-target/priority-monthly-land-water-animal.tsv')
exp=[r for r in t(P/'regional-feed-export-field-plan.tsv') if r['case']=='FEED_TRADE_25'];profiles={r['profile']:r for r in t(P/'feed-crop-profiles.tsv')};cl={(r['country_id'],int(r['month'])-1):r for r in t(B/'livs-climate-food-365-r01/country-month-climate.tsv') if r['scenario']=='NORMAL'}
D=np.array([31,28,31,30,31,30,31,31,30,31,30,31]);st=np.r_[0,np.cumsum(D)[:-1]]
ew=C.Counter();el=C.Counter();ea=C.Counter()
# Recompose actual crop water and labor by source month using source option profile, no double-use of overflow for fish/freezing.
for r in exp:
 c=r['country_id'];p=profiles[r['profile']];s=int(r['sow_month'])-1;cy=int(p['cycle_days']);a=float(r['area_ha']);active=np.bincount(np.searchsorted(np.cumsum(D),np.arange(st[s],st[s]+cy)%365,side='right'),minlength=12);liquid=np.array([float(cl[c,m]['farm_liquid_mm']) for m in range(12)]);ir=np.maximum(0,float(p['water_mm_cycle'])*active/cy-liquid*.5*active/D)*10/.85*a
 oc=np.bincount(np.searchsorted(np.cumsum(D),np.arange(st[s],st[s]+cy+10)%365,side='right'),minlength=12)>0
 for m in range(12):ew[c,m+1]+=ir[m];ea[c,m+1]+=a*oc[m]
 el[c]+=float(r['workers'])
 if abs(float(r['water_m3'])-float(ir.sum()))>100:raise RuntimeError((r,ir.sum()))
exporters={r['country_id'] for r in exp};print('exporters',sorted(exporters))
# Two candidates: no-new-source and source25 sensitivity. Keep high wild fish conditional; protect labor and aquaculture water from new plans.
out=[];summary=[]
for name,case in [('PRIORITY_TRADE_NO_NEW_SOURCE','TRADE25_TRAINING075'),('PRIORITY_TRADE_WATER25','TRADE25_SOURCE25')]:
 chosen={r['country_id']:r for r in base};chosen.update({r['country_id']:r for r in iv if r['case']==case})
 chosenm=bm.copy();chosenm.update({(r['country_id'],int(r['month'])):r for r in im if r['case']==case})
 focus=set(chosen);data=[]
 for c in sorted(sp):
  # Prior high wild resource labor capped by remaining food workers after additional farm plan. No new fish jobs counted for feed exports.
  old_limit=float(sp[c]['workers_limit']);old_use=float(sp[c]['worker_use'])
  if c in focus:
   used=float(chosen[c]['food_workers_used']);limit=old_limit+float(chosen[c]['conditional_training_transfer_worker_cap'])
  elif c in exporters:
   used=old_use+el[c];limit=max(old_limit,used)
  else:used=old_use;limit=old_limit
  available=max(0,limit-used);prior_wild=sum(fish[c,m] for m in range(1,13));scale=min(1.,available*8000/prior_wild) if prior_wild else 1.
  for m in range(1,13):
   oldnet=int(old[c,m]['net_harvest_kg']);q=aqua[c,m]
   if c in focus:
    land=int(math.floor(float(chosenm[c,m]['animal_net_candidate_kg'])));rem=max(0,float(chosenm[c,m]['water_overflow_m3']));repl=0;aqnet=0;wateraq=0.
   elif c in exporters:
    # no aquaculture capacity added to an exporter drawing new water/labor; revert parent livestock allocation, no conversion bonus
    land=oldnet;rem=max(0,float(w[c,m]['overflow_m3'])-ew[c,m]);repl=0;aqnet=0;wateraq=0.
   else:
    land=oldnet-int(q['livestock_net_reallocated_kg'])+int(q['net_aquaculture_food_kg']);rem=max(0,float(w[c,m]['overflow_m3'])-float(q['makeup_water_m3']));repl=int(q['livestock_net_reallocated_kg']);aqnet=int(q['net_aquaculture_food_kg']);wateraq=float(q['makeup_water_m3'])
   wf=math.floor(fish[c,m]*scale)
   data.append(dict(scenario=name,country_id=c,month=m,prior_livestock_net_kg=oldnet,revised_livestock_water_feed_constrained_net_kg=land-aqnet,conditional_wild_fish_kg=wf,conditional_aquaculture_net_kg=aqnet,net_animal_food_kg=land+wf,remaining_local_water_for_cold_m3=round(rem,4),wild_fish_worker_scale=round(scale,7),actual_supply=False))
 out+=data
 summary.append(dict(scenario=name,focus_countries=len(focus),feed_exporting_countries=len(exporters),cultivation_export_water_m3=round(sum(ew.values()),3),cultivation_export_workers=round(sum(el.values()),3),focus_additional_source_m3=round(sum(float(r['annual_conditional_extra_source_m3']) for r in chosen.values()),3),focus_post_qualification_net_livestock_kg=sum(int(r['revised_livestock_water_feed_constrained_net_kg']) for r in data if r['country_id'] in focus),world_animal_food_kg=sum(int(r['net_animal_food_kg']) for r in data),world_conditional_fish_kg=sum(int(r['conditional_wild_fish_kg']) for r in data),actual_supply=False))
wr('priority-world-animal-replay-input.tsv',out);wr('priority-world-replay-input-summary.tsv',summary);print(summary)
