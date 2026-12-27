import json,hashlib,numpy as np
from pathlib import Path
P=Path('w139-hydro')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
fixed={n:sha(n) for n in ['w137-hydro/source/climate-candidate.npz','w137-hydro/regional-snow-arrays.npz','w136-hydro/regional-bucket-arrays.npz','w138-hydro/moist-transport-land-arrays.npz','w121-recovered/terrain-base/C-z.bin','w121-recovered/terrain-base/Hstrict-z.bin','w136-hydro/source/W110-groups.json','w136-hydro/source/W110-criteria.json']}
archives={}
for file in ['source/legacy-end-state.npz','source/balanced-flows.npz','source/L-from-C-height-patch.npz']:
 p=P/file;x=np.load(p)
 archives[file]=dict(sha256=sha(p),bytes=p.stat().st_size,arrays={k:dict(shape=list(x[k].shape),dtype=str(x[k].dtype),decoded_sha256=hashlib.sha256(x[k].tobytes()).hexdigest()) for k in x.files})
(P/'source-manifest.json').write_text(json.dumps(dict(fixed_inputs=fixed,local_derived_archives=archives,notes='replay-old-state.py recreates exact old final state; project-wind.py creates balanced flows. L patch from W138 fixed Git source-manifest, old W109 from W137 fixed 13 Git chunks. No raw source duplication required.'),indent=2))
