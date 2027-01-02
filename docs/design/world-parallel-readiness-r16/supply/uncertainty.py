from model import *
# Synthetic prior only: global Lipschitz bound analytic from known paraboloids.
# Real geodata has no authorized slope bound; cannot use this to qualify actual water.
rows=[];summ=[]
for name,(b0,b1,S,beta) in CASES.items():
 G=np.hypot(8*max(S-b0,S-b1),beta)
 for n in (24,48,96,192):
  z=mesh(name,n);a=z[:,n//2-1];b=z[:,n//2];delta=G*np.sqrt(2)/2/n
  lo=np.maximum(a,b)-delta;hi=np.minimum(a,b)+delta;assert np.all(lo<=hi)
  t0=np.arange(n)/n;t1=(np.arange(n)+1)/n;tmin=np.clip(.5,t0,t1)
  truth_lo=S+beta*(tmin-.5)**2;truth_hi=S+beta*np.maximum(abs(t0-.5),abs(t1-.5))**2
  assert np.all(lo<=truth_lo+1e-12) and np.all(hi>=truth_hi-1e-12)
  slo=float(lo.min());shi=float(hi.min());summ.append(dict(terrain=name,n=n,synthetic_gradient_bound=G,lower_sill_bound_m=slo,upper_sill_bound_m=shi,true_sill_m=S,bound_width_m=shi-slo,all_true_face_intervals_covered=True,actual_gradient_bound_known=False,actual_qualified=False))
  for low,high in [(S-.2,S-.1),(S-.1,S-.01),(S-.1,S+.01),(S+.05,S+.2),(S+.2,S+1)]:
   q0=float(K*L/n*(np.maximum(high-np.maximum(low,hi),0.)**1.5).sum());q1=float(K*L/n*(np.maximum(high-np.maximum(low,lo),0.)**1.5).sum());ref=q_exact(name,high,low)
   assert q0-1e-9<=ref<=q1+1e-9
   rows.append(dict(terrain=name,n=n,downstream=low,upstream=high,lower_flow_bound_m3_s=q0,upper_flow_bound_m3_s=q1,continuous_reference_m3_s=ref,covered=True,connectivity_state='definitely_closed' if high<=slo else ('definite_open_head' if high>max(low,shi) else 'uncertain'),actual_qualified=False))
write('SYNTHETIC-SILL-BOUNDS.tsv',summ);write('SYNTHETIC-FLOW-BOUNDS.tsv',rows)
