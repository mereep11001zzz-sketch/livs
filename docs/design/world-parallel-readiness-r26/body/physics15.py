from event import *
def solve_physical(s,q,v):
 M,b,d=dyn15(q,v);P,J,_,_=contact20(q,d,fixture24(s['dx']));C,st,Jc,Jw,Iw,m,*_=d;idx=s['edge'];keep=list(range(24))+list(range(24+3*idx,27+3*idx));pts=np.vstack([P[:8],P[8+idx]]);B=J[keep];Z=np.linalg.solve(M,B.T);W=B@Z;u=B@v
 AA,U,bds=contact_setup(pts);dp=m[:,None,None]*np.einsum('bki,ij->bkj',Jc,Z);dw=np.einsum('bki,ij->bkj',Jw,Z);dn=np.cross(C[:,:,None],dp,axisa=1,axisb=1,axisc=1)+np.einsum('bik,bkj->bij',Iw,dw);Nm=dn.sum(0);E0=AA[3:]-Nm
 results=[]
 # fixed feet stick vs normal-only, palm no tangent vs bounded opposing tangent. All modes maintain unilateral reaction.
 for stick in (True,False):
  for palm_friction in (False,True):
   E=[*E0];rhs=[0.]*3
   for j in (0,4):
    for axis in ((0,1,2) if stick else (1,)):E.append(W[3*j+axis]);rhs.append(-u[3*j+axis])
   E.append(W[25]);rhs.append(-u[25]);bb=list(bds)
   if not stick:
    for j in range(8):
     bb[3*j]=(0,0);bb[3*j+2]=(0,0)
   if not palm_friction:bb[24]=bb[26]=(0,0)
   else:
    # prevent impulse in the same direction as the pre-event palm tangential motion
    for j in (24,26):bb[j]=(-np.inf,0) if u[j]>0 else (0,np.inf)
   res=linprog(np.zeros(27),A_eq=np.array(E),b_eq=np.array(rhs),A_ub=U,b_ub=np.zeros(len(U)),bounds=bb,method='highs',options={'primal_feasibility_tolerance':1e-9,'dual_feasibility_tolerance':1e-9})
   row=dict(foot_stick=stick,palm_friction=palm_friction,success=bool(res.success),message=res.message)
   if res.success:
    x=res.x;vp=v+Z@x;dv=vp-v;dk=float((vp@M@vp-v@M@v)/2);row.update(deltaK_J=dk,physical_moment_residual=float(np.max(abs(E0@x))),normal_post_velocity=(B@vp)[1::3].tolist(),impulses_Ns=x.reshape(9,3).tolist(),v_plus=vp.tolist(),palm_tangent_work_J=float(((B@(v+vp)/2)[[24,26]])@x[[24,26]]),force_residual=float(np.max(abs(AA[:3]@x-dp.sum(0)@x))))
   else:
    # independent minimum L_infty angular impulse residual without changing any contact constraints.
    EE=np.array(E[3:]);rr=np.array(rhs[3:]);AE=np.c_[EE,np.zeros(len(EE))];AU=np.vstack([np.c_[U,np.zeros(len(U))],np.c_[E0,-np.ones(3)],np.c_[-E0,-np.ones(3)]])
    ss=linprog(np.r_[np.zeros(27),1.],A_eq=AE,b_eq=rr,A_ub=AU,b_ub=np.zeros(len(AU)),bounds=bb+[(0,None)],method='highs',options={'primal_feasibility_tolerance':1e-9,'dual_feasibility_tolerance':1e-9})
    row['minimum_angular_residual_Nms']=float(ss.x[-1]) if ss.success else None
   results.append(row)
 return results
if __name__=='__main__':
 out=[]
 for n in (120,240,480):
  r=json.load(open(O26/f'R26-EVENT-{n}.json'));s=r['source'];e=r['event'];q=np.array(e['q']);v=np.array(e['v_minus']);rows=solve_physical(s,q,v);out.append(dict(n=n,rows=rows));print(n,rows,flush=True)
 (O26/'R26-PHYSICAL15.json').write_text(json.dumps(out,indent=2,default=lambda x:x.item())+'\n')
