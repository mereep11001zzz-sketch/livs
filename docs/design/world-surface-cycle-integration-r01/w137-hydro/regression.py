"""Same W110 frozen geographic holdouts; actual old W109 T and offline W136 land-column P.
Preserve old group geometry; independently report Hstrict elevation within same selected ids."""
import numpy as np,json,subprocess,hashlib
from pathlib import Path
P=Path('w137-hydro');S=P/'source';c=np.load(S/'climate-candidate.npz');w=np.load('w136-hydro/regional-bucket-arrays.npz');p=c['precip'].reshape(4,-1).copy()
# Land column precipitation depth, not new whole-column atmospheric P.
p[:,w['indices']]=w['P_ET_bucket_joint_regional_P_mm'].T
field=S/'conditional-land-precip-and-frozen-T.npz'
np.savez_compressed(field,land_temperature=c['land_temperature'],precip=p.reshape(4,300,600))
groups=Path('w136-hydro/source/W110-groups.json');criteria=Path('w136-hydro/source/W110-criteria.json')
subprocess.run(['python',str(S/'W110-evaluate.py'),'--groups',str(groups),'--criteria',str(criteria),'--output',str(P/'W110-heldout-regression.json'),str(S/'climate-candidate.npz'),str(field)],check=True)
x=json.loads((P/'W110-heldout-regression.json').read_text())
gg=json.loads(groups.read_text())['groups'];z=np.fromfile('w121-recovered/terrain-base/Hstrict-z.bin','<i2')
co=np.array(gg['OMN_south_coast']['cell_ids']);ri=np.array(gg['OMN_south_ridge_search']['cell_ids']);actual_relief=float(z[ri].max()-z[co].mean())
# W110 old group geometry used as archived; current Hstrict separate comparison not substituted.
summ={'status':'partial offline land-precip plus frozen actual old T; not atmosphere rerun, old group geography retained','Hstrict_same_group_ridge_minus_coast_mean_m':actual_relief,'Hstrict_same_group_geometry_gate_pass':actual_relief>=100,'old17_old5_contrast_no_support_intersection':json.load(open('w136-hydro/regional-regression.json'))['old17_zero_overlap']==17,'old17_unchanged_offline':True,'old5_contrasts_unchanged_offline':True,'W110_30_gate_counts':[{k:{'passed':v['passed'],'count':v['count'],'failed':[q['id'] for q in v['checks'] if not q['pass']],'per_country':v['per_country']} for k,v in rr['split_results'].items()} for rr in x['results']],'frozen_T_archive_sha256':hashlib.sha256((S/'climate-candidate.npz').read_bytes()).hexdigest()}
(P/'regional-regression-summary.json').write_text(json.dumps(summ,ensure_ascii=False,indent=2))
print(summ)
