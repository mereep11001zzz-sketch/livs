# Distinct floor frictional impact variant. Fixed stance/friction, no position clipping.
import pathlib,json
D=pathlib.Path(__file__).resolve().parent
source=(D/'run.py').read_text();base=source.split('\nresults10=[]\n')[0]
# Insert coupled impulse resolver; floor friction pyramid same coefficient as stance.
resolver='''
def coupled_impulse(M,dat,q,v,P,setup):
 from scipy.optimize import minimize,LinearConstraint,Bounds
 C,st,Jc,Jw,Iw,m,*_=dat;J=np.eye(6)[3:6];Dq=np.linalg.solve(M,J.T);W=J@Dq;u=J@v;map6=[];floorp=np.array([q[3],0.,q[5]])
 for k in range(3):
  dv=Dq[:,k];dp=m[:,None]*(Jc@dv);dH=np.cross(C,dp)+np.einsum('bij,bj->bi',Iw,Jw@dv);e=np.eye(3)[k];map6.append(np.r_[dp.sum(0)-e,dH.sum(0)-np.cross(floorp,e)])
 S=np.array(map6).T;A,U,bounds=setup;n=A.shape[1];E=np.block([[-S,A],[W[1:2,:],np.zeros((1,n))]]);b=np.r_[np.zeros(6),-u[1]]
 _,Uf,bf=contact_setup(np.array([floorp]));Z=np.block([[Uf,np.zeros((4,n))],[np.zeros((len(U),3)),U]]);bounds=bf+bounds
 # First feasibility LP. Objective then minimizes post-impact kinetic energy on same feasible polytope.
 z=linprog(np.zeros(3+n),A_ub=Z,b_ub=np.zeros(len(Z)),A_eq=E,b_eq=b,bounds=bounds,method='highs',options={'primal_feasibility_tolerance':1e-9,'dual_feasibility_tolerance':1e-9})
 if not z.success:return None,dict(status='COUPLED_IMPULSE_INFEASIBLE',message=z.message)
 fun=lambda x:float(u@x[:3]+.5*x[:3]@W@x[:3]);jac=lambda x:np.r_[u+W@x[:3],np.zeros(n)];lo=[-np.inf if a is None else a for a,b in bounds];hi=[np.inf if b is None else b for a,b in bounds]
 fit=minimize(fun,z.x,jac=jac,method='SLSQP',bounds=Bounds(lo,hi),constraints=[LinearConstraint(E,b,b),LinearConstraint(Z,-np.inf,0)],options={'ftol':1e-13,'maxiter':100});x=fit.x if fit.success else z.x;vp=v+Dq@x[:3];loss=float(-fun(x));eq=float(np.max(np.abs(E@x-b)));fr=float(np.max(Z@x));
 if loss<-1e-10 or eq>1e-8 or fr>1e-8:return None,dict(status='COUPLED_IMPULSE_NUMERIC_OR_ENERGY_FAIL',energy_loss_J=loss,balance_residual=eq,friction_violation=fr)
 return (vp,x[:3],loss,x[3:].reshape(-1,3),eq),dict(status='COUPLED_IMPULSE_FEASIBLE',optimization_success=bool(fit.success),energy_loss_J=loss,balance_residual=eq,friction_violation=fr)
'''
base=base.replace('def integrate10(',resolver+'\ndef integrate10(')
start=base.index('    vp,L,loss=impulse(M,j,ve);');end=base.index('    active=True;remaining=',start)
new='''    solution,detail=coupled_impulse(M,dat,qe,ve,P,setup)
    ev=dict(type='impact',time_s=t+tt,gap_m=gap(qe),root_bracket_s=br,pre_velocity_m_s=float(ve[4]),position_reset_m=0.,stance_impulse_feasible=solution is not None,coupled_solver=detail)
    if solution is None:events.append(ev);first_fail=dict(reason='COUPLED_IMPACT_INFEASIBLE',time_s=t+tt,detail=detail);break
    vp,I,loss,forces,eq=solution;ev.update(post_velocity_m_s=float(vp[4]),impulse_Ns=float(I[1]),floor_impulse_Ns=I.tolist(),energy_loss_J=loss,stance_points=P.tolist(),stance_impulses_Ns=forces.tolist(),stance_impulse_balance=eq);events.append(ev);max_impulse_balance=max(max_impulse_balance,eq)
'''
base=base[:start]+new+base[end:]
# Release at accepted step with zero normal reaction: recheck as separated, not requiring active gap.
base=base.replace('normal_force_N=lam));active=False','normal_force_N=lam));active=False;good,d,lam=check(t,q,v,False,k)')
exec(compile(base,str(D/'run.py'),'exec'))
rows=[]
for steps in [24,48]:
 r=route10(.04,2,steps,True);rows.append(r);print(steps,r['completed_all'],r['phases'][-1]['first_fail'],[(p['name'],[(e['type'],e.get('coupled_solver',{})) for e in p['events']]) for p in r['phases']],flush=True)
(D/'R10-COUPLED-IMPACT.json').write_text(json.dumps(rows,indent=2)+'\n')
