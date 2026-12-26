#!/usr/bin/env python3
from pathlib import Path
import numpy as np,json,hashlib
p=Path('/tmp/livs-w116-terrain');o=Path(__file__).parent
D=np.fromfile('/tmp/livs-w111-terrain-work/D-height_m.bin',dtype='<i2').reshape(1500,3000);F=np.fromfile('/tmp/livs-w116-terrain-work/F.bin',dtype='<i2').reshape(1500,3000)
def sha(x):return hashlib.sha256(Path(x).read_bytes()).hexdigest()
def ash(x):return hashlib.sha256(np.ascontiguousarray(x).tobytes()).hexdigest()
assert ash(F)=='f52c5c7be8364dc55d39e0546978bd95a2866f2b2a3ed937e616eb9e54ad01e7'
z=np.load(p/'F-from-D-height-patch.npz');idx=z['cell_id'];rep=D.copy();rep.ravel()[idx]=z['height_m']
assert np.array_equal(rep,F) and np.array_equal(idx,np.flatnonzero(D!=F))
a=np.load(p/'protected-anchor-manifest.npz');b=json.load(open('/tmp/livs-w111-terrain-work/hubs.json'));assert np.array_equal(np.sort(a['hub_cell_id']),np.sort([x['cell_id'] for x in b]))
polar=np.unpackbits(a['polar_mask_packed'],bitorder='little')[:D.size].astype(bool).reshape(D.shape)
# Packed masks may use default big-endian order; resolve by comparing producer encoding in source below before audit.
src=(p/'build-target.py').read_text()
if "bitorder='little'" not in src and 'bitorder="little"' not in src:polar=np.unpackbits(a['polar_mask_packed'])[:D.size].astype(bool).reshape(D.shape)
rr={}
for k in ['hub_cell_id','L_cell_id','D_cell_id','peak_cell_id']:
 ii=a[k];rr[k]={'count':len(ii),'changed':int(np.count_nonzero(F.ravel()[ii]!=D.ravel()[ii]))}
rr['declared_polar_mask']={'count':int(polar.sum()),'changed':int(np.count_nonzero(F[polar]!=D[polar]))}
q={'patch_SHA256':sha(p/'F-from-D-height-patch.npz'),'F_decoded_SHA256':ash(F),'manifest_SHA256':sha(p/'protected-anchor-manifest.npz'),'patch_matches_full_exact':True,'changed_cell_count':len(idx),'fixed_anchor_groups':rr,'all_anchor_checks_pass':all(v['changed']==0 for v in rr.values())}
(o/'anchor-audit.json').write_text(json.dumps(q,indent=2)+'\n');print(q)
