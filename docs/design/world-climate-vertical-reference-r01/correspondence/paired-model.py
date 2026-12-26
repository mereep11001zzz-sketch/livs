#!/usr/bin/env python3
"""Paired climate point metadata, only supplemental geometry-selected rows (never replace frozen gates)."""
import json,hashlib,math
from pathlib import Path
import numpy as np
o=Path(__file__).parent
s=json.loads((o/'pair-selection.json').read_text());pairsha=hashlib.sha256((o/'pair-selection.json').read_bytes()).hexdigest();assert pairsha=='bf1dc2c63dca5847a331bcdf9c6e02f3bbad404cfb7dec0fea8ee38f36ddc494'
pairs=json.loads((o/'sites.json').read_text());w=json.loads((o/'seasonal-reference.json').read_text());cl={q['id']:q for q in w}
old=json.loads(Path('/tmp/livs-w113-reference-surface/seasonal-reference.json').read_text());oc={q['id']:q for q in old}
data={'D':Path('/tmp/livs-w111-climate/D'),'G':Path('/tmp/livs-w112-climate/G'),'U':Path('/tmp/livs-w113-climate/U'),'X':Path('/tmp/livs-w113-climate/X'),'C':Path('/tmp/livs-w113-climate/C')}
fields={};hashes={}
for k,d in data.items():
 p=d/'climate-candidate.npz';h=hashlib.sha256(p.read_bytes()).hexdigest();assert h==json.loads((d/'review.json').read_text())['output_sha256'];hashes[k]=h;x=np.load(p);fields[k]={a:x[a] for a in ['land_temperature','precip','land_fraction','ocean_fraction','inland_fraction']}
def metrics(v):
 t=sum(v);return {'season_precip_share':[q/t if t else None for q in v],'DJF_over_JJA':v[3]/max(v[1],1e-12)}
def earth(q):return None if q['status']!='received' else {'P_mm_Earth_season':[q['seasonal'][k]['precip_total_mm'] for k in ['MAM','JJA','SON','DJF']],**metrics([q['seasonal'][k]['precip_total_mm'] for k in ['MAM','JJA','SON','DJF']]),'T2M_C':[q['seasonal'][k]['T2M'] for k in ['MAM','JJA','SON','DJF']],'source_elevation_m':q['source_elevation_m_reported'],'source_elevation_warning':'POWER source grid elevation, not surveyed point altitude'}
z=np.fromfile('/tmp/livs-w111-terrain-work/D-height_m.bin',dtype='<i2').reshape(1500,3000);land=np.load('/tmp/livs-w110-shared/combined-land-topology.npz')['landmask'];f=land.reshape(300,5,600,5).mean((1,3));h=np.where(land,z,0).reshape(300,5,600,5).mean((1,3))/np.maximum(f,1e-12)
rows=[]
for q in pairs:
 cid=q['coarse_cell_id'];r,c=divmod(cid,600);nr,nc=q['native_row_col'];assert land[nr,nc]
 model={}
 for k,x in fields.items():
  P=x['precip'][:,r,c].tolist();t=x['land_temperature'][:,r,c];assert np.array_equal(f,x['land_fraction'])
  model[k]={'P_mm_model_season_coarse_grid':P,**metrics(P),'T_land_coarse_C':t.tolist(),'T_native_lapse_diagnostic_C':(t-.006*(z[nr,nc]-h[r,c])).tolist(),'land_fraction':float(f[r,c]),'ocean_fraction':float(x['ocean_fraction'][r,c]),'inland_fraction':float(x['inland_fraction'][r,c])}
 orig_id='OMN' if q['id'].startswith('OMN') else q['id'].split('-PAIR')[0].split('-ALT')[0]
 new=cl[q['id']];rows.append({'pair_id':q['id'],'geometry_pair':q,'retained_W113_original_id':orig_id,'retained_W113_original_earth_data':earth(oc[orig_id]),'new_earth_API_status':new['status'],'new_earth_data':earth(new),'new_earth_quality_flags':new['quality_flags'],'LIVS_paired_native_vs_coarse_data':model})
res={'status':'supplemental source/model pairs only; no W110 site/threshold/score altered; C7-C-ALT-02 never substitutes unresolved old reference. Earth calendar seasonal totals vs model seasonal totals not directly equatable, only shape fractions qualitative; model point coarse grid and lapse diagnostic not observed native weather.','source_geometry_selection_sha256':pairsha,'climate_hashes':hashes,'rows':rows}
(o/'paired-model.json').write_text(json.dumps(res,indent=2)+'\n')
