from solver import *
import itertools,sys
def reference26(s,t,phase='lowerRecontact'):
 base=np.array(s['base']);point=np.array(s['target']);point[0]+=s['dx']
 hover,_=point_pose(base,point,.025,-.18,.24);touch,_=point_pose(base,point,-.001,-.18,.24)
 assert hover is not None and touch is not None
 if phase=='lowerRecontact':return ref(t,2.4,hover,touch),0.
 if phase=='reload4':
  u=t/2.4;return (touch,np.zeros(15),np.zeros(15)),4*(10*u**3-15*u**4+6*u**5)
 return (touch,np.zeros(15),np.zeros(15)),4.
def control(s,q,v,t,phase='lowerRecontact'):
 (r,rv,ra),load=reference26(s,t,phase);M,b,dat=dyn15(q,v);des=ra+16*(r-q)+8*(rv-v);des[3:9]=0;fix=fixture24(s['dx']);P,J,gaps,inside=contact20(q,dat,fix)
 Q=M@des+b;hf=np.zeros((4,3));hf[s['edge'],1]=load;Q-=J[24:].T@hf.ravel();Fs=Q[:9].reshape(3,3).sum(0);Q[3:6]-=Fs/2;Q[6:9]-=Fs/2
 af=np.linalg.solve(M,Q-b)
 return M,b,dat,Q,af,fix,P,J,gaps,inside,load
def gap(q,s):return float(palm15(q)[3][s['edge'],1]-.715)
def event_split(n,s):
 dt=2.4/n;t=s['k']*dt;q=np.array(s['q']);v=np.array(s['v']);M,b,dat,Q,af,fix,P,J,gaps,inside,load=control(s,q,v,t)
 def free(h):
  a=project20(q,M,af,v+h*af,dat,P,J,gaps,h,False,[],np.zeros((4,3)),12.,fix)
  if a is None:return None
  a['q']=q+h*a['vn'];return a
 hi=dt;lo=0.;H=free(hi)
 if H is None:return dict(success=False,reason='FREE_STEP_INFEASIBLE',dt=dt)
 if gap(H['q'],s)>=0:return dict(success=False,reason='NO_CROSSING',initial_gap=gap(q,s),terminal_gap=gap(H['q'],s),dt=dt)
 # Bisection actual nonlinear palm geometry, free feet-only state at each candidate duration.
 L=None
 for i in range(45):
  md=(lo+hi)/2;A=free(md)
  if A is None:return dict(success=False,reason='FREE_SUBSTEP_INFEASIBLE',bracket=[lo,hi],dt=dt)
  if gap(A['q'],s)>0:lo=md;L=A
  else:hi=md;H=A
  if hi-lo<=1e-13:break
 # use nonpenetrating left event state: no coordinate projection or clipping.
 h=lo;A=L
 if A is None:return dict(success=False,reason='NO_POSITIVE_EVENT_TIME',dt=dt)
 Qe=q+h*A['vn'];V=A['vn'];a=(V-v)/h;fc=A['imp']/h;F,N,_=net(dat,a);Qcorr=Q+COR20@A['cor']
 return dict(success=True,dt=dt,offset_s=h,bracket=[lo,hi],gap_m=gap(Qe,s),gap_right_m=gap(H['q'],s),q=Qe.tolist(),v_minus=V.tolist(),initial_q=q.tolist(),initial_v=v.tolist(),free_full_gap_m=gap(free(dt)['q'],s),free_force=fc.tolist(),free_corner_points=P.tolist(),free_correction=A['cor'].tolist(),free_generalized_actuation=Qcorr.tolist(),free_force_residual=float(np.max(abs(fc.sum(0)-F))),free_moment_residual=float(np.max(abs(np.cross(P,fc).sum(0)-N))),free_forward_residual=float(np.max(abs(M@a+b-Qcorr-J.T@fc.ravel()))))
def impact(s,q,v,mode='stick'):
 M,b,dat=dyn15(q,v);P,J,gaps,inside=contact20(q,dat,fixture24(s['dx']));idx=s['edge'];Jn=np.array([J[1],J[13],J[25+3*idx]])
 # enumerate unilateral normal active sets, add foot tangential constraints for sticking contacts.
 candidates=[]
 for mask in itertools.product((False,True),repeat=3):
  if not mask[2]:continue
  rows=[];tags=[]
  for j,on in enumerate(mask):
   if not on:continue
   if (j<2 and mode in ('stick','full-stick')) or (j==2 and mode=='full-stick'):
    for axis in (0,2):rows.append(J[12*j+axis]);tags.append((j,axis))
   rows.append(Jn[j]);tags.append((j,1))
  A=np.array(rows);X=np.linalg.solve(M,A.T);G=A@X
  try:lam=np.linalg.solve(G,-A@v)
  except np.linalg.LinAlgError:continue
  vp=v+X@lam;f=np.zeros((3,3))
  for value,tag in zip(lam,tags):f[tag]=value
  post=Jn@vp;fr=max(0.,*[(abs(f[j,0])+abs(f[j,2])-.4*f[j,1]) for j in (0,1,2)])
  ok=bool(min(f[:,1])>=-1e-12 and min(post)>=-1e-9 and np.max(abs(A@vp))<=1e-9 and fr<=1e-12)
  dk=float((vp@M@vp-v@M@v)/2);work=float((A@((v+vp)/2))@lam)
  # independently closed form mass projected by active foot stick rows, palm one normal.
  K=A[:-1];r=Jn[2];Mi=np.linalg.inv(M);B=Mi if len(K)==0 else Mi-Mi@K.T@np.linalg.solve(K@Mi@K.T,K@Mi);eff=float(r@B@r)
  vm=v if len(K)==0 else v-Mi@K.T@np.linalg.solve(K@Mi@K.T,K@v)
  analytic_lam=-float(r@vm)/eff;analytic_v=vm+B@r*analytic_lam
  # foot impulses represented as translation generalized impulses, no arbitrary distribution claim
  candidates.append(dict(mask=list(mask),mode=mode,valid=ok,impulses_Ns=f.tolist(),v_plus=vp.tolist(),normal_before=(Jn@v).tolist(),normal_after=post.tolist(),tangent_foot_after=(J@vp).reshape(12,3)[[0,4]][:,[0,2]].tolist(),palm_tangent_after=(J@vp).reshape(12,3)[8+idx,[0,2]].tolist(),friction_violation_Ns=fr,deltaK_J=dk,contact_work_J=work,momentum_residual=float(np.max(abs(M@(vp-v)-A.T@lam))),energy_residual=abs(dk-work),closed_form_lambda_Ns=analytic_lam,closed_form_error_Ns=abs(analytic_lam-f[2,1]),closed_form_velocity_error_m_s=float(np.max(abs(analytic_v-vp))),effective_inverse_mass_kg_inv=eff,contact_point=P[8+idx].tolist(),M_min_eigen=float(np.linalg.eigvalsh(M).min())))
 valid=[a for a in candidates if a['valid']]
 return dict(mode=mode,chosen=min(valid,key=lambda a:a['deltaK_J']) if valid else None,candidates=candidates)
def main(n):
 s=START26[n];e=event_split(n,s)
 if e['success']:
  q=np.array(e['q']);v=np.array(e['v_minus']);e['stick']=impact(s,q,v,'stick');e['frictionless']=impact(s,q,v,'normal')
 print(n,e,flush=True);(O26/f'R26-EVENT-{n}.json').write_text(json.dumps(dict(n=n,source=s,event=e),separators=(',',':'),default=lambda x:x.item())+'\n');(O26/'SOURCE-LOCK.json').write_text(json.dumps(LOCK26,indent=2)+'\n')
if __name__=='__main__':
 for n in (120,240,480):main(n)
