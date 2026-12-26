"""Independent read-back of W109 saved ocean seasons, not physical ocean validation."""
import sys,json,pathlib,hashlib,numpy as np
p,o=map(pathlib.Path,sys.argv[1:]);j=json.load(open(p/'L-review.json'));checks={}
def ck(k,v):checks[k]=bool(v);assert v,k
files=[p/f'ocean-season-{i}.npz' for i in range(4)];data=[np.load(f) for f in files]
for k,v in j['full_resolution_adjustment_hashes'].items():ck(k+'_exact',hashlib.sha256(np.stack([q[k] for q in data]).tobytes()).hexdigest()==v)
for i,q in enumerate(data):
 for k in q.files:ck(f'{i}_{k}_finite',np.isfinite(q[k]).all())
 # saved quantized flux residual expected ~1e-8, raw float64 solver residual recorded separately
 fx=q['fx'].astype(float);fy=q['fy'].astype(float);div=np.roll(fx,-1,axis=1)-fx+fy[:-1]-fy[1:];ck(f'{i}_float32_divergence',np.max(np.abs(div))<1e-6)
 ck(f'{i}_sst_delta',np.max(np.abs(q['sst']-q['sst_control']-q['sst_delta']))<1e-5)
json.dump({'all_pass':True,'count':len(checks),'checks':checks,'season_files_sha256':[hashlib.sha256(f.read_bytes()).hexdigest() for f in files]},open(o,'w'),indent=2)
print(len(checks),'checks pass')
