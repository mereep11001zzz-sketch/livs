from model import *
from scipy.integrate import solve_ivp
from scipy.optimize import brentq
from dynamics import specs,checkpoints,T,pulse
def merged_h(name,V):
 if V<=0:return min(CASES[name][:2])
 lo=min(CASES[name][:2]);hi=max(CASES[name][2]+V/A+CASES[name][3]+5,lo+1.)
 return brentq(lambda h:v_exact(name,0,h)+v_exact(name,1,h)-V,lo,hi,xtol=1e-10)
out=[]
ref=J(D/'CONTINUOUS-REFERENCE.json')
for name in CASES:
 for case,ini,add,opened in specs(name):
  exact=next(x for x in ref if x['terrain']==name and x['scenario']==case)
  def rhs(t,v,rate):
   h=merged_h(name,max(0.,v[0]));q=q_exact(name,h,-1e9) if opened else 0.
   return [rate-q,q]
  if not opened or ini.sum()+add==0:
   # no outflow: exact finite-water ledger, no redundant adaptive RHS evaluations
   states=[[float(ini.sum()+add*min(t/pulse,1.)),0.] for t in checkpoints]
  else:
   # independent analytic capacity sampled into a high-resolution monotone inverse;
   # compare 1024 and 2048 knot references to expose numerical approximation.
   def integrate(knots):
    h=np.linspace(min(CASES[name][:2]),CASES[name][2]+(ini.sum()+add)/A+CASES[name][3]+5,knots)
    cap=np.array([v_exact(name,0,H)+v_exact(name,1,H) for H in h])
    def rr(t,v,rate):
     q=q_exact(name,float(np.interp(max(0.,v[0]),cap,h)),-1e9);return [rate-q,q]
    V=np.array([ini.sum(),0.]);states=[]
    for t0,t1,rate in [(0,pulse,add/pulse),(pulse,T,0.)]:
     t=checkpoints[(checkpoints>=t0)&(checkpoints<=t1)];sol=solve_ivp(lambda t,v:rr(t,v,rate),(t0,t1),V,t_eval=t,atol=1e-8,rtol=1e-9,max_step=5)
     assert sol.success;states.extend(sol.y.T.tolist() if not states else sol.y.T.tolist()[1:]);V=sol.y[:,-1]
    return states
   coarse=integrate(1024);states=integrate(2048)
   numerical_diff=float(np.max(abs(np.array(states)-np.array(coarse))))
  rows=[]
  for t,(v,q) in zip(checkpoints,states):
   h=merged_h(name,v);rows.append([v_exact(name,0,h),v_exact(name,1,h),q])
  arr=np.array(rows);r=np.array(exact['state_m3']);error=abs(arr-r).sum(axis=1)
  out.append(dict(terrain=name,scenario=case,finite_water_m3=float(ini.sum()+add),merged_state_m3=rows,separate_true_state_m3=exact['state_m3'],max_distribution_error_m3=float(error.max()),max_distribution_L1_relative=float(error.max()/max(1.,ini.sum()+add)),false_right_storage_at_start_m3=float(arr[0,1]-r[0,1]),merged_outlet_m3=float(arr[-1,2]),separate_outlet_m3=float(r[-1,2]),merged_inverse_refinement_max_m3=numerical_diff if opened and ini.sum()+add>0 else 0.,actual_qualified=False))
dump('MERGED-BASIN-NEGATIVE.json',out)
