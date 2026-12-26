#!/usr/bin/env python3
"""Validate matched atmospheric data before reproducing W109 ecological screens; no adoption."""
import argparse,json,pathlib,hashlib,subprocess,sys
import numpy as np
p=argparse.ArgumentParser();p.add_argument('name');p.add_argument('climate');p.add_argument('source');p.add_argument('routing');p.add_argument('output');p.add_argument('--review');a=p.parse_args();C=pathlib.Path(a.climate);R=pathlib.Path(a.review) if a.review else C.parent/'review.json';O=pathlib.Path(a.output);D=pathlib.Path(__file__).parent;h=lambda p:hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
assert C.exists() and R.exists();j=json.load(open(R));q=np.load(C);L=np.load(pathlib.Path(a.source)/'combined-land-topology.npz')['landmask'];lf=L.reshape(300,5,600,5).mean((1,3));checks={}
def ck(n,v):checks[n]=bool(v);assert v,n
ck('climate_hash',h(C)==j['output_sha256'])
ck('height_exact_L',j['native_height_sha256']=='d17ad8da416c844cd3f0a0d0b5753b05ff54a49016b5e08e31819b451f449749')
ck('land_fraction_exact',np.allclose(q['land_fraction'],lf,rtol=0,atol=1e-10))
for key in ['land_P','land_E','runoff','snowfall','melt']:
 x=q[key];ck(key+'_valid',x.shape==(4,300,600) and np.isfinite(x).all() and x.min()>=-1e-9)
 ck(key+'_zero_outside_land',np.max(np.abs(x[:,lf==0]),initial=0)<1e-8)
for k in ['maximum_atmosphere_residual_mm_cell','maximum_land_residual_mm_cell','maximum_precip_partition_residual_mm_cell']:
 ck(k,j[k]<1e-6)
# No water source adoption: these per-season W59-like atmospheric column budgets are already mass checked.
# W62 uses only snowfall/melt and land fraction from this copy of the same matched atmosphere.
T=pathlib.Path(a.routing);O.mkdir(exist_ok=True,parents=True)
if h(C)==json.load(open(D/'W109-reference-review.json'))['dynamic']['climate_sha256'] and (D/'reference/review.json').exists():
 import shutil
 shutil.copy2(D/'reference/review.json',O/'review.json')
 # Exact decoded baseline already independently re-run. Do not duplicate the new-land codes.
else:subprocess.run([sys.executable,str(D/'build.py'),a.source,str(O),'--terrain',str(D/'L-from-C-height-patch.npz'),'--accum',str(T/'L-acc.bin'),'--spill',str(T/'L-spill.bin'),'--climate',str(C),'--water',str(C),'--sample-only'],check=True,stdout=subprocess.DEVNULL)
j2=json.load(open(O/'review.json'));base=json.load(open(D/'W109-reference-review.json'))
ck('same_native_height',j2['height_SHA256']==base['height_SHA256'])
ck('same_native_land',j2['land_SHA256']==base['land_SHA256'])
ck('same_accum',j2['accum_sha256']==base['accum_sha256'])
ck('same_spill',j2['spill_sha256']==base['spill_sha256'])
ck('root_bucket_conservation',j2['dynamic']['root_bucket_residual_mm']<.001)
j2['W110_case']=a.name;j2['W110_matched_checks']=checks;j2['atmosphere_review_sha256']=h(R)
(O/'review.json').write_text(json.dumps(j2,ensure_ascii=False,indent=2)+'\n')
print(a.name,len(checks),'passed')
