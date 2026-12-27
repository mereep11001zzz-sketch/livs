"""Climate provenance and eligibility gate. No physical climate adopted."""
from pathlib import Path
import csv,json,hashlib
P=Path(__file__).resolve().parent;W=P.parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
r=json.load(open(W/'w138-hydro/regional-regression.json'))['results']
h=json.load(open(W/'w138-hydro/W110-heldout-regression.json'))['results']
a=json.load(open(W/'w138-hydro/audit-summary.json'))
held={Path(z['input']).stem.removesuffix('_P_T'):z['split_results']['all']['passed'] for z in h}
names=['W137_baseline','legacy_transport_joint_land','saturation_transport_joint_land','saturation_transport_joint_land_refined']
out=[]
for n in names:
 v=r[n];drift=a['summary'].get(n,{}).get('vapor_annual_delta_km3')
 out.append(dict(climate=n,old17_pass=v['old17'],old5_contrast_pass=v['old5_contrasts'],heldout30_pass=held[n],annual_vapor_delta_km3=drift,old17_gate=v['old17']==17,contrast_gate=v['old5_contrasts']==5,heldout_gate=held[n]==30,annual_vapor_drift_gate=False if drift is None else abs(drift)<=1,fully_coupled_global_model=False,quality='PROVISIONAL_PLANNING_STRESS_ONLY' if n=='W137_baseline' else 'REJECTED_DIAGNOSTIC_ONLY',eligible_for_capacity_proof=False,eligible_for_planning_stress=n=='W137_baseline',actual_climate_adopted=False,rights_verified=False))
out.extend(dict(out[0],climate=n,quality='PROVISIONAL_PLANNING_STRESS_ONLY',old17_pass=None,old5_contrast_pass=None,heldout30_pass=None,annual_vapor_delta_km3=None,old17_gate=False,contrast_gate=False,heldout_gate=False,annual_vapor_drift_gate=False) for n in ['PLAN_DRY50','PLAN_DRY25'])
with (P/'climate-quality-gate.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(out[0]));w.writeheader();w.writerows(out)
assert not any(z['eligible_for_capacity_proof'] for z in out)
(P/'quality-gate.json').write_text(json.dumps(dict(status='NO CLIMATE APPROVED FOR OPERATIONAL CAPACITY',thresholds=dict(old17=17,contrasts=5,heldout30=30,annual_absolute_vapor_drift_km3_max=1,drift_threshold_scope='hypothetical engineering screen, not observed climate criterion',fully_coupled_global_model_required=True),planning_boundary='W137 baseline and explicit joint stress only; W138 wet invalid runs cannot size donors, rights, agriculture or reserve',actual_adoption=False,source_hashes={str(p.relative_to(W)):sha(p) for p in [W/'w138-hydro/regional-regression.json',W/'w138-hydro/W110-heldout-regression.json',W/'w138-hydro/audit-summary.json']}),indent=2))
