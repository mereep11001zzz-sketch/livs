from model import *
rows=[];metrics=[]
for n in (120,240,480):
 q=np.r_[END18[n]['endpoint'],0.];v=np.r_[END18[n]['velocity'],0.];C,R,I,m,*_=kin14(q);C0,R0,I0,m0,*_=kin13(q[:13]);M,b,d=dyn14(q,v);M0,b0,d0=dyn13(q[:13],v[:13]);err=float(np.max(abs(M[:13,:13]-M0)))
 def ck(name,error,limit):rows.append(dict(n=n,test=name,error=float(error),limit=limit,pass_=bool(error<=limit)))
 ck('mass',abs(m.sum()-32),1e-12);ck('positive palm mass',abs(m[9]-.15),1e-12);ck('initial COM geometry',np.max(abs(C-C0)),1e-12);ck('initial attitude',np.max(abs(R-R0)),1e-12);ck('initial inertia tensors',np.max(abs(I-I0)),1e-12);ck('old mass block',err,1e-8);ck('old bias block',np.max(abs(b[:13]-b0)),1e-8);ck('positive mass matrix',max(0,-np.linalg.eigvalsh(M).min()),0)
 for theta in (0.,.3,-.4):
  qq=q.copy();qq[13]=theta;MM,bb,dd=dyn14(qq,np.zeros(14));c,R,_,P=palm(qq);wr=arm_kin(qq[:13],0)[2];rr=c-wr;J=np.cross([0,0,1.],rr);expected=.15*np.dot(J,J)+I[9,2,2]
  ck('hinge inertia about wrist',abs(MM[13,13]-expected),1e-9);ck('translation-wrist coupling',np.max(abs(MM[:3,13]-.15*J)),1e-9);ck('static gravitational wrist torque',abs(bb[13]-(.15*9.81*rr[0])),1e-8)
  for F in ([0,8,0],[2,8,-1]):
   ff=np.array(F);cornerJ=palmJ(qq,dd);forc=np.tile(ff/4,(4,1));tau=np.sum(cornerJ[:,:,13]*forc);ta=np.cross(P-wr,forc).sum(0)[2];ck('finite corner forces wrist torque',abs(tau-ta),1e-8)
  metrics.append(dict(n=n,theta=theta,wrist_inertia_kgm2=float(MM[13,13]),analytic_wrist_inertia_kgm2=float(expected),coupling_norm=float(np.linalg.norm(MM[:13,13])),minimum_eigenvalue=float(np.linalg.eigvalsh(MM).min())))
 # Independent finite support control: 8N at x +/- .035 allows moment <=0.28 Nm, 0.4 impossible.
 for torque in (-.28,0,.28,.4):
  fit=linprog([0,0],A_eq=[[1,1],[-.035,.035]],b_eq=[8,torque],bounds=[(0,None)]*2,method='highs');expect=abs(torque)<=.28+1e-12;ck('finite patch torque feasibility incl negative',int(fit.success!=expect),0)
( O19/'R19-CONTROLS.json').write_text(json.dumps(dict(checks=rows,metrics=metrics),indent=2)+'\n');print(sum(x['pass_'] for x in rows),len(rows),metrics[0],flush=True)
