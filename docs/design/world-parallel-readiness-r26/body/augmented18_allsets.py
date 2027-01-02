from event import *
def cross_columns(X,O):
 return np.stack([np.cross(np.broadcast_to(a,X.shape),X-O) for a in np.eye(3)],axis=-1)
def diagnostic(s,q,v):
 M,b,d=dyn15(q,v);P,J,_,_=contact20(q,d,fixture24(s['dx']));C,st,Jc,Jw,Iw,m,*_=d;O=np.sum(C*m[:,None],axis=0)/m.sum()
 # Instantaneously introduce three global rotation velocities about the COM; no new trajectory/pose integration.
 JC=np.concatenate([Jc,cross_columns(C,O)],axis=2);JW=np.concatenate([Jw,np.repeat(np.eye(3)[None],len(C),axis=0)],axis=2)
 MM=np.einsum('bki,b,bkj->ij',JC,m,JC)+np.einsum('bki,bkl,blj->ij',JW,Iw,JW);ev=np.linalg.eigvalsh(MM);vv=np.r_[v,0.,0.,0.];idx=s['edge'];ids=list(range(8))+[8+idx];pts=P[ids];A=np.concatenate([J.reshape(12,3,15)[ids],cross_columns(pts,O)],axis=2);N=A[:,1,:]
 if ev.min()<=1e-12:return dict(success=False,reason='singular augmented inertia',eigenvalues=ev.tolist())
 X=np.linalg.solve(MM,N.T);W=N@X;u=N@vv;best=[];rejected=0;allsets=[]
 # exact unilateral normal active set enumeration, 8 floor points plus palm, frictionless diagnostic.
 for mask8 in itertools.product((False,True),repeat=8):
  ids0=np.flatnonzero(np.r_[mask8,True]);B=W[np.ix_(ids0,ids0)];lam0=np.linalg.lstsq(B,-u[ids0],rcond=1e-11)[0];lam=np.zeros(9);lam[ids0]=lam0;vp=vv+X@lam;post=N@vp
  allsets.append(dict(active_points=ids0.tolist(),impulse_Ns=lam.tolist(),post_normal_m_s=post.tolist(),min_impulse_Ns=float(min(lam)),min_post_normal_m_s=float(min(post)),active_residual_m_s=float(max(abs(post[ids0]))),admissible=bool(min(lam)>=-1e-12 and min(post)>=-1e-9 and max(abs(post[ids0]))<=1e-9)))
  if min(lam)<-1e-12 or min(post)<-1e-9 or max(abs(post[ids0]))>1e-9:rejected+=1;continue
  dv=vp-vv;mom=m[:,None]*(JC@dv);ang=np.einsum('bij,bj->bi',Iw,JW@dv)+np.cross(C,mom);imp=np.zeros((9,3));imp[:,1]=lam;ferr=float(np.max(abs(mom.sum(0)-imp.sum(0))));merr=float(np.max(abs(ang.sum(0)-np.cross(pts,imp).sum(0))));dk=float((vp@MM@vp-vv@MM@vv)/2);ww=float((N@(vp+vv)/2)@lam)
  # independent Schur complement on active floor constraints (pseudoinverse handles coplanar redundancy)
  K=N[ids0[:-1]];r=N[-1];Mi=np.linalg.inv(MM)
  if len(K):
   inv=np.linalg.pinv(K@Mi@K.T,rcond=1e-11);project=Mi-Mi@K.T@inv@K@Mi;vm=vv-Mi@K.T@inv@(K@vv)
  else:project=Mi;vm=vv
  anal=-float(r@vm)/float(r@project@r)
  best.append(dict(active_points=ids0.tolist(),impulses_Ns=lam.tolist(),normal_pre=u.tolist(),normal_post=post.tolist(),tangent_post_m_s=(A@vp)[:,[0,2]].tolist(),v_plus=vp.tolist(),global_rotation_rate_rad_s=vp[-3:].tolist(),deltaK_J=dk,impulse_work_J=ww,energy_residual=abs(dk-ww),generalized_momentum_residual=float(np.max(abs(MM@dv-N.T@lam))),global_force_residual=ferr,global_angular_residual=merr,closed_form_palm_impulse_Ns=anal,closed_form_error_Ns=abs(anal-lam[-1]),valid=ferr<=1e-8 and merr<=1e-8 and dk<=1e-12 and abs(dk-ww)<=1e-10))
 valid=[x for x in best if x['valid']]
 return dict(success=bool(valid),origin_m=O.tolist(),mass_eigen_min=float(ev.min()),candidate_count=len(best),rejected_count=rejected,all_active_sets=allsets,selected=min(valid,key=lambda x:x['deltaK_J']) if valid else None,candidates=best,scope='instantaneous three extra global rotation velocities; no evolved 18DoF geometry or stick/friction acceptance')
if __name__=='__main__':
 out=[]
 for n in (120,240,480):
  r=json.load(open(O26/f'R26-EVENT-{n}.json'));s=r['source'];e=r['event'];a=diagnostic(s,np.array(e['q']),np.array(e['v_minus']));out.append(dict(n=n,result=a));print(n,a['success'],a.get('selected'),flush=True)
 (O26/'R26-AUGMENTED18-ALLSETS.json').write_text(json.dumps(out,separators=(',',':'),default=lambda x:x.item())+'\n')
