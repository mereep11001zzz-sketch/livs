"""Independent EOS/geometry audit of retained exact-contact branch.
No acceptance of noncontact Riemann flow; negative guards intentionally require rejection.
"""
import numpy as np, json
import contact129 as C, moist125 as m
from pathlib import Path
P=Path(__file__).parent
checks=[];rows=[];payload={}
def test(name,a):checks.append([name,bool(a)]);assert a,name
for kind,u0 in [('wet',20.),('dry',20.),('wet',-20.),('wet',0.)]:
 U=C.initial(kind,u0);e=C.edges0.copy();X=U*np.diff(e)[:,None];init=X.copy()
 for j in range(480):
  e,X,_=C.lag_step(e,X,.03)
 # independent EOS of final parcels (unshifted energy)
 a=X/np.diff(e)[:,None];M,mx,mz,E,tag,W=a.T;d=M-W
 eq=m.equilibrium(d,W,E-(mx**2+mz**2)/(2*M)-d*m.CVD*m.T0)
 p=eq['p'];v=eq['v'];vel=mx/M
 err=np.max(abs(X-init)/np.maximum(abs(init),1))
 shift_err=np.max(abs(e-C.edges0-u0*C.END))
 test(kind+str(u0)+' separate extensive parcels',err<1e-10)
 test(kind+str(u0)+' EOS pressure',np.max(abs(p-100000))<1e-5)
 test(kind+str(u0)+' material interface',shift_err<1e-8)
 test(kind+str(u0)+' no negative phase',np.min([eq['v'],eq['l'],eq['i']])>=0)
 rows.append(dict(kind=kind,initial_velocity=u0,max_extensive_relative=err,interface_error_m=shift_err,p_error_Pa=np.max(abs(p-100000)),water_vapor_kg_m2=np.sum(v*np.diff(e))))
 payload[kind+str(u0)+'_initial']=init;payload[kind+str(u0)+'_final']=X;payload[kind+str(u0)+'_edges']=e
U=C.initial('wet',20.)
for k,i,x in [('acoustic pressure',3,1.01),('velocity jump',1,1.01),('negative total water',5,-1.)]:
 z=U.copy();z[0,i]*=x
 try:C.lag_step(C.edges0,z*np.diff(C.edges0)[:,None],.03)
 except (ValueError,ArithmeticError):test(k+' rejected',True)
 else:test(k+' rejected',False)
# independent shape average across exact periodic contact boundaries, using analytic lengths.
results=json.loads((P/'results.json').read_text())
test('21 completed runs',len(results)==21)
test('all conservative',all(r['conservation']<1e-9 for r in results))
test('all phase ledger closed',all(r['gross_net_error']<1e-6 for r in results))
test('all phase positive',all(r['minimum_phase']>=-1e-12 for r in results))
rr=[r for r in results if r['scheme']=='retained']
test('retained contact pressure and no artificial global phase',all(r['pressure_max']<1e-5 and abs(r['true_vapor_error'])<1e-8 and abs(r['gross_cond'])+abs(r['gross_evap'])<1e-8 for r in rr))
test('retained water/vapor overlap accuracy',all(r['water_l1']<1e-10 and r['vapor_l1']<1e-10 for r in rr))
np.savez_compressed(P/'audit-arrays.npz',**payload)
(P/'audit.json').write_text(json.dumps(dict(checks=checks,pass_count=len(checks),rows=rows),indent=2)+'\n')
