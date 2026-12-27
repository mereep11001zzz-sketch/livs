"""Keep exact regional source arrays and aggregate global display; full archive reproducible locally.
No numeric substitution in route/food; archive hash remains recorded."""
import json,hashlib,numpy as np,sys
from pathlib import Path
P=Path('w139-hydro');X=Path(sys.argv[1]) if len(sys.argv)>1 else P/'moist-enthalpy-land-arrays.npz';x=np.load(X);ids=np.load('w136-hydro/regional-bucket-arrays.npz')['indices']
keys=[k for k in x.files if k.endswith('_land_P')];names=[k[:-7] for k in keys];z={'indices':ids,'land_fraction_local':x['land_fraction'].ravel()[ids]}
for n in names:
 for k in ['land_P','land_E','runoff','net_storage','snowfall','melt','precip','temperature','vapor_end','external_heat_J_m2','cap_heat_J_m2','evap_energy_J_m2','precip_energy_J_m2']:
  key=n+'_'+k
  if key not in x:continue
  v=x[key]
  z[key+'_local']=v.reshape(4,-1)[:,ids]
  # display-only 4×4 aggregate, constant-area columns; no route input.
  z[key+'_global_display_mean']=v.reshape(4,75,4,150,4).mean((2,4))
 for k in ['soil_end_local_mm','snow_end_local_mm','ground_end_local_mm']:
  if n+'_'+k in x:z[n+'_'+k]=x[n+'_'+k]
np.savez_compressed(P/'compact-enthalpy-arrays.npz',**z)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
arr_manifest={}
for k in x.files:
 v=x[k];arr_manifest[k]=dict(shape=list(v.shape),dtype=str(v.dtype),decoded_sha256=hashlib.sha256(v.tobytes()).hexdigest())
(P/'full-array-manifest.json').write_text(json.dumps(dict(full_local_file=X.name,full_sha256=sha(X),full_bytes=X.stat().st_size,full_exact_arrays=arr_manifest,compact_file='compact-enthalpy-arrays.npz',compact_sha256=sha(P/'compact-enthalpy-arrays.npz'),notes='full exact 300×600 array used by routing/food; regenerate via enthalpy.py; compact retains exact regional subset and global 75×150 display average, not route/food input'),indent=2))
