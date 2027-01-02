from solver import *
import sys
def trial18(n,case='route'):
 prior=R17END[n];q=np.r_[prior['endpoint'],np.zeros(4)];v=np.r_[prior['velocity'],np.zeros(4)];qi=q.copy();vi=v.copy()
 raiseq=q.copy();raiseq[1]+=.04
 fold=raiseq.copy();fold[9:11]=[0,-2.4]
 forward=raiseq.copy();forward[9:11]=[1.7,-2.4]
 z=arm_kin(raiseq,0)[3][2];hover=raiseq.copy();hover[9:11]=arm_ik(raiseq,0,np.array([.8,.745,z]))
 contactq=raiseq.copy();contactq[9:11]=arm_ik(raiseq,0,np.array([.8,.718,z]))
 phases=[('rise',2.4,q.copy(),raiseq,0.,0.),('fold',2.4,raiseq,fold,0.,0.),('forward',2.4,fold,forward,0.,0.),('hover',2.4,forward,hover,0.,0.),('contact',2.4,hover,contactq,0.,8.),('hold',2.4,contactq,contactq,8.,8.),('release',2.4,contactq,hover,8.,0.),('terminal',2.4,hover,hover,0.,0.)]
 if case=='direct':phases=[('direct',2.4,qi,contactq,0,8)]
 if case=='no-raise':
  for kk in (raiseq,fold,forward,hover,contactq):kk[1]-=.04
 if case=='higher':
  raiseq[1]+=.01
  fold[1]+=.01;forward[1]+=.01;hover[1]+=.01;contactq[1]+=.01
  hover[9:11]=arm_ik(raiseq,0,np.array([.8,.745,z]));contactq[9:11]=arm_ik(raiseq,0,np.array([.8,.718,z]))
 rows=[];events=[];active=[True,True,False]
 for name,T,q0,q1,l0,l1 in phases:
  dt=T/n;hist=[];bad=None;counts=[0,0,0]
  for k in range(n):
   try:
    t=k*dt;r,rv,ra=ref(t,T,q0,q1);M,b,dat=dyn13(q,v);des=ra+16*(r-q)+8*(rv-v);des[3:9]=0;pts,gaps,J,inside=contacts18(q,dat)
    u=t/T;sm=10*u**3-15*u**4+6*u**5;load=l0+(l1-l0)*sm
    Q=M@des+b;Fsum=Q[:9].reshape(3,3).sum(0);hf=np.array([0.,load,0.]);Q-=J[6:9].T@hf;Fsum-=hf
    # Foot reaction allocation is a reference, not a directly imposed physical force.
    Q[3:6]-=Fsum/2;Q[6:9]-=Fsum/2
    af=np.linalg.solve(M,Q-b);vf=v+dt*af;alt=project18(M,af,vf,dat,pts,gaps,J,dt,inside);iterations=0
    if case.startswith('strict') and inside and alt is not None:
     # Nonlinear palm point continuity: recompute actual endpoint geometry, solve same physical impulse equations with updated gap/tangent defect.
     adv0=arm_kin(q,0)[3];ge=gaps.copy();tb=np.zeros(2)
     for iterations in range(1,9):
      vn0=alt['vn'];qh=q+dt*vn0;adv=arm_kin(qh,0)[3];linear=adv0+dt*(J@vn0)[6:9];defect=adv-linear;active0=alt['imp'][7]>1e-8
      if (not active0 and adv[1]-HAND_HALF[1]-.7>=-1e-6) or (active0 and abs(adv[1]-HAND_HALF[1]-.7)<=1e-10 and np.max(abs((adv-adv0)[[0,2]]))<=1e-9):break
      ge[2]=gaps[2]+defect[1];tb=-defect[[0,2]]/dt;alt=project18(M,af,vf,dat,pts,ge,J,dt,inside,tangent_bias=tb)
      if alt is None:break

    if alt is None:bad=dict(k=k,reason='NO_PHYSICAL_CONTACT_SOLUTION',q=q.tolist(),v=v.tolist(),gaps=gaps.tolist(),inside=inside);break
    vn=alt['vn'];qn=q+dt*vn;a=(vn-v)/dt;cor=alt['correction'];Q+=R13MAP@cor;forces=alt['imp'].reshape(3,3)/dt;corner=alt['corner_impulse']/dt;F,N,_=net(dat,a);P=np.vstack(pts);fr=float(np.max(abs(corner.sum((0,1))-F)));mr=float(np.max(abs(np.cross(P,corner.reshape(-1,3)).sum(0)-N)));eq=float(np.max(abs(M@a+b-Q-J.T@alt['imp']/dt)));gg=geometry(qn);actualhand=arm_kin(qn,0)[3];handgap=actualhand[1]-HAND_HALF[1]-.7
    futureinside=bool(actualhand[0]-HAND_HALF[0]>=.7 and actualhand[0]+HAND_HALF[0]<=1.5 and abs(actualhand[2])+HAND_HALF[2]<=.7)
    positivehand=forces[2,1]>1e-8/dt;ok=all(x['ok'] for x in gg) and fr<1e-5 and mr<1e-5 and eq<1e-6 and np.max(abs(Q[:9].reshape(3,3).sum(0)))<1e-8 and (not futureinside or handgap>=-1e-6) and (not positivehand or abs(handgap)<=(1e-10 if case.startswith('strict') else 1e-6))
    if not ok:bad=dict(k=k,reason='GEOMETRY_OR_NONLINEAR_HAND_GAP',q=q.tolist(),v=v.tolist(),geometry=gg,handgap_m=handgap,forces_N=forces.tolist(),moment_error_Nm=mr,force_error_N=fr,forward_residual=eq,diag=alt['diag']);break
    now=[bool(x>1e-8) for x in alt['imp'][1::3]]
    for i,(aa,bb) in enumerate(zip(active,now)):
     if aa!=bb:events.append(dict(phase=name,k=k,time_s=t+dt,contact=['new-foot','old-foot','palm'][i],type='activation' if bb else 'release',position_reset=0,impulse_Ns=float(alt['imp'][3*i+1]),actual_hand_gap_m=handgap))
    active=now;counts=[a0+int(b0) for a0,b0 in zip(counts,now)]
    hist.append(dict(k=k,q=qn.tolist(),v=vn.tolist(),hand_center_m=actualhand.tolist(),actual_hand_gap_m=handgap,normal_force_N=forces[:,1].tolist(),contact_force_N=forces.tolist(),corner_points=P.tolist(),corner_forces_N=corner.tolist(),net_force_N=F.tolist(),net_moment_Nm=N.tolist(),correction=cor.tolist(),internal_net_force_N=Q[:9].reshape(3,3).sum(0).tolist(),forward_residual=eq,normal_residual=alt['diag']['normal_residual_Ns'],friction_violation_Ns=alt['diag']['friction_violation_Ns'],max_tangent_work_J=alt['diag']['max_tangent_work_J'],active=active,geometry=gg,nonlinear_iterations=iterations))
    q,v=qn,vn
   except (ValueError,TypeError,AssertionError,np.linalg.LinAlgError) as ex:bad=dict(k=k,reason='IK_OR_DYNAMICS',detail=str(ex));break
  rows.append(dict(name=name,duration_s=T,accepted_steps=len(hist),completed=bad is None,active_samples=counts,history=hist,first_fail=bad,endpoint=q.tolist(),velocity=v.tolist()));print(n,case,name,len(hist),counts,bad,flush=True)
  if bad:break
 full=len(rows)==len(phases) and all(x['completed'] for x in rows);hold=next((x for x in rows if x['name']=='hold'),None);last=rows[-1]
 hpass=bool(hold and hold['completed'] and hold['active_samples']==[n,n,n] and all(4<=h['normal_force_N'][2]<=12 and min(h['normal_force_N'][:2])>=70 for h in hold['history'][-max(1,int(n*.5/hold['duration_s'])):]))
 tpass=bool(full and last['active_samples']==[n,n,0] and max(np.max(abs(np.array(h['v'][:9]))) for h in last['history'][-max(1,int(n*.5/last['duration_s'])):])<=.001 and max(np.max(abs(np.array(h['v'][9:]))) for h in last['history'][-max(1,int(n*.5/last['duration_s'])):])<=.02 and last['history'][-1]['actual_hand_gap_m']>=.015)
 return dict(n=n,case=case,initial_q=qi.tolist(),initial_v=vi.tolist(),completed=full,hold_pass=hpass,terminal_pass=tpass,events=events,phases=rows,endpoint=q.tolist(),velocity=v.tolist(),prior_sha256=hashlib.sha256((P17/f'R17-optimized-fast-0.25-new-{n}.json').read_bytes()).hexdigest())
if __name__=='__main__':
 n=int(sys.argv[1]);case=sys.argv[2] if len(sys.argv)>2 else 'route';r=trial18(n,case);(OUT18/f'R18-{case}-{n}.json').write_text(json.dumps(r,indent=2,default=lambda x:x.item())+'\n');(OUT18/'SOURCE-LOCK.json').write_text(json.dumps(LOCK18,indent=2)+'\n');print('result',n,case,r['completed'],r['hold_pass'],r['terminal_pass'],flush=True)
