from model import *
from itertools import product
# 6 relative translational generalized force entries, plus 4 shoulder/elbow torque entries.
R13MAP=np.zeros((13,10));R13MAP[:9,:6]=Rmap;R13MAP[9:,6:]=np.eye(4);LIM=np.r_[np.ones(6)*20,np.ones(4)*3]
def contacts18(q,dat):
 Pn,gn=foot_bounds(q[:9],False);Po,go=foot_bounds(q[:9],True);hand=arm_kin(q,0)[3];bottom=hand[1]-HAND_HALF[1];lo=hand-HAND_HALF;hi=hand+HAND_HALF
 inside=bool(lo[0]>=.7 and hi[0]<=1.5 and lo[2]>=-.7 and hi[2]<=.7)
 Ph=np.array([[x,.7,z] for x in [lo[0],hi[0]] for z in [lo[2],hi[2]]]);J=np.vstack([np.eye(13)[3:9],dat[2][9]])
 return [Pn,Po,Ph],np.array([gn,go,bottom-.7]),J,inside
def project18(M,af,vfree,dat,points,gaps,J,h,inside,track=None,tangent_bias=None):
 C,st,Jc,Jw,Iw,m,*_=dat;P=np.vstack(points);AA,U,bd=contact_setup(P);G=np.zeros((9,36))
 for i in range(3):G[3*i:3*i+3,12*i:12*i+12]=np.tile(np.eye(3),4)
 Dc=h*np.linalg.solve(M,R13MAP);Dz=np.linalg.solve(M,J.T@G);DV=np.c_[Dc,Dz];W=J@DV;u=J@vfree;F0,N0,_=net(dat,af);Nm=[]
 for i in range(DV.shape[1]):
  dv=DV[:,i];dp=m[:,None]*(Jc@dv);dn=np.cross(C,dp)+np.einsum('bij,bj->bi',Iw,Jw@dv);Nm.append(dn.sum(0))
 K=np.c_[np.zeros((3,10)),AA[3:]]-np.array(Nm).T;V=np.c_[np.zeros((len(U),10)),U,np.zeros((len(U),10))];Vabs=np.vstack([np.c_[np.eye(10),np.zeros((10,36)),-np.eye(10)],np.c_[-np.eye(10),np.zeros((10,36)),-np.eye(10)]]);best=None
 for handactive in ([False,True] if inside else [False]):
  active=[True,True,handactive];E=[*K];rhs=list(h*N0);tb=np.zeros(2) if tangent_bias is None else np.asarray(tangent_bias)
  for i,a in enumerate(active):
   if not a:continue
   E.extend([W[3*i+1],W[3*i],W[3*i+2]]);rhs.extend([-gaps[i]/h-u[3*i+1],-u[3*i]+(tb[0] if i==2 else 0),-u[3*i+2]+(tb[1] if i==2 else 0)])
  E=np.c_[np.array(E),np.zeros((len(E),10))];rhs=np.array(rhs);Bub=np.vstack([V,Vabs]);br=np.zeros(len(Bub))
  if inside and not handactive:Bub=np.vstack([Bub,np.r_[-W[7],np.zeros(10)]]);br=np.r_[br,gaps[2]/h+u[7]]
  bounds=[(-l,l) for l in LIM]+[(0,0) if not active[j//12] else b for j,b in enumerate(bd)]+[(0,l) for l in LIM];obj=np.r_[np.zeros(46),1/LIM]
  # Soft target measured in relative velocity; physical equality/inequality always unchanged. Try min correction first.
  fit=linprog(obj,A_ub=Bub,b_ub=br,A_eq=E,b_eq=rhs,bounds=bounds,method='highs',options={'primal_feasibility_tolerance':1e-9,'dual_feasibility_tolerance':1e-9})
  if not fit.success:continue
  x=fit.x;vn=vfree+DV@x[:46];imp=G@x[10:46];gap=gaps+h*(J@vn)[1::3];valid=bool(min(gap[:2])>=-1e-6 and (not inside or gap[2]>=-1e-6));err=float(np.max(abs(E@x-rhs)));fr=float(max(0,np.max(U@x[10:46])));work=[float(imp[3*i:3*i+3][[0,2]]@(J@vn)[3*i:3*i+3][[0,2]]) for i in range(3)]
  pos=any(gg>1e-10 and nn>1e-8 for gg,nn in zip(gap,imp[1::3]))
  if not(valid and err<1e-7 and fr<1e-8 and max(work)<=1e-8 and not pos):continue
  z=dict(vn=vn,imp=imp,gap=gap,correction=x[:10],corner_impulse=x[10:46].reshape(3,4,3),diag=dict(active=active,friction_violation_Ns=fr,normal_residual_Ns=err,max_tangent_work_J=max(work),positive_gap_force=bool(pos),objective=float(fit.fun)))
  if best is None or fit.fun<best[0]:best=(fit.fun,z)
 return None if best is None else best[1]
