from r22 import *
from statistics import median
# Timing repetitions in alternating order; no external compute. Timing is machine/load dependent, nfev is deterministic.
if __name__=='__main__':
 rows=[];opts=load(Q/'PARTITION-CANDIDATES.json')
 for name,sc in [('two_basin_flat_sill','limited_demand'),('drain_split','high_stock'),('three_basin_saddles','closed_demand'),('single_outlet','dry_denial')]:
  opt=next(x for x in opts if x['case']==name and x['method']=='protected_equal_size2' and x['baseline'] in ('neutral','fixed'));lab=np.asarray(opt['labels']);times={k:[] for k in ('reference','vector','preflight')};counts={};states={}
  for j in range(3):
   kinds=list(times);kinds=kinds[j:]+kinds[:j]
   for k in kinds:
    a,t=run(name,lab,sc,'truth',0,k);times[k].append(t);counts[k]=a['nfev'];assert k not in states or states[k]==a['states_m3'];states[k]=a['states_m3']
  rows.append(dict(case=name,scenario=sc,repetitions=3,timing_s=times,median_s={k:median(v) for k,v in times.items()},vector_speedup=median(times['reference'])/median(times['vector']),preflight_speedup=median(times['reference'])/median(times['preflight']),nfev=counts,actual_qualified=False));dump('BENCH-REPEATED.json',rows);print(name,rows[-1]['vector_speedup'],rows[-1]['preflight_speedup'],flush=True)
