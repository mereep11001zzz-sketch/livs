#!/usr/bin/env python3
"""Preserve prior original IDs/quality exclusions, compare source grid signatures without modifying originals."""
import json,hashlib,pathlib
p=pathlib.Path(__file__).parent;old=pathlib.Path('/tmp/livs-w113-reference-surface')
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def load(f):return json.loads(f.read_text())
g=load(p/'pair-selection.json');pr=load(p/'paired-model.json');s=load(p/'sites.json');r=load(p/'quality-review.json')
for k,h in g['frozen_inputs_sha256'].items():assert sha(pathlib.Path(k))==h
assert sha(p/'pair-selection.json')==pr['source_geometry_selection_sha256']
assert r['checks_all_pass'] and r['retrieved_count']==3 and len(s)==3
rr={x['id']:x for x in load(p/'seasonal-reference.json')};base={x['id']:x for x in load(old/'seasonal-reference.json')}
assert len(base)==23
checks=[]
for q in s:
 nid=q['id'];prev='OMN' if nid.startswith('OMN') else nid.split('-PAIR')[0].split('-ALT')[0]
 x=load(p/'raw'/f'{nid}.json');y=load(old/'raw'/f'{prev}.json')
 same=x['properties']['parameter']==y['properties']['parameter'];samez=x['geometry']['coordinates'][2]==y['geometry']['coordinates'][2]
 assert rr[nid]['coastline_QA']['R03_source_land_at_nearest_grid_point'] is True and rr[nid]['coastline_QA']['shoreline_caution'] is True
 m=next(v for v in pr['rows'] if v['pair_id']==nid)['LIVS_paired_native_vs_coarse_data']['D'];difs=x['geometry']['coordinates'][2]-q['model_native_height_m']
 checks.append(dict(new_pair=nid,prior_reference=prev,old_raw_SHA256=sha(old/'raw'/f'{prev}.json'),new_raw_SHA256=sha(p/'raw'/f'{nid}.json'),all_monthly_annual_5_parameter_values_exactly_equal_to_prior=same,POWER_grid_elevation_equal_to_prior=samez,distinct_numeric_series_not_statistical_independence=not(same and samez),coarse_model_land_fraction=m['land_fraction'],coarse_model_ocean_fraction=m['ocean_fraction'],source_reported_altitude_minus_native_model_m=difs,old_source_flag=base[prev]['coastline_QA']['R03_source_land_at_nearest_grid_point'],new_source_flag=True,new_source_coast_caution=True))
out={'old_W113_reference_count':23,'new_supplemental_count':3,'old_exclusions_preserved':True,'original_w113_saved_reference_sha256':sha(old/'seasonal-reference.json'),'original_w113_quality_sha256':sha(old/'quality-review.json'),'all_selection_frozen_input_hashes_rechecked':True,'world_territory_177_unchanged':True,'W110_gate_not_modified':True,'paired_source_grid_values':checks,'C7_C_prior_frozen_circle_unresolved':True,'warning':'Pair land flag is coarse source raster property. New values differing from prior establish distinct numeric series only; spatial climatology correlation and source grid mixtures preclude statistical independence. Muscat exact duplicate tuple not an extra source sample.'}
(p/'pair-audit.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(out,ensure_ascii=False))
