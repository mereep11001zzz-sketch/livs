# New simultaneous contact solve: all corner impulses, normal active-set complementarity and angular momentum equation.
import pathlib,json
D=pathlib.Path(__file__).resolve().parent
src=(D/'run.py').read_text().split('\nresults11=[]\n')[0]
resolver='''
def solve_coupled(M,af,vfree,dat,points,gaps,J,h):
 from scipy.optimize import minimize,LinearConstraint,Bounds
 from itertools import product
 C,st,Jc,Jw,Iw,m,*_=dat;P=np.vstack(points);A,U,bd=contact_setup(P);G=np.zeros((6,24));G[:3,:12]=np.tile(np.eye(3),4);G[3:,12:]=np.tile(np.eye(3),4);Dq=np.linalg.solve(M,J.T@G);W=J@Dq;u=J@vfree;F0,N0,_=net(dat,af);Nmap=[]
 for i in range(24):
  dz=Dq[:,i];dp=m[:,None]*(Jc@dz);dn=np.cross(C,dp)+np.einsum('bij,bj->bi',Iw,Jw@dz);Nmap.append(dn.sum(0))
 K=A[3:]-np.array(Nmap).T;# required world moment of all bodies equals all contact corner moments.
 # no need force equality here: relative actuator sum is zero; force equality verified independently after forward update.
 norm_rows=np.array([1,4]);G0=np.array(gaps)+h*u[norm_rows];WW=h*W[norm_rows];best=None
 for act in product([False,True],repeat=2):
  ids=[i for i,a in enumerate(act) if a];off=[i for i,a in enumerate(act) if not a];E=np.vstack([K,WW[ids]]) if ids else K;rhs=np.r_[h*N0,-G0[ids]];Bub=np.vstack([U,-WW[off]]) if off else U;bub=np.r_[np.zeros(len(U)),G0[off]];bounds=[(0,0) if (j//12 in off) else b for j,b in enumerate(bd)];z=linprog(np.zeros(24),A_ub=Bub,b_ub=bub,A_eq=E,b_eq=rhs,bounds=bounds,method='highs',options={'primal_feasibility_tolerance':1e-9,'dual_feasibility_tolerance':1e-9});
  if not z.success:continue
  # Global post-impact kinetic energy objective on impulse polytope; linear equality/inequality and bounds.
  H=G.T@J@Dq;lin=G.T@u;fun=lambda x:float(lin@x+.5*x@H@x);jac=lambda x:lin+H@x;lo=[-np.inf if a is None else a for a,b in bounds];hi=[np.inf if b is None else b for a,b in bounds];fit=minimize(fun,z.x,jac=jac,method='SLSQP',constraints=[LinearConstraint(E,rhs,rhs),LinearConstraint(Bub,-np.inf,bub)],bounds=Bounds(lo,hi),options={'ftol':1e-11,'maxiter':80});x=fit.x if fit.success else z.x;vn=vfree+Dq@x;imp=G@x;gnew=np.array(gaps)+h*(J@vn)[norm_rows];fr=max(0,float(np.max(U@x)));err=float(np.max(np.abs(E@x-rhs)));work=[float(imp[3*i:3*i+3][[0,2]]@(J@vn)[3*i:3*i+3][[0,2]]) for i in range(2)]
  if err>1e-7 or fr>1e-8 or min(gnew)<-1e-6 or max(work)>1e-7:continue
  if best is None or fun(x)<best[0]:best=(fun(x),vn,imp,gnew,dict(iterations=int(getattr(fit,'nit',0)),iteration_delta_Ns=err,normal_residual_Ns=err,friction_violation_Ns=fr,max_tangent_work_J=max(work),min_normal_Ns=float(min(imp[1::3])),positive_gap_force=bool(any(g>1e-10 and n>1e-8 for g,n in zip(gnew,imp[1::3]))),active_set=list(act),optimizer_success=bool(fit.success),joint_external_moment_residual_Ns=err))
 if best is None:raise ValueError('NO_PHYSICAL_SIMULTANEOUS_CONTACT')
 return best[1:]
'''
src=src.replace('def trial(steps,redistribute):',resolver+'\ndef trial(steps,redistribute):')
src=src.replace('solve_contact(M,vfree,[gn,go],J,dt)','solve_coupled(M,af,vfree,dat,[Pnew,Pold],[gn,go],J,dt)')
src=src.replace("detail=type(ex).__name__);break","detail=str(ex));break")
exec(compile(src,str(D/'run.py'),'exec'))
results=[]
for n in [120,240]:
 r=trial(n,True);results.append(r);print(n,r['completed'],r['phases'][-1]['first_fail'],r['events'],flush=True)
(D/'R11-COUPLED-CORNER.json').write_text(json.dumps(dict(scope='simultaneous corner impulse and active set, moment conservation, conservative friction, both feet free',results=results),indent=2,default=lambda x:x.item())+'\n')
