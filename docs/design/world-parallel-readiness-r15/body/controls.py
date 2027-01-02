from run import *
# Analytical static two-point supports with known reaction distribution, independent of multibody controller.
rows=[]
for x in [-.1,0,.1,.2,.3,.4,.5,.6,.7,.8,.9,1.,1.1]:
 m=4;g0=9.81;left=0.;right=1.
 analytic=np.array([m*g0*(1-x),m*g0*x]);fit=linprog([0,0],A_eq=[[1,1],[left,right]],b_eq=[m*g0,m*g0*x],bounds=[(0,None)]*2,method='highs')
 valid=0<=x<=1;passed=fit.success==valid and (not valid or np.max(abs(fit.x-analytic))<1e-10)
 rows.append(dict(x=x,analytic_N=analytic.tolist(),computed_N=fit.x.tolist() if fit.success else None,expected_feasible=valid,pass_=bool(passed)))
# exact R14 terminal q static geometry test baseline, held-out direct torso entry and lateral safe placement.
for n in (120,240,480):
 q=np.array(prior15[n]['endpoint']);st=childstate(q[:3],[q[6:],q[3:6]],p,pa)
 for o in obs:
  clearance=Q4.exact_space(st,o)[0];rows.append(dict(name='terminal_baseline',n=n,clearance_m=clearance,pass_=bool(clearance>=-.001)))
  q2=q.copy();q2[0]=.706;st2=childstate(q2[:3],[q2[6:],q2[3:6]],p,pa);clearance2=Q4.exact_space(st2,o)[0];rows.append(dict(name='held_out_table_penetration',n=n,clearance_m=clearance2,pass_=bool(clearance2<-.001)))
(OUT/'R15-CONTROLS.json').write_text(json.dumps(rows,indent=2,default=lambda x:x.item())+'\n');print(sum(x['pass_'] for x in rows),len(rows))
