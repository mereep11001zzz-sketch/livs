"""Validate locked preregistration, explicit gate failures, reproducible compact geometry."""
import pathlib,numpy as np,hashlib,json
P=pathlib.Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
checks={'registration_sha_unchanged':sha(P/'registration.json')==(P/'registration.sha256').read_text().split()[0]}
r=json.load(open(P/'gate-results.json'));audit=json.load(open(P/'compact-audit.json'))
for m in ['A','B','A2','C','D']:
 a=np.load(P/f'candidate-{m}.npz');b=np.load(P/f'compact-{m}.npz');checks[m+'_compact_exact']=all(np.array_equal(a[k],b[k]) for k in b.files)
 checks[m+'_raw_SHA']=sha(P/f'candidate-{m}.npz')==audit[m]['full_raw_SHA256']
 checks[m+'_material_failure_detected']=not r[m]['checks']['material_each_closed'] and not r[m]['checks']['material_each_connected']
def closed(f):
 e=np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1);_,cnt=np.unique(e,axis=0,return_counts=True);return bool((cnt==2).all())
d=np.load(P/'candidate-D.npz');f=d['exterior_f'];checks['D_skin_closed']=closed(f);checks['D_missing_face_rejected']=not closed(f[1:]);checks['A_invalid_branch_detected']=not r['A']['checks']['sampled_branch_2_to_1'];checks['B_invalid_branch_detected']=not r['B']['checks']['sampled_branch_2_to_1'];checks['C_invalid_branch_detected']=not r['C']['checks']['sampled_branch_2_to_1'];checks['D_actual_branch_valid']=r['D']['checks']['sampled_branch_2_to_1']
checks['D_visual_not_assumed']=r['D']['visual'].startswith('FAIL')
assert all(checks.values()),checks
(P/'negative-results.json').write_text(json.dumps(checks,indent=2)+'\n')
