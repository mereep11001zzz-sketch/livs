from solver import *
import sys
MASS=20.;COM=np.array([1.075,.45,0.])
def mechanical(q,v):
 # Independent directional derivative of actual rigid-link poses, not M from run.py.
 C,R,I,m,*_=kin15(q);eps=1e-6/max(1,np.linalg.norm(v));cp,rp,*_=kin15(q+eps*v);cm,rm,*_=kin15(q-eps*v)
 V=(cp-cm)/(2*eps);W=vee(((rp-rm)/(2*eps))@R.transpose(0,2,1));Iw=R@I@R.transpose(0,2,1)
 return float(np.sum(m[:,None]*V*V)/2+np.sum(W*np.einsum('bij,bj->bi',Iw,W))/2-np.sum(m*(C@g)))
def audit_energy(n,case):
 r=json.load(open(O25/f'R25-{case}-{n}.json'));q=np.array(r['initial_q']);v=np.array(r['initial_v']);e=mechanical(q,v);E0=e;bw=0.;sw=0.;se=0.;siw=0.;checks=0;bad=[];worst={};out=[];impacts=[];prev=True
 def ck(k,x,lim):
  nonlocal checks
  x=float(x);checks+=1;worst[k]=max(worst.get(k,0.),x)
  if x>lim:bad.append([k,x,lim])
 prior_sv=r['fixture']['initial_stage_velocity'];prior_gap=min(palm15(q)[3][:,1]-.715)
 for ph in r['phases']:
  dt=ph['duration_s']/n;rows=[]
  for h in ph['history']:
   q1=np.array(h['q']);v1=np.array(h['v']);en=mechanical(q1,v1);F=np.array(h['corner_forces']);P=np.array(h['corner_points']);A=np.array(h['generalized_actuation']);dx=h['table_next_dx_m']-h['table_dx_m'];sv0=h['table_velocity_m_s'];sv1=h['table_next_velocity_m_s'];ac=h['table_accel_m_s2'];fix=fixture24(h['table_dx_m']);C=COM+np.array([h['table_dx_m'],0,0]);palm=F[8:].sum(0)
   ck('independent kinetic potential',abs(e-h['body_energy_J']),1e-6)
   footdisp=np.vstack([np.repeat((q1[3:6]-q[3:6])[None],4,axis=0),np.repeat((q1[6:9]-q[6:9])[None],4,axis=0)])
   pd=palm15(q1)[3]-palm15(q)[3];pw=float(np.sum(F[8:]*pd));fw=float(np.sum(F[:8]*footdisp));stagep=-palm[0]*dx;pair=pw+stagep
   ck('strict opposite contact work',abs(pair),1e-6)
   on=bool(h['active']);kind='sustained_or_free'
   if on and not prev:
    kind='activation'
    ck('activation no positive contact work',max(0,pair),1e-6)
    ck('activation gap prior',max(0,-prior_gap),1e-6)
    ck('activation exact closing gap',max(abs(h['actual_corner_gaps_m'][i]) for i in h['active']),1e-10)
    M,b,dat=dyn15(q,v);_,J,_,_=contact20(q,dat,fixture24(h['table_dx_m'],h['table_next_dx_m']))
    vf=np.array(h['free_vn']);fimp=np.array(h['free_imp']);fcor=np.array(h['free_cor']);dv=v1-vf;mid=(v1+vf)/2;dp=F*dt-fimp;dcor=COR20@(np.array(h['correction'])-fcor)*dt
    rhs=J.T@dp.ravel()+dcor;dk=float((v1@M@v1-vf@M@vf)/2);cw=float(mid@dcor);fw_imp=float((J@mid)[:24]@dp[:8].ravel());palm_imp=float((J@mid)[24:]@dp[8:].ravel());stage_imp=float(-dp[8:,0].sum()*dx/dt)
    ck('impulse independent momentum change',np.max(abs(M@dv-rhs)),1e-7)
    ck('impulse kinetic difference closure',abs(dk-cw-fw_imp-palm_imp),1e-8)
    ck('palm impulse including prescribed stage work nonpositive',max(0,palm_imp+stage_imp),1e-6)
    impacts.append(dict(phase=ph['name'],k=h['k'],old_gap_m=prior_gap,actual_contact_work_J=pair,delta_kinetic_J=dk,correction_work_J=cw,foot_impulse_work_J=fw_imp,palm_impulse_work_J=palm_imp,stage_impulse_work_J=stage_imp,relative_palm_impulse_work_J=palm_imp+stage_imp,free_normal_velocity_m_s=float((J@vf).reshape(12,3)[8+h['active'][0],1]),constrained_normal_velocity_m_s=float((J@v1).reshape(12,3)[8+h['active'][0],1])))
   else:ck('sustained/free pair work',abs(pair),1e-6)
   aw=float(A@(q1-q));bw+=aw+pw+fw
   act=np.array([MASS*ac+palm[0],0,0]);grav=np.array([0,-MASS*9.81,0]);force=act+grav-palm;moment=np.cross(P[8:],-F[8:]).sum(0)+np.cross(C,act+grav)
   pts=np.array([(a+b)/2 for name,a,b in fix['obstacles'][0] if name.startswith('table/leg')]);pts[:,1]=0
   AA,U,bds=contact_setup(pts);bds=list(bds)
   for i in range(4):bds[3*i]=(0,0)
   rhs=np.r_[np.array([MASS*ac,0,0])-force,np.cross(C,np.array([MASS*ac,0,0]))-moment]
   sol=linprog(np.zeros(12),A_eq=AA,b_eq=rhs,A_ub=U,b_ub=np.zeros(len(U)),bounds=bds,method='highs')
   ck('guided support feasible',int(not sol.success),0)
   if sol.success:
    S=sol.x.reshape(4,3)
    ck('stage direct force',np.max(abs(S.sum(0)+force-[MASS*ac,0,0])),1e-7)
    ck('stage direct moment at COM',np.max(abs(np.cross(pts-C,S).sum(0)-np.cross(P[8:]-C,F[8:]).sum(0))),1e-7)
    ck('body-stage combined force',np.max(abs(F[:8].sum(0)+S.sum(0)+act+grav-np.array(h['net_force'])-[MASS*ac,0,0])),1e-5)
    ck('body-stage combined moment',np.max(abs(np.cross(P[:8],F[:8]).sum(0)+np.cross(pts,S).sum(0)+np.cross(C,act+grav)-np.array(h['net_moment'])-np.cross(C,[MASS*ac,0,0]))),1e-5)
   ck('stage velocity continuous',abs(sv0-prior_sv),1e-12);prior_sv=sv1
   de=MASS*(sv1*sv1-sv0*sv0)/2;se+=de;sw+=de+palm[0]*dx+stagep;siw+=act[0]*dx+stagep;ck('stage discrete work accounting',abs(se-sw),1e-12)
   rows.append(dict(k=h['k'],palm_N=palm.tolist(),feet_N=F[:8].sum(0).tolist(),stage_drive_N=act[0],stage_ground_N=sol.x.reshape(4,3).tolist() if sol.success else None,body_energy_J=en,body_actuation_work_J=aw,palm_work_J=pw,paired_work_J=pair,contact_kind=kind,body_work_residual_J=en-E0-bw,stage_instant_work_residual_J=se-siw))
   q,v=q1,v1;e=en;prev=on;prior_gap=h['actual_gap_min_m']
  out.append(dict(phase=ph['name'],rows=rows));print(n,case,ph['name'],'energy done',len(rows),flush=True)
 ans=dict(n=n,case=case,checks=checks,passes=checks-len(bad),failures=bad,worst=worst,impacts=impacts,body_energy_residual_J=e-E0-bw,stage_energy_residual_J=se-sw,stage_instant_work_quadrature_error_J=se-siw,phases=out,strict_work_failures=sum(x[0]=='strict opposite contact work' for x in bad))
 (O25/f'ENERGY-{case}-{n}.json').write_text(json.dumps(ans,separators=(',',':'),default=lambda x:x.item())+'\n');print(n,case,ans['passes'],checks,ans['body_energy_residual_J'],ans['impacts'],flush=True)
if __name__=='__main__':audit_energy(int(sys.argv[1]),sys.argv[2])
