from r23 import *
from statistics import median
if __name__=='__main__':
 refs=load(D/'CONTINUOUS-REFERENCE.json');rows=[]
 for n in SIZES:
  g=geometry(n);sc='left';dt=.0078125;r=next(a for a in refs if a['size']==n and a['scenario']==sc);target=np.array(r['states_m3']);scale=max(1.,sum(target[-1]));times={k:[] for k in ('scalar','vector','prune')};states={};calls={};errors={}
  for j in range(3):
   kinds=list(times);kinds=kinds[j:]+kinds[:j]
   for k in kinds:
    a,t=run(g,sc,k,dt);v=np.array(a['states_m3']);e=float(abs(v-target).sum(axis=1).max()/scale);srv=float(abs(v[:,-1]-target[:,-1]).max());assert e<=G['matched_checkpoint_L1_relative_max'] and srv<=G['matched_service_checkpoint_abs_m3_max'];errors[k]=e;times[k].append(t);calls[k]=a['stage_calls'];assert k not in states or states[k]==a['states_m3'];states[k]=a['states_m3']
  med={k:median(t) for k,t in times.items()};rows.append(dict(size=n,scenario=sc,dt_s=dt,repetitions=3,timing_s=times,median_s=med,vector_speedup=med['scalar']/med['vector'],prune_speedup=med['scalar']/med['prune'],stage_calls=calls,relative_L1=errors,max_scalar_vector_L1_m3=float(abs(np.array(states['scalar'])-np.array(states['vector'])).sum(axis=1).max()),max_scalar_prune_L1_m3=float(abs(np.array(states['scalar'])-np.array(states['prune'])).sum(axis=1).max()),actual_qualified=False));dump('BENCH-REPEATED.json',rows);print(n,rows[-1]['vector_speedup'],rows[-1]['prune_speedup'],flush=True)
