import argparse,json,os,pathlib,resource,sys,time
import numpy as np
from ai_multi import MultiSimulation
from r08_ai_cpu import jwrite
if __name__=="__main__":
 a=argparse.ArgumentParser();a.add_argument('--out',type=pathlib.Path,required=True);p=a.parse_args()
 rows=[]
 for n,h in [(1000,24),(10000,24),(100000,24),(250000,8)]:
    t=time.perf_counter();s=MultiSimulation(n);init=time.perf_counter()-t
    t=time.perf_counter();s.run(h,());dt=time.perf_counter()-t
    rows.append({"n":n,"hours":h,"actor_hours":n*h,"init_wall_s":init,"run_wall_s":dt,"actor_hours_per_wall_s":n*h/dt,"array_bytes":s.summary()["persistent_array_bytes"],"fingerprint":s.fingerprint(),"ru_maxrss_kib_highwater":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss})
    del s
 jwrite(p.out,{"scope":"shared CPU, no full history, rendering/network/physics excluded","cpu_count_reported":os.cpu_count(),"numpy":np.__version__,"results":rows})
