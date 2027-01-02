from solver import *
rows=[];metrics=[];oracle=[]
def ck(n,label,e,b=1e-8):rows.append(dict(n=n,test=label,error=float(e),limit=b,pass_=bool(e<=b)))
# Same synthetic support fixture independent of body (no human measurements).
for name,x,caps,expected in [('pass',[0.,1.],[50.,90.],True),('swapped',[0.,1.],[90.,50.],False),('left_moved',[.5,1.],[90.,50.],True),('left_withdrawal',[0.,1.],[0.,90.],False),('right_withdrawal',[0.,1.],[50.,0.],False)]:
 A=np.array([[1.,1.],x]);b=np.array([120.,84.]);a=np.linalg.solve(A,b);r=linprog([0,0],A_eq=A,b_eq=b,bounds=[(0,cap) for cap in caps],method='highs');actual=bool(r.success);ck(0,'shared support '+name,int(actual!=expected),0);oracle.append(dict(case=name,point_x_m=x,normal_cap_N=caps,downward_N=120,load_x_m=.7,analytic_normal_N=a.tolist(),solver_normal_N=r.x.tolist() if actual else None,expected=expected,pass_=actual==expected))
for n in (120,240,480):
 q=np.r_[END20[n]['endpoint'],0.];v=np.r_[END20[n]['velocity'],0.];C,R,I,m,*_=kin15(q);C0,R0,I0,m0,*_=kin14(q[:14]);M,b,d=dyn15(q,v);M0,b0,_=dyn14(q[:14],v[:14]);ck(n,'exact mass',abs(m.sum()-32),1e-12);ck(n,'initial geometry',np.max(abs(C-C0)),1e-12);ck(n,'initial inertia',np.max(abs(I-I0)),1e-12);ck(n,'initial orientation',np.max(abs(R-R0)),1e-12);ck(n,'old mass matrix',np.max(abs(M[:14,:14]-M0)),1e-8);ck(n,'old bias',np.max(abs(b[:14]-b0)),1e-8);ck(n,'positive SPD',int(np.linalg.eigvalsh(M).min()<=0),0)
 for theta,roll in [(-.22,.2),(-.22,-.2),(.22,.2),(.22,-.2)]:
  z=point_target(q,theta,roll,.8,0);c,R,cc,low=palm15(z);j=int(np.argmin(low[:,1]));other=[i for i in range(4) if i!=j];MM,bb,dd=dyn15(z,np.zeros(15));P,J,G,inside=contact20(z,dd);wr=arm_kin(z[:13],0)[2];axis=rz(theta)[:,0];m0=kin15(z)[3][9];Ilocal=kin15(z)[2][9]
  ck(n,'unique corner zero gap',abs(low[j,1]-.7),1e-12);ck(n,'other corners positive',int(min(low[other,1]-.7)<=.004),0);ck(n,'analytic roll moment of inertia',abs(MM[14,14]-Ilocal[0,0]),1e-9)
  for F in ([0,8,0],[2,8,-1]):
   F=np.array(F);r=low[j]-wr;tau=np.cross(r,F);ck(n,'roll generalized contact moment',abs(J[24+3*j:27+3*j,14]@F-tau@axis));ck(n,'pitch generalized contact moment',abs(J[24+3*j:27+3*j,13]@F-tau[2]))
  metrics.append(dict(n=n,theta=theta,roll=roll,active_corner=j,corner_gap_m=(low[:,1]-.7).tolist(),positive_roll_inertia_kgm2=float(MM[14,14]),minimum_mass_eigen=float(np.linalg.eigvalsh(MM).min())))
(O21/'R21-CONTROLS.json').write_text(json.dumps(dict(checks=rows,metrics=metrics,shared_support_oracle=oracle),indent=2)+'\n');print(sum(x['pass_'] for x in rows),len(rows),metrics[0],oracle,flush=True)
