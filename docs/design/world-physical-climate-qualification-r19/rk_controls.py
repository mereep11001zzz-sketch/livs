"""Direct column trial composition and rejection controls."""
import numpy as np,json
from moving_column import simulate,fixture,seed,table,group,temp
from adaptive_column import trial,forward_trial
f=fixture(8,'mixed_seeded');x,o,b=seed(f,16,'gamma',1)
v=f['w'][0].copy();H=f['H'].copy();md=f['md'];p=f['p'];rho=f['rho'];dz=f['dz'];tm,td,ta=table('column_8elements')
a=x.copy();ao=o.copy();c=x.copy();co=o.copy()
args=(b,v,H,md,p,rho,dz,1,tm,td,ta,0)
l,d,vi,hh,ok=trial(a,ao,*args,4,.125)
l1,d1,v1,h1,k1=forward_trial(c,co,*args,1,.125)
l2,d2,v2,h2,k2=forward_trial(c,co,*args,1,.125)
checks={'stage_valid':bool(ok and k1 and k2),'state_convex_exact':np.array_equal(a,.5*x+.5*c),'overflow_convex_exact':np.array_equal(ao,.5*o+.5*co),'ledger_convex_exact':np.array_equal(l,.5*l1+.5*l2),'diag_convex_exact':np.array_equal(d,.5*d1+.5*d2),'nonnegative':a.min()>=0,'events_positive':l[3]>0}
r,*_=simulate('mixed_seeded',8,16,2.5,1,shape='gamma',duration=2.5,collision_scheme=5,adaptive_tol=1e-12,adaptive_cap=.5,adaptive_hmin=.5)
checks.update({'forced_reject_stops':not r['completed'] and r['reason']=='adaptive collision failure at minimum step','uncommitted_collision_diag_zero':np.all(np.array(r['collision_diagnostics'])==0),'uncommitted_collision_event_zero':r['ledger'][3]==0})
r1,h1,p1,x1,o1,b1,c1,a1=simulate('mixed_seeded',8,16,2.5,1,shape='gamma',duration=60.,collision_scheme=2,collision_mode=3)
r2,h2,p2,x2,o2,b2,c2,a2=simulate('mixed_seeded',8,16,2.5,1,shape='gamma',duration=60.,collision_scheme=5,collision_mode=3,adaptive_tol=.005)
checks.update({'disabled_'+n:np.array_equal(a,b) for n,a,b in zip(('hist','profile','state','overflow','bins','diagnostic'),(h1,p1,x1,o1,b1,c1),(h2,p2,x2,o2,b2,c2))})
checks={k:bool(v) for k,v in checks.items()}
json.dump(dict(checks=checks,reject_result=r),open('rk-controls.json','w'),indent=2);print(checks,flush=True);assert all(checks.values())
