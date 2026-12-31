import json
from pathlib import Path
p=Path(__file__).resolve().parent
g=json.loads((p/'GATES.json').read_text());b=json.loads((p/'budget-summary.json').read_text());d=json.loads((p/'diffusion-contrast.json').read_text())
g['supplemental_budget_cases']={'count':len(b['30d_individual_storage']),'days_integrated':30*len(b['30d_individual_storage']),'all_reduced_closure_pass':all(abs(v['closure_Jm2'])<.01 for v in b['30d_individual_storage'].values())}
g['total_integrated_days_including_budget']=g['days_integrated']+g['supplemental_budget_cases']['days_integrated']
g['isolated_diffusion_control']={'count':len(d['rows']),'max_mean_residual':max(abs(x['mean_residual']) for x in d['rows']),'retained_percent':{x['label']:x['contrast_retained_percent'] for x in d['rows']},'calibration_adopted':False}
g['annual_net_energy_vs_ledger']=b['annual_total_budget']
(p/'GATES.json').write_text(json.dumps(g,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(g,ensure_ascii=False,indent=2))
