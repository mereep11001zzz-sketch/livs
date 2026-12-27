import runpy,numpy as np,json,hashlib
from pathlib import Path
P=Path('w139-hydro');d=runpy.run_path(str(P/'old-common.py'))
p=P/'source/legacy-end-state.npz';x=np.load(p);state={k:x[k] for k in x.files}
r,_,logs,diag=d['run']('W138_saturation_diagnostic','saturation',128,1,state)
ref=np.load('w138-hydro/moist-transport-land-arrays.npz')
compare={k:float(np.max(np.abs(r[k]-ref['saturation_transport_joint_land_'+k]))) for k in ['precip','land_P','land_E','runoff','net_storage']}
(P/'old-excess-diagnostic.json').write_text(json.dumps(dict(diag=diag,max_diff_vs_W138=compare,checkpoint_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),scope='same W138 old wind, delayed condensation, actual earliest threshold each, no new climate'),indent=2))
print(diag,compare)
