"""Independent small-system verification of true-residual restart algebra.
Actual spherical geometry input is used; deliberately cap initial CG to
one iteration ONLY in disposable source copy to exercise correction.
No production parameter changes. Compare converged F and direct dense
solution on a synthetic independent block system.
"""
import json,os,subprocess,tempfile,sys,shutil
from pathlib import Path
import numpy as np
from scipy.linalg import solve
P=Path(__file__).parent
# Independent numerical block elimination test, separate explicit equations.
rng=np.random.default_rng(2626);m,n,k=13,11,19;qe=rng.normal(size=(m,k));qc=rng.normal(size=(n,k));lam=.01**2
Q=np.vstack([qe,qc]);H=Q@Q.T+lam*np.eye(m+n);r=rng.normal(size=m+n);direct=np.linalg.solve(H,r)
E=H[:m,:m];K=H[:m,m:];C=H[m:,m:];S=C-K.T@np.linalg.solve(E,K);target=r[m:]-K.T@np.linalg.solve(E,r[:m])
yc=np.zeros(n);y=np.r_[np.linalg.solve(E,r[:m]-K@yc),yc];rr=r-H@y
dy=np.linalg.solve(S,rr[m:]-K.T@np.linalg.solve(E,rr[:m]));yc+=dy;y=np.r_[np.linalg.solve(E,r[:m]-K@yc),yc]
synthetic=dict(full_residual=float(np.linalg.norm(H@y-r)/np.linalg.norm(r)),direct_solution_relative=float(np.linalg.norm(y-direct)/np.linalg.norm(direct)))
# Use actual mesh pressure entry point via frozen code copied to a disposable location.
script='''import json,numpy as np
from run import geometry
from compatible_schur_exact import AverageSchurExact
M=AverageSchurExact(geometry(2,1250000),40/1250000)
np.savez("F.npz",data=M.F.data,indices=M.F.indices,indptr=M.F.indptr)
print(json.dumps(M.diag))
'''
out=[]
for cut in [False,True]:
 with tempfile.TemporaryDirectory(prefix='livs-r26-probe-') as tmp:
  t=Path(tmp)
  for f in P.glob('*.py'):shutil.copy2(f,t/f.name)
  for n in ['PLAN.json','DYNAMIC-GATES.json','GATES-FROZEN.json']:shutil.copy2(P/n,t/n)
  if cut:
   p=t/'compatible_schur_exact.py';s=p.read_text();assert 'maxiter=2400' in s;p.write_text(s.replace('maxiter=2400','maxiter=1',1))
  env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1');env.pop('LIVS_GEOM_CACHE',None);env.pop('LIVS_LOCAL_CACHE',None)
  r=subprocess.run([sys.executable,'-c',script],cwd=t,env=env,text=True,capture_output=True,check=True)
  d=json.loads(r.stdout.splitlines()[-1]);z=np.load(t/'F.npz');data=z['data'].copy();indices=z['indices'].copy();indptr=z['indptr'].copy()
  out.append((d,data,indices,indptr))
a,b=out
result=dict(synthetic=synthetic,actual_normal=a[0],actual_forced_restart=b[0],same_sparse_structure=bool(np.array_equal(a[2],b[2]) and np.array_equal(a[3],b[3])),actual_F_relative=float(np.linalg.norm(a[1]-b[1])/np.linalg.norm(a[1])),scope='forced initial cap1 is negative control, not production; F difference diagnostic')
(P/'REFINEMENT-PROBE.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result),flush=True)
