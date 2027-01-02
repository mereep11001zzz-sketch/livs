"""Same model, same state, alternating actual R19A/B RHS implementations.
Count solves and CPU separately from physical convergence."""
import json,time,sys,numpy as np
from pathlib import Path
from run import geometry
from product_transport import ReducedPV,ProductPVStep
from spectral import initial,C,axis,S
from cell_reference import average_field
import base_r04 as b
P=Path(__file__).parent;l=int(sys.argv[1]);R=1250000;b.axis=axis;M=ReducedPV(geometry(l,R),S/R);A=M.A
h,u,bot,_,_=average_field(M,lambda p:initial(p,next(x for x in C['cases'] if x['name']=='wave_B')))
rows=[];cost=[];N=32 if l<=3 else 16
for mode in ['A','B','B','A']:
 fn=ProductPVStep.rhs if mode=='A' else ReducedPV.rhs
 M._last_u=None;M._last_proj=None;n=M.solve_calls;t=M.solve_cpu;start=time.process_time()
 for j in range(N):
  # distinct perturbation states; do not get false cache hits across identical input.
  k=(j+1)*1e-5;dh,du=fn(M,h*(1+k),u*(1-k),bot)
 cpu=time.process_time()-start;solves=M.solve_calls-n;elapsed=M.solve_cpu-t
 rows.append(dict(mode=mode,iterations=N,solve_calls=solves));cost.append(dict(mode=mode,iterations=N,cpu_s=cpu,projection_solve_cpu_s=elapsed,solve_calls=solves))
(P/f'MATCHED-RHS-{l}.json').write_text(json.dumps(dict(level=l,cells=len(A),checks=rows),indent=2)+'\n');(P/f'MATCHED-RHS-COST-{l}.json').write_text(json.dumps(cost,indent=2)+'\n');print(l,cost,flush=True)
