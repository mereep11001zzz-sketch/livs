from r23 import *
if __name__=='__main__':
 refs=load(D/'CONTINUOUS-REFERENCE.json');rows=[];audit=[]
 for r in refs:
  n,sc=r['size'],r['scenario'];g=geometry(n);target=np.array(r['states_m3']);scale=max(1.,sum(target[-1]));
  for dt in (.0078125,.00390625):
   a,t=run(g,sc,'prune',dt);v=np.asarray(a.pop('states_m3'));e=float(abs(v-target).sum(axis=1).max());srv=float(abs(v[:,-1]-target[:,-1]).max());passed=e/scale<=G['matched_checkpoint_L1_relative_max'] and srv<=G['matched_service_checkpoint_abs_m3_max'];a.update(max_L1_m3=e,relative_L1=e/scale,service_error_m3=srv,pass_=bool(passed));rows.append(a);audit.append(dict(size=n,scenario=sc,dt_s=dt,relative_L1=e/scale,service_error_m3=srv,pass_=passed,limiters=a['donor_limit_count'],mass_relative=a['mass_relative'],actual_qualified=False));dump('REFINED-CONVERGENCE.json',rows);table('REFINED-CONVERGENCE-AUDIT.tsv',audit);print(n,sc,dt,e/scale,passed,flush=True)
