#!/usr/bin/env python3
"""Future calibration aid only. Compare Earth point climatology and LIVS regional fractions, never mm scaling or new gates."""
import argparse,pathlib,json,hashlib
p=argparse.ArgumentParser();p.add_argument('--reference',type=pathlib.Path,required=True);p.add_argument('--dir',type=pathlib.Path,required=True);a=p.parse_args()
r={q['id']:q for q in json.loads(a.reference.read_text())};w=json.loads((a.dir/'regional-verification.json').read_text())['comparison']
def ratios(v):
 n=sum(v);f=[x/n if n else None for x in v];return {'season_P_share':f,'DJF_over_JJA':v[3]/max(v[1],1e-12),'cold_MAM_DJF_over_warm_JJA_SON':(v[0]+v[3])/max(v[1]+v[2],1e-12),'season_max_index':max(range(4),key=lambda k:v[k]),'season_min_index':min(range(4),key=lambda k:v[k])}
rows={}
for ref,k in [('ARE','ARE'),('QAT','QAT'),('KWT','KWT'),('OMN','OMN_hajar_interior'),('PSX','PSX'),('OMN-DHOFAR','OMN_south_coast')]:
 q=r[ref];v=[q['seasonal'][s]['precip_total_mm'] for s in ('MAM','JJA','SON','DJF')]
 rows[ref]={'earth_point_lon_lat':q['earth_lon_lat'],'mapped_group_for_qualitative_comparison_only':k,'geography_flags':q['quality_flags'],'source_url':q['request_url'],'Earth':ratios(v),'LIVS':{c['case']:ratios(c['frozen_local_30']['split_results']['all']['metrics'][k]['P']) for c in w}}
result={'source_sha256':hashlib.sha256(a.reference.read_bytes()).hexdigest(),'scope':'NASA POWER point climatology 2001–2020 versus fixed LIVS group means, qualitatively compare shape; no direct Earth→LIVS model year totals, no threshold change or new acceptance. Muscat and Salalah not exact co-located within LIVS samples; spatial averaging and coast differ. C5-S/C7-C mapped Earth water are excluded from land-specific reference comparisons.','rows':rows}
(a.dir/'reference-shape.json').write_text(json.dumps(result,indent=2)+'\n')
