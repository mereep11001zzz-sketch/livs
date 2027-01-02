"""Independent direct raw curl of single-cell directions vs cached Gram."""
from pathlib import Path
import numpy as np,json
from run import geometry
from precondition_pv import DiagonalPV
from geometry_cache import install
from local_geometry_cache import install as local
install();local()
M=DiagonalPV(geometry(4,1250000),40/1250000);rng=np.random.default_rng(12122);p=M.p
errors=[];actual=[];predicted=[]
for i in rng.choice(len(p),48,replace=False):
 j=rng.normal(size=3);j-=np.dot(p[i],j)*p[i];v=np.zeros_like(p);v[i]=j
 raw=M.raw_vert(v);a=float(np.dot(M.A,raw**2));b=float(j@M.curl_gram[i]@j)
 actual.append(a);predicted.append(b);errors.append(abs(a-b)/max(a,1e-30))
eig=np.linalg.eigvalsh(M.curl_gram)
r=dict(direct_diagonal_relative=max(errors),positive_semidefinite_relative=float(max(0,-eig.min())/eig.max()),samples=len(errors),direct=actual,gram=predicted)
Path(__file__).with_name('DIAGONAL-CHECK.json').write_text(json.dumps(r,indent=2)+'\n');print(max(errors),eig.min(),eig.max(),flush=True)
