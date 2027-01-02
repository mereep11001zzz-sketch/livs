from model import *
rows=[];metrics=[]
def inertia_about(C,R,I,m,o):
 return sum(R[i]@I[i]@R[i].T+m[i]*(np.dot(C[i]-o,C[i]-o)*np.eye(3)-np.outer(C[i]-o,C[i]-o)) for i in range(len(m)))
def ana_arm(a,b):
 L1,L2=ARM_L;u=np.array([np.cos(a),np.sin(a),0]);w=np.array([np.cos(a+b),np.sin(a+b),0]);J=[np.c_[.5*L1*u,np.zeros(3)],np.c_[L1*u+.5*L2*w,.5*L2*w],np.c_[L1*u+L2*w,L2*w]];I=[cylI(ARM_M[0],L1,ARM_RAD[0])[2,2],cylI(ARM_M[1],L2,ARM_RAD[1])[2,2]];M=sum(m*j.T@j for m,j in zip(ARM_M,J))+I[0]*np.array([[1,0],[0,0]])+I[1]*np.ones((2,2));cross=sum(m*j for m,j in zip(ARM_M,J));return M,cross
for n in (120,240,480):
 q=np.r_[R17END[n]['endpoint'],np.zeros(4)];v=np.r_[R17END[n]['velocity'],np.zeros(4)];C,R,I,m,st,geo=kin13(q);C0,R0,I0,m0,_=kin9(q[:9]);com=np.sum(C*m[:,None],0)/sum(m);com0=np.sum(C0*m0[:,None],0)/sum(m0);masserr=abs(sum(m)-sum(m0));comerr=np.max(abs(com-com0));oldI=inertia_about(C0,R0,I0,m0,com0);newI=inertia_about(C,R,I,m,com0);armI=inertia_about(C[7:],R[7:],I[7:],m[7:],C0[0]);oldTorso=R0[0]@I0[0]@R0[0].T
 M,b,dat=dyn13(q,v);metric=dict(n=n,mass_old_kg=float(sum(m0)),mass_new_kg=float(sum(m)),old_torso_mass_kg=M_TORSO,residual_torso_mass_kg=M_RES,arm_mass_each_kg=float(ARM_M.sum()),initial_com_error_m=float(comerr),old_inertia_kg_m2=oldI.tolist(),new_inertia_kg_m2=newI.tolist(),old_torso_vertical_inertia_kg_m2=float(oldTorso[1,1]),arms_alone_vertical_inertia_kg_m2=float(armI[1,1]),exact_old_torso_Iyy_impossible=bool(armI[1,1]>oldTorso[1,1]),mass_matrix_min_eigenvalue=float(np.linalg.eigvalsh(M).min()),body_arm_coupling_norm=float(np.linalg.norm(M[:9,9:])))
 metrics.append(metric);rows.extend([dict(case='mass',n=n,pass_=masserr<1e-12),dict(case='COM',n=n,pass_=comerr<1e-12),dict(case='inertia_impossibility',n=n,pass_=metric['exact_old_torso_Iyy_impossible']),dict(case='SPD/coupling',n=n,pass_=metric['mass_matrix_min_eigenvalue']>0 and metric['body_arm_coupling_norm']>0),dict(case='exact_prior_leg_state',n=n,pass_=np.array_equal(q[:9],R17END[n]['endpoint']) and np.array_equal(v[:9],R17END[n]['velocity']))])
 for angles in [(0,0),(.4,-1.2),(1.7,-2.4),(1.49,-1.65)]:
  qq=q.copy();qq[9:11]=angles;MM,bb,dd=dyn13(qq,np.zeros(13));A,B=ana_arm(*angles);err=float(np.max(abs(MM[9:11,9:11]-A)));ce=float(np.max(abs(MM[:3,9:11]-B)));rows.append(dict(case='analytic_planar_arm_mass_and_coupling',n=n,angles=angles,mass_matrix_error=err,coupling_error=ce,pass_=err<1e-8 and ce<1e-8))
 # independent projected force control: two feet and prescribed hand support normal.
 for H in (0,8,200):
  W=32*9.81;L=(W-H+2.5*H)/2;Rr=(W-H-2.5*H)/2;z=linprog([0,0],A_eq=[[1,1],[-.1,.1]],b_eq=[W-H,-.25*H],bounds=[(0,None)]*2,method='highs');expect=min(L,Rr)>=0;rows.append(dict(case='independent_static_three_support',n=n,hand_N=H,analytic_foot_N=[L,Rr],solution=z.x.tolist() if z.success else None,expected=expect,pass_=z.success==expect and (not expect or np.max(abs(z.x-[L,Rr]))<1e-9)))
(OUT18/'R18-CONTROLS.json').write_text(json.dumps(dict(metrics=metrics,checks=rows),indent=2,default=lambda x:x.item())+'\n');print(sum(x['pass_'] for x in rows),len(rows),metrics[0],flush=True)
