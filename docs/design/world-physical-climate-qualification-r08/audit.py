import json,numpy as np,hashlib
from pathlib import Path
p=Path(__file__).parent
def j(n):return json.load(open(p/n))
h=j('hydrostatic-results.json');b=j('buoyancy-results.json');r=j('radiation-comparison-results.json');c=j('coupling-results.json');f=j('FLUX-PACK-MANIFEST.json')
tests={'hydrostatic_75_checks':h['passed']==75 and not h['failed'],'hydrostatic_72_cases':len(h['rows'])==72,'buoyancy_5x2':len(b['rows'])==5 and b['all_match'] and b['false_positive_MSE_detected'],'official_439200_values':sum(v['entries'] for v in r['official_parity'].values())==439200 and all(v['pass'] and v['fail_count']==0 for v in r['official_parity'].values()),'batch_bit_exact':all(v['array_equal'] for a in r['batch_control'].values() for v in a.values()),'LBL_global_mean_screen':all(v['PD_screen_pass'] for v in r['independent_LBL_mean'].values()),'radiation_28_cases':len(r['rows'])==28,'coarsening_failures_preserved':any(not z['screen_pass'] for z in r['rows']),'coupling_400':c['pass_count']==400 and not c['failed'] and len(c['cases'])==400,'combined_bias_reduction':c['comparisons']['balanced30_6']['weighted_column_heating_bias_W_m2']<c['comparisons']['reduced']['weighted_column_heating_bias_W_m2'],'raw_30_npz':len(f['files'])==30}
for z in f['files']:
 target=p/z['file']
 tests[z['file']]=target.exists() and hashlib.sha256(target.read_bytes()).hexdigest()==z['sha256'] and target.stat().st_size==z['bytes']
result={'checks':tests,'passed':sum(tests.values()),'failed':[k for k,v in tests.items() if not v],'scope':'readback only; not a claim of global model acceptance'}
json.dump(result,open(p/'audit-results.json','w'),indent=2);print(result)
if result['failed']:raise SystemExit(1)
