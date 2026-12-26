#!/usr/bin/env python3
"""Report native geometry and dynamic ecosystem screen contrasts separately; no formal adoption."""
import json,sys,pathlib,csv,numpy as np
d=pathlib.Path(__file__).parent; cases={p.parent.name:json.load(open(p)) for p in d.glob('*/review.json')}
assert set(cases)<=set(['D','G','U','E','H','EH']) and 'D' in cases and 'G' in cases
screen=['P143','P144','P145','P146','P147','restored_land','sample_union']; pairs={key:(a,b) for key,a,b in [('baseline_global_layer','D','G'),('U_vs_G','G','U'),('U_vs_D','D','U'),('E_vs_G','G','E'),('H_vs_G','G','H'),('EH_vs_G','G','EH'),('E_vs_U','U','E'),('H_vs_U','U','H'),('EH_vs_U','U','EH'),('EH_vs_E','E','EH'),('EH_vs_H','H','EH')] if a in cases and b in cases}
shape=lambda j,k:j['regional'][k]
eco=lambda j,k:j['dynamic']['regional'][k]
def flatgeometry(j,k):
 q=shape(j,k); return {'cells':q['cells'],'slope_p50_pct':q['slope_percent_p50_p95_max'][0],'slope_p95_pct':q['slope_percent_p50_p95_max'][1],'slope_max_pct':q['slope_percent_p50_p95_max'][2],**q['conditional_geometry_area_km2'],**{f'material_{k}_cells':v for k,v in q['material_geography_only_counts'].items()}}
def flateco(j,k):
 q=eco(j,k);return {**{f'biome_{k}_cells':v for k,v in q['biome_potential_counts'].items()},'dry_7_8_cells':q['biome_potential_counts']['7']+q['biome_potential_counts']['8'],'wet_1_4_cells':q['biome_potential_counts']['1']+q['biome_potential_counts']['4'],**{k:v for k,v in q.items() if k!='biome_potential_counts'}}
def delta(a,b):assert set(a)==set(b);return {k:b[k]-a[k] for k in a}
rows=[]; transitions={}
for label,(a,b) in pairs.items():
 for k in screen:
  ga,gb=flatgeometry(cases[a],k),flatgeometry(cases[b],k);ea,eb=flateco(cases[a],k),flateco(cases[b],k);assert ga['cells']==gb['cells']
  gd=delta(ga,gb);ed=delta(ea,eb)
  if (a in ['D','G','U','H'])==(b in ['D','G','U','H']):assert all(v==0 for v in gd.values())
  rows.append({'pair':label,'base_case':a,'other_case':b,'region':k,'group':'geometry',**gd})
  rows.append({'pair':label,'base_case':a,'other_case':b,'region':k,'group':'ecological',**ed})
 p=np.load(d/a/'new-land-codes.npz');q=np.load(d/b/'new-land-codes.npz');assert np.array_equal(p['cell_id'],q['cell_id'])
 cc=np.zeros((11,11),int);np.add.at(cc,(p['biome_code'].astype(int)-1,q['biome_code'].astype(int)-1),1)
 transitions[label]={'native_new_cells':len(p['cell_id']),'biome_code_changed_cells':int((p['biome_code']!=q['biome_code']).sum()),'resource_proxy_bit_changed_cells':int((p['conditional_resource_bits']!=q['conditional_resource_bits']).sum()),'transition_matrix_rows_before_col_after_codes_1_to_11':cc.tolist(),'formal_adoption':False}
 olda={x['id']:x for x in cases[a]['dynamic']['W62_17_sites_raw_thermal_water_revisit']};oldb={x['id']:x for x in cases[b]['dynamic']['W62_17_sites_raw_thermal_water_revisit']}
 assert olda.keys()==oldb.keys()
 for k in olda:
  x,y=olda[k],oldb[k];assert x['cells']==y['cells'] and x['expected_code']==y['expected_code']
  rows.append({'pair':label,'base_case':a,'other_case':b,'region':k,'group':'old_W62_site','expected_code_share_change':y['new_uncorrected_expected_share']-x['new_uncorrected_expected_share'],'sensitive_share_change':y['sensitivity_share']-x['sensitivity_share']})
keys=list(dict.fromkeys(k for x in rows for k in x))
with open(d/'paired-differences.csv','w',newline='',encoding='utf-8-sig') as f:w=csv.DictWriter(f,fieldnames=keys);w.writeheader();w.writerows(rows)
(d/'paired-differences.json').write_text(json.dumps({'pairs':pairs,'rows':rows,'transitions':transitions,'formal_adoption':False},indent=2)+'\n')
print('pairs',len(pairs),'rows',len(rows))
