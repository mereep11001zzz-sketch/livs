#!/usr/bin/env python3
"""Prepare K terrain from matching D native geometry, retaining exact land/ocean/lake labels; original route.cpp."""
import sys,pathlib,json,hashlib,subprocess,numpy as np
D=pathlib.Path(__file__).parent; a=pathlib.Path(sys.argv[1]);l=pathlib.Path(sys.argv[2]);o=pathlib.Path(sys.argv[3]);o.mkdir(exist_ok=True,parents=True)
h=lambda p:hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
z=np.fromfile(l/'D-z.bin','<i2');land=np.fromfile(l/'D-land.bin','u1').astype(bool);sea=np.fromfile(l/'D-sea.bin','u1').astype(bool)
L=json.load(open(D/'D-routing-review.json'))['routing_hashes']; assert h(l/'D-z.bin')==L['z']
q=np.load(a);idx=q['cell_id'] if 'cell_id' in q else q['rows'].astype('i8')*3000+q['cols'];assert len(idx)==len(set(idx));assert np.all(land[idx])
if 'old_height_m' in q: assert np.array_equal(z[idx],q['old_height_m'])
z0=z.copy();z[idx]=q['height_m'];assert np.all(z[land]>0) and np.all(z[sea]<0)
b=np.load(D/'D-from-C-height-patch.npz');ix=np.unique(np.concatenate([idx,b['cell_id']])).astype(np.int32)
np.savez_compressed(o/'K-from-C-height-patch.npz',cell_id=ix,height_m=z[ix])
z.tofile(o/'K-z.bin')
for k in ['land','sea','lake']:
 p=o/f'K-{k}.bin'
 if not p.exists():p.symlink_to(l/f'D-{k}.bin')
exe=o/'route';subprocess.run(['g++','-std=c++17','-O3',str(D/'route.cpp'),'-o',str(exe)],check=True)
subprocess.run([str(exe),str(o/'K'),str(o/'K')],check=True)
hashes={k:h(o/f'K-{k}.bin') for k in ['z','land','sea','acc','spill']}
assert hashes['land']==L['land'] and hashes['sea']==L['sea']
j={'patch_source_sha256':h(a),'K_from_C_patch_sha256':h(o/'K-from-C-height-patch.npz'),'routing_hashes':hashes,'actual_changed_cells':int(np.count_nonzero(z!=z0)),'actual_max_abs_height_change_m':int(np.max(np.abs(z.astype('i4')-z0.astype('i4')))),'adopted':False}
(D/'K-routing-review.json').write_text(json.dumps(j,indent=2)+'\n');print(j)
