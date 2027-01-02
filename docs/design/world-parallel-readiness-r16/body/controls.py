from run import *
from scipy.optimize import linprog
rows=[]
# Independent two point mass statics at fixed 0.145m spacing: total force and moment balance.
m=32.;weight=m*9.81;z0=-.0725;z1=.0725
for x in [-.10,-.0725,-.04,0,.04,.0725,.10]:
 expected=np.array([weight*(z1-x)/(z1-z0),weight*(x-z0)/(z1-z0)])
 fit=linprog([0,0],A_eq=[[1,1],[z0,z1]],b_eq=[weight,weight*x],bounds=[(0,None)]*2,method='highs')
 possible=z0<=x<=z1
 rows.append(dict(kind='independent_two_support_statics',com_z=x,expected_N=expected.tolist(),solution_N=fit.x.tolist() if fit.success else None,expected_feasible=possible,pass_=bool(fit.success==possible and (not possible or np.max(abs(fit.x-expected))<1e-9))))
# Direct fixed geometry: original accepted R15 state and held-out torso-table overlap. Also below-floor negative.
for n in (120,240,480):
 q=np.array(R15END[n]['endpoint']);st=childstate(q[:3],[q[6:],q[3:6]],p,pa)
 for idx,o in enumerate(obs):
  lo=Q4.exact_space(st,o)[0];rows.append(dict(kind='original_geometry',n=n,seat=idx,clearance_m=lo,pass_=lo>=-.001))
  q2=q.copy();q2[0]=.706;st2=childstate(q2[:3],[q2[6:],q2[3:6]],p,pa);l2=Q4.exact_space(st2,o)[0];rows.append(dict(kind='table_collision_negative',n=n,seat=idx,clearance_m=l2,pass_=l2<-.001))
  q3=q.copy();q3[4]-=2e-6;st3=childstate(q3[:3],[q3[6:],q3[3:6]],p,pa);floor=min(float(a[0][1]) for a in st3['feet']);rows.append(dict(kind='floor_penetration_negative',n=n,seat=idx,floor_m=floor,pass_=floor<-1e-6))
(OUT16/'R16-CONTROLS.json').write_text(json.dumps(rows,indent=2,default=lambda x:x.item())+'\n');print(sum(x['pass_'] for x in rows),len(rows))
