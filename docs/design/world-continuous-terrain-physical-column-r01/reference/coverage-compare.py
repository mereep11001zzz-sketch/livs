#!/usr/bin/env python3
"""Coverage-aware fixed reference metrics: undefined zero precipitation never dropped silently or counted as climate success."""
import json
from pathlib import Path
import numpy as np
p=Path(__file__).parent;x=json.load(open(p/'reference-diagnostic.json'));cases={v['case']:v for v in x['cases']}
def pointdict(c):return {q['id']:q for q in c['points'] if q['usable']}
P={k:pointdict(v) for k,v in cases.items()}
all_candidates=list(cases)
res={'scope':'No geographic points changed. Geometric usable vs positive annual rain independently counted. Compare common defined subset alongside all defined values and zero counts. This subset is missingness diagnostic, NOT independent holdout acceptance; do not optimize against it.','all_case_names':all_candidates,'per_split':{}}
for split in ['diagnostic','holdout']:
 ids={i for i,q in P['D'].items() if q['split']==split};assert len(ids)==16
 defined={k:{i for i in ids if P[k][i]['diagnostic']['P_fraction_MAE'] is not None} for k in P};common=sorted(set.intersection(*defined.values()));n={}
 for k,q in P.items():
  vv=sorted(defined[k]);none=sorted(ids-defined[k]);zero=[i for i in none if sum(q[i]['P_model'])==0]
  n[k]={'geometric_usable':len(ids),'shape_metric_defined':len(vv),'zero_annual_model_rain_ids':zero,'other_undefined_ids':sorted(set(none)-set(zero)),'all_defined_mean_shape_MAE':float(np.mean([q[i]['diagnostic']['P_fraction_MAE'] for i in vv])) if vv else None,'common_subset_mean_shape_MAE':float(np.mean([q[i]['diagnostic']['P_fraction_MAE'] for i in common])) if common else None,'common_subset_wettest_matches':sum(q[i]['diagnostic']['wettest_match'] for i in common),'common_subset_n':len(common)}
 res['per_split'][split]={'common_defined_ids':common,'per_case':n}
(p/'coverage-compare.json').write_text(json.dumps(res,indent=2)+'\n');print(res)
