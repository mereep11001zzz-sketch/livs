"""Matched sparse-factor ordering benchmark on one frozen geometry, no case tuning.
All solve residuals computed against original unpermuted matrix.
"""
import numpy as np,time,json,sys,resource,gc
from pathlib import Path
from scipy.sparse import diags
from scipy.sparse.linalg import splu
from scipy.sparse.csgraph import reverse_cuthill_mckee
from curl_null import CurlCompatible
from fast_complex import nested_dissection
from run import geometry
P=Path(__file__).parent;l=int(sys.argv[1]);R=1250000;M=CurlCompatible(geometry(l,R),40/R)
G=(M.Gdt@diags(M.w2)@M.Gdr).tocsc();N=G.shape[0];rng=np.random.default_rng(2301);X=rng.normal(size=(N,8));Y=G@X;results=[];cost=[]
# identical input and test count for all orderings, inspect exact residual and factor fill
for name in ['R16MMD','MMD_SYM','COL_SYM','RCM','ND']:
 t=time.process_time();perm=np.arange(N)
 if name=='ND':perm=nested_dissection(G,M.p[:-1])
 elif name=='RCM':perm=reverse_cuthill_mckee(G,symmetric_mode=True)
 GP=G[perm][:,perm].tocsc();kw={} if name=='R16MMD' else dict(diag_pivot_thresh=0.,options={'SymmetricMode':True})
 lu=splu(GP,permc_spec='NATURAL' if name in ('ND','RCM') else ('COLAMD' if name=='COL_SYM' else 'MMD_AT_PLUS_A'),**kw);setup=time.process_time()-t
 errs=[];solerr=[];t=time.process_time()
 for j in range(64):
  rhs=Y[:,j%8];z=np.empty(N);z[perm]=lu.solve(rhs[perm]);errs.append(float(np.linalg.norm(G@z-rhs)/np.linalg.norm(rhs)));solerr.append(float(np.linalg.norm(z-X[:,j%8])/np.linalg.norm(X[:,j%8])))
 sec=time.process_time()-t
 results.append(dict(ordering=name,lu_nnz=lu.L.nnz+lu.U.nnz,relative_residual_max=max(errs),relative_solution_error_max=max(solerr),pivot_min=float(np.min(abs(lu.U.diagonal()))),pivot_max=float(np.max(abs(lu.U.diagonal())))))
 cost.append(dict(ordering=name,setup_cpu_s=setup,solve64_cpu_s=sec,peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024));del lu,GP;gc.collect()
(P/f'ORDER-{l}.json').write_text(json.dumps(dict(level=l,cells=N+1,gram_nnz=G.nnz,checks=results),indent=2)+'\n');(P/f'ORDER-COST-{l}.json').write_text(json.dumps(cost,indent=2)+'\n');print(l,results,cost,flush=True)
