from model import *
COR=np.zeros((14,11));COR[:9,:6]=Rmap;COR[9:13,6:10]=np.eye(4);COR[9:11,10]=-1;COR[13,10]=1
LIM19=np.r_[np.ones(6)*20,np.ones(5)*3]
def contact19(q,dat):
 Pn,gn=foot_bounds(q[:9],False);Po,go=foot_bounds(q[:9],True);c,R,cc,ph=palm(q);inside=bool(cc[:,0].min()>=.7 and cc[:,0].max()<=1.5 and abs(cc[:,2]).max()<=.7)
 P=np.vstack([Pn,Po,ph]);JJ=np.vstack([np.repeat(np.eye(14)[3:6][None],4,axis=0),np.repeat(np.eye(14)[6:9][None],4,axis=0),palmJ(q,dat)]).reshape(36,14)
 return P,JJ,np.array([gn,go]),inside
def project19(q,M,af,vfree,dat,P,JJ,gaps,h,inside,defect=np.zeros(3),mode=None,corner_defect=np.zeros(4)):
 C,st,Jc,Jw,Iw,m,*_=dat;AA,U,bd=contact_setup(P);Dc=h*np.linalg.solve(M,COR);Dz=np.linalg.solve(M,JJ.T);DV=np.c_[Dc,Dz];W=JJ@DV;u=JJ@vfree;F0,N0,_=net(dat,af)
 Nm=[]
 for i in range(DV.shape[1]):
  dv=DV[:,i];dp=m[:,None]*(Jc@dv);dn=np.cross(C,dp)+np.einsum('bij,bj->bi',Iw,Jw@dv);Nm.append(dn.sum(0))
 K=np.c_[np.zeros((3,11)),AA[3:]]-np.array(Nm).T
 zeros=np.zeros((len(U),11));V=np.c_[zeros,U,zeros];Vabs=np.vstack([np.c_[np.eye(11),np.zeros((11,36)),-np.eye(11)],np.c_[-np.eye(11),np.zeros((11,36)),-np.eye(11)]])
 best=None;center=palm(q)[0]
 for ac in (([mode] if (inside or not mode) else []) if mode is not None else ([False,True] if inside else [False])):
  E=[*K];rhs=list(h*N0)
  for i in (0,1):
   E.extend(W[12*i:12*i+3]);rhs.extend(np.array([0,-gaps[i]/h,0])-u[12*i:12*i+3])
  if ac:
   # Full flat contact: COM XY,Z and absolute wrist angle; no corner-force collapse.
   Jp=dat[2][9];E.extend(Jp@DV);rhs.extend(np.array([0,(.7+HAND_HALF[1]-center[1])/h,0])-Jp@vfree-defect/h)
   E.append(DV[13]);rhs.append(-q[13]/h-vfree[13])
  E=np.c_[np.array(E),np.zeros((len(E),11))];rhs=np.array(rhs);Bub=np.vstack([V,Vabs]);br=np.zeros(len(Bub))
  if inside and not ac:
   B=np.c_[-W[25::3],np.zeros((4,11))];r=(P[8:,1]-.7+corner_defect)/h+u[25::3];Bub=np.vstack([Bub,B]);br=np.r_[br,r]
  bounds=[(-l,l) for l in LIM19]+[(0,0) if j>=24 and not ac else b for j,b in enumerate(bd)]+[(0,l) for l in LIM19];obj=np.r_[np.zeros(47),1/LIM19]
  fit=linprog(obj,A_ub=Bub,b_ub=br,A_eq=E,b_eq=rhs,bounds=bounds,method='highs',options={'primal_feasibility_tolerance':1e-9,'dual_feasibility_tolerance':1e-9})
  if not fit.success:continue
  x=fit.x;vn=vfree+DV@x[:47];imp=x[11:47].reshape(12,3);err=float(np.max(abs(E@x-rhs)));fr=float(max(0,np.max(U@x[11:47])));tw=float(np.max(np.abs(np.sum(imp[:,[0,2]]*(JJ@vn).reshape(12,3)[:,[0,2]],axis=1))))
  if not(err<1e-7 and fr<1e-8 and tw<1e-8):continue
  z=dict(vn=vn,imp=imp,cor=x[:11],active=ac,residual=err,friction=fr,tangent_work=tw,objective=float(fit.fun))
  if best is None or fit.fun<best[0]:best=(fit.fun,z)
 return None if best is None else best[1]
