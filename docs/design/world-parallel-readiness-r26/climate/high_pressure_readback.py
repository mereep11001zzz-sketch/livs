"""Read back verified numeric CSR caches; compare old frozen cache hash vs new.
This is coefficient/geometry evidence, not duplicate high physical evolution.
Inputs supplied as file paths; no implicit external access.
"""
import json,hashlib,sys
from pathlib import Path
import numpy as np
from scipy.sparse import csr_matrix
from run import geometry
P=Path(__file__).parent
old=Path(sys.argv[1]);new=Path(sys.argv[2]);old_sha=sys.argv[3];new_sha=sys.argv[4]
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert digest(old)==old_sha and digest(new)==new_sha
def read(p):
 with np.load(p,allow_pickle=False) as z:
  F=csr_matrix((z['data'],z['indices'],z['indptr']),shape=tuple(z['shape']));M1=z['M1'].copy();M2=z['M2'].copy();M3=z['M3'].copy()
 return F,M1,M2,M3
a,m1,m2,m3=read(old);b,n1,n2,n3=read(new);diff=b-a;m=geometry(5,1250000)
assert a.shape==b.shape and a.shape==(len(m['a']),len(m['p']))
p=m['p'];A=m['A'];L=m['L'];mid=m['mid'] if 'mid' in m else None
# Independent scalar face reproduction of constants and Cartesian mean
# fields; compare to true geodesic arc mean of edge endpoints.
q0=m['q0'];q1=m['q1'];theta=m['theta'];mid=q0+q1;mid/=np.linalg.norm(mid,axis=1)[:,None];target=mid*np.sinc(theta[:,None]/(2*np.pi))
rms=lambda x:float(np.sqrt(np.mean(x*x)))
def assess(F):
 row=np.asarray(F.sum(axis=1)).ravel()
 return dict(row_sum_max=float(np.max(abs(row-1))),face_mean_cartesian_rms=rms(F@m1-target),max_weight=float(np.max(abs(F.data))))
out=dict(old_sha256=old_sha,new_sha256=new_sha,shape=list(a.shape),same_sparse_structure=bool(np.array_equal(a.indices,b.indices) and np.array_equal(a.indptr,b.indptr)),relative_F_difference=float(np.linalg.norm(diff.data)/np.linalg.norm(a.data)),max_F_difference=float(np.max(abs(diff.data))),same_moments=bool(np.array_equal(m1,n1) and np.array_equal(m2,n2) and np.array_equal(m3,n3)),old=assess(a),new=assess(b),scope='numeric pressure geometry cache readback; no physical state')
(P/'HIGH-PRESSURE-READBACK.json').write_text(json.dumps(out,indent=2)+'\n');print(out,flush=True)
