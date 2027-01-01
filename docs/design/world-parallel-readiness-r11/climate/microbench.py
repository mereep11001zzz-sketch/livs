import json,sys,time,statistics,resource
from pathlib import Path
import numpy as np,psutil
from spectral import initial,axis,C
from run import geometry
from local_adjoint import Adj
from moment import Moment
from moment_refined import MomentRefined
from curl import EdgeIntegral
import base_r04 as b
P=Path(__file__).parent;name=sys.argv[1];cls={'R09':MomentRefined,'R11':EdgeIntegral}[name];cls.fraction=.5;b.axis=axis;R=1250000
rss=lambda:psutil.Process().memory_info().rss
start=time.process_time();m=geometry(4,R);geo=time.process_time()-start;before=rss();start=time.process_time();M=cls(m,40/R);setup=time.process_time()-start;after=rss();data=initial(m['p'],C['cases'][0]);h=data[:,0];u=data[:,1:];bot=np.zeros(len(h));M.rhs(h,u,bot);samples=[]
for _ in range(3):
 start=time.process_time()
 for i in range(100):M.rhs(h,u,bot)
 samples.append((time.process_time()-start)/100)
r=dict(candidate=name,cells=len(h),geometry_cpu_s=geo,setup_cpu_s=setup,rhs_cpu_s_samples=samples,rhs_cpu_s_median=statistics.median(samples),rss_before_model_bytes=before,rss_after_model_bytes=after,peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,nnz=M.F.nnz,curl_nnz=sum(x.nnz for x in M.C) if hasattr(M,'C') else 0)
(P/f'MICRO-{name}.json').write_text(json.dumps(r,indent=2)+'\n');print(r,flush=True)
