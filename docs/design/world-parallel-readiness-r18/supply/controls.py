from discrete import *
from scipy.optimize import brentq
# Exact flat tank capacity V=A*h, service=min(demand,k*(V/A-intake)+).
# Analytic finite stock service with switch from full rate to exponential drawdown.
def exact_final(v0,A,rate,duration):
 reserve=A*INTAKE
 if v0<=reserve or rate<=0:return v0
 crit=reserve+A*rate/COEFF
 if v0>crit:
  t=(v0-crit)/rate
  if duration<=t:return v0-rate*duration
  return reserve+(crit-reserve)*np.exp(-COEFF*(duration-t)/A)
 return reserve+(v0-reserve)*np.exp(-COEFF*duration/A)
r=[]
for A in (1.,3.):
 for v0 in (0.,.2,1.,5.):
  for demand in (.0,.35,2.):
   c=(np.array([0.]),np.array([0.]),A);ref=exact_final(v0,A,demand,10.)
   ode=solve_ivp(lambda t,v:[-min(demand,COEFF*max(v[0]/A-INTAKE,0.))],(0,10.),[v0],rtol=1e-11,atol=1e-12,max_step=.01).y[0,-1]
   assert abs(ode-ref)<1e-8
   for dt in (1.,.5,.25):
    v=v0;served=0.;reserve_violation=0.
    for i in range(round(10/dt)):
     q=transfer(v,0.,c,None,None,dt,demand);v-=q;served+=q
     if q>1e-12:reserve_violation=max(reserve_violation,A*INTAKE-v)
    assert abs(v+served-v0)<1e-10 and reserve_violation<1e-10 and served<=demand*10+1e-10,(A,v0,demand,dt,v,served,reserve_violation,v+served-v0)
    r.append(dict(area_m2=A,initial_m3=v0,demand_rate_m3_s=demand,dt_s=dt,exact_final_m3=ref,adaptive_final_m3=float(ode),implicit_final_m3=float(v),exact_served_m3=v0-ref,implicit_served_m3=served,absolute_error_m3=abs(v-ref),mass_error_m3=abs(v+served-v0),reserve_violation_m3=reserve_violation,actual_qualified=False))
write('ANALYTIC-WITHDRAWAL-CONTROLS.tsv',r)
# Coupled cellwise reference refinement. Same finite synthetic rate and geometry, no physical fluid PDE.
refs=J(D/'CELLWISE-REFERENCE.json');out=[]
for a in refs:
 if a['scenario'] not in ('limited_demand','high_stock'):continue
 z=fixtures()[a['case']];lab=np.arange(z.size).reshape(z.shape);b=run_ode(z,lab,a['case'],a['scenario'],step=.05)
 scale=a['stock_m3']+a['finite_input_m3'];err=float(abs(np.asarray(a['states_m3'])-np.asarray(b['states_m3'])).sum(axis=1).max()/max(1.,scale))
 out.append(dict(case=a['case'],scenario=a['scenario'],reference_step_max_s=.1,refined_step_max_s=.05,checkpoint_L1_relative=err,served_old_m3=a['served_m3'],served_refined_m3=b['served_m3'],actual_qualified=False))
dump('CELLWISE-REFERENCE-REFINEMENT.json',out)
