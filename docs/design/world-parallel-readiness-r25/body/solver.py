from model import *
COR20=np.zeros((15,12));COR20[:9,:6]=Rmap;COR20[9:13,6:10]=np.eye(4);COR20[9:11,10]=-1;COR20[13,10]=1;COR20[14,11]=1
LIM20=np.r_[np.ones(6)*20,np.ones(6)*3]
def contact20(q,dat,fix):
 Pn,gn=foot_bounds(q[:9],False);Po,go=foot_bounds(q[:9],True);c,R,cc,ph=palm15(q);inside=bool(cc[:,0].min()>=fix['x_bounds'][0] and cc[:,0].max()<=fix['x_bounds'][1] and cc[:,2].min()>=fix['z_bounds'][0] and cc[:,2].max()<=fix['z_bounds'][1])
 P=np.vstack([Pn,Po,ph]);JJ=np.vstack([np.repeat(np.eye(15)[3:6][None],4,axis=0),np.repeat(np.eye(15)[6:9][None],4,axis=0),palmJ15(q,dat)]).reshape(36,15)
 return P,JJ,np.array([gn,go]),inside
def project20(q,M,af,vfree,dat,P,JJ,gaps,h,inside,mode,defect,cap,fix):
 C,st,Jc,Jw,Iw,m,*_=dat;AA,U,bd=contact_setup(P);Dc=h*np.linalg.solve(M,COR20);Dz=np.linalg.solve(M,JJ.T);DV=np.c_[Dc,Dz];W=JJ@DV;u=JJ@vfree;F0,N0,_=net(dat,af)
 # same force/moment ledger as R19, vectorized
 dp=m[:,None,None]*np.einsum('bki,ij->bkj',Jc,DV);dw=np.einsum('bki,ij->bkj',Jw,DV);dn=np.cross(C[:,:,None],dp,axisa=1,axisb=1,axisc=1)+np.einsum('bik,bkj->bij',Iw,dw);Nm=dn.sum(0)
 K=np.c_[np.zeros((3,12)),AA[3:]]-Nm
 zeros=np.zeros((len(U),12));V=np.c_[zeros,U,zeros];Vabs=np.vstack([np.c_[np.eye(12),np.zeros((12,36)),-np.eye(12)],np.c_[-np.eye(12),np.zeros((12,36)),-np.eye(12)]])
 E=[*K];rhs=list(h*N0)
 for i in (0,1):
  E.extend(W[12*i:12*i+3]);rhs.extend(np.array([0,-gaps[i]/h,0])-u[12*i:12*i+3])
 # Two points on the same sagittal edge have identical velocity; one equality is enough.
 if mode:
  j=mode[0];sl=slice(24+3*j,27+3*j);E.extend(W[sl]);rhs.extend(np.array([fix["delta"]/h,(fix["height"]-P[8+j,1])/h,0])-u[sl]-defect[j]/h)
 E=np.c_[np.array(E),np.zeros((len(E),12))];rhs=np.array(rhs);Bub=np.vstack([V,Vabs]);br=np.zeros(len(Bub))
 if inside:
  inactive=[j for j in range(4) if j not in mode]
  if inactive:
   ids=[25+3*j for j in inactive];B=np.c_[-W[ids],np.zeros((len(ids),12))];r=(P[8+np.array(inactive),1]-fix["height"]+defect[inactive,1])/h+u[ids];Bub=np.vstack([Bub,B]);br=np.r_[br,r]
 bounds=[(-l,l) for l in LIM20]+[(0,0) if j>=24 and (j-24)//3 not in mode else b for j,b in enumerate(bd)]+[(0,l) for l in LIM20];obj=np.r_[np.zeros(48),1/LIM20]
 if mode:
  caprow=np.zeros(len(obj));caprow[12+25+3*np.array(mode)]=1;Bub=np.vstack([Bub,caprow]);br=np.r_[br,cap*h]
 fit=linprog(obj,A_ub=Bub,b_ub=br,A_eq=E,b_eq=rhs,bounds=bounds,method='highs',options={'primal_feasibility_tolerance':1e-9,'dual_feasibility_tolerance':1e-9})
 if not fit.success:
  fit=linprog(obj,A_ub=Bub,b_ub=br,A_eq=E,b_eq=rhs,bounds=bounds,method='highs-ipm',options={'primal_feasibility_tolerance':1e-9,'dual_feasibility_tolerance':1e-9,'ipm_optimality_tolerance':1e-11})
  if not fit.success:return None
 if len(mode)==2:
  # Statically indeterminate sagittal edge: choose equal normal load if same optimal correction admits it.
  row=np.zeros(len(obj));row[12+24+3*mode[0]+1]=1;row[12+24+3*mode[1]+1]=-1
  bfit=linprog(obj,A_ub=Bub,b_ub=br,A_eq=np.vstack([E,row]),b_eq=np.r_[rhs,0.],bounds=bounds,method='highs',options={'primal_feasibility_tolerance':1e-9,'dual_feasibility_tolerance':1e-9})
  if bfit.success and bfit.fun<=fit.fun+1e-8:E=np.vstack([E,row]);rhs=np.r_[rhs,0.];fit=bfit
 x=fit.x;vn=vfree+DV@x[:48];imp=x[12:48].reshape(12,3);err=float(np.max(abs(E@x-rhs)));fr=float(max(0,np.max(U@x[12:48])));vv=(JJ@vn).reshape(12,3);vv[8:,0]-=fix["delta"]/h;tw=float(np.max(np.abs(np.sum(imp[:,[0,2]]*vv[:,[0,2]],axis=1))))
 if not(err<1e-7 and fr<1e-8 and tw<1e-8):return None
 return dict(vn=vn,imp=imp,cor=x[:12],mode=mode,residual=err,friction=fr,tangent_work=tw,objective=float(fit.fun))
def solve20(q,v,M,af,dat,P,JJ,gaps,h,inside,edge,cap,fix,nextfix):
 vf=v+h*af;best=None
 # First compute physically constrained feet-only motion, without hand-gap steering.
 free=project20(q,M,af,vf,dat,P,JJ,gaps,h,False,[],np.zeros((4,3)),cap,fix)
 if free is None:return None
 qp=q+h*free['vn'];minimum=palm15(qp)[2][:,1].min()-fix["height"]
 if inside and minimum<0:
  modes=[edge] if edge else []
 else:modes=[[]]
 for mode in modes:
  d=np.zeros((4,3));can=None
  for it in range(1,9):
   sol=project20(q,M,af,vf,dat,P,JJ,gaps,h,inside,mode,d,cap,fix)
   if sol is None:break
   vn=sol['vn'];qn=q+h*vn;c,_,cc,low=palm15(qn);positive=sol['imp'][8:,1]>1e-8
   ok=not inside or cc[:,1].min()>=fix["height"]-1e-6
   if mode:ok=ok and np.max(abs(low[mode,1]-fix["height"]))<=1e-10 and np.max(abs((low[mode]-P[8+np.array(mode)]-np.array([fix["delta"],0,0]))[:,[0,2]]))<=1e-9
   if ok and all(geom['ok'] for geom in geom23(qn,nextfix)):can=sol;break
   d=low-P[8:]-h*(JJ[24:]@vn).reshape(4,3)
  if can is not None and (best is None or can['objective']<best['objective']):best=dict(can,iterations=it)
 return dict(best,free_vn=free['vn'],free_imp=free['imp'],free_cor=free['cor']) if best is not None else None
