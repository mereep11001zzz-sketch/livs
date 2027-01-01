"""Matched CPU process-time benchmark: setup and RHS calls only, not end-to-end engine throughput."""
from pathlib import Path
import json,time,statistics
from run import geometry
from local_adjoint import Adj
from moment import Moment
P=Path(__file__).parent;R=1250000;rows=[]
for name,model,lev in [('baseline',Adj,4),('moment',Moment,4),('baseline_high',Adj,5)]:
 m=geometry(lev,R);model.fraction=.5
 t=time.process_time();M=model(m,40/R);setup=time.process_time()-t;h,u,b,_=M.exact(0,'moving')
 M.rhs(h,u,b);samples=[]
 for _ in range(3):
  t=time.process_time()
  for n in range(80):M.rhs(h,u,b)
  samples.append((time.process_time()-t)/80.)
 row=dict(candidate=name,level=lev,cells=len(m['A']),setup_cpu_s=setup,rhs_cpu_s_samples=samples,rhs_cpu_s_median=statistics.median(samples),rhs_operator_nnz=M.F.nnz);rows.append(row);print(row,flush=True)
(P/'CPU-MATCHED-COST.json').write_text(json.dumps(rows,indent=2)+'\n')
