#!/usr/bin/env python3
"""22-region comparison; no score combines dissimilar criteria, no adoption."""
import sys,json,pathlib,csv,numpy as np
D=pathlib.Path(sys.argv[1]);names=['P143','P144','P145','P146','P147'];codes=['1','2','3','4','5','6','7','8','9','10','11'];rows=[];allcases={}
ref=json.load(open(D/'W109-reference-review.json'))['dynamic']
for p in sorted(D.glob('*/review.json')):
 j=json.load(open(p));dy=j['dynamic'];n=p.parent.name
 if n=='L':
  assert all(dy['regional'][k]==ref['regional'][k] for k in ['P143','P144','P145','P146','P147','restored_land']) and dy['W62_17_sites_raw_thermal_water_revisit']==ref['W62_17_sites_raw_thermal_water_revisit']
 for s in dy['W62_17_sites_raw_thermal_water_revisit']:
  rows.append({'case':n,'region':s['id'],'kind':'old site','cells':s['cells'],'prior_expected_share':s['prior_W62_expected_share'],'new_expected_share':s['new_uncorrected_expected_share'],'old_screen_ge_0p5':s['new_uncorrected_expected_share']>=.5,'sensitivity_share':s['sensitivity_share'],'formal_adoption':False})
 for k in names:
  x=dy['regional'][k]; counts=x['biome_potential_counts'];num=sum(counts.values())
  rows.append({'case':n,'region':k,'kind':'new nation','cells':num,**{f'code{i}_cells':counts[i] for i in codes},'dry7_8_share':(counts['7']+counts['8'])/num,'humid_1_4_share':(counts['1']+counts['4'])/num,'rootwater':x['water_satisfaction_mean'],'rainfed_screen_km2':x['conditional_rainfed_screen_km2'],'additional_water_screen_km2':x['conditional_needswater_screen_km2'],'forest_screen_km2':x['conditional_forest_screen_km2'],'sensitivity_share':x['sensitive_cells']/num,'formal_adoption':False})
 allcases[n]={'old_17_threshold_count':sum(s['new_uncorrected_expected_share']>=.5 for s in dy['W62_17_sites_raw_thermal_water_revisit']),'new_land':dy['regional']['restored_land'],'global_or_sample_union':dy['regional'].get('sample_union',dy['regional'].get('all_land')),'root_water_residual_mm':dy['root_bucket_residual_mm'],'climate_sha256':dy['climate_sha256'],'formal_adoption':False}
assert len(rows)==22*len(allcases)
with open(D/'ecology-22-region-comparison.csv','w',newline='',encoding='utf-8-sig') as f:
 keys=list(dict.fromkeys(k for x in rows for k in x));w=csv.DictWriter(f,fieldnames=keys);w.writeheader();w.writerows(rows)
(D/'ecology-comparison.json').write_text(json.dumps({'cases':allcases,'rows':rows,'formal_adoption':False},ensure_ascii=False,indent=2)+'\n')
print('cases',len(allcases),'rows',len(rows))
