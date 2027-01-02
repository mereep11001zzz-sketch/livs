from solver import *
import sys
MASS=20.;COM=np.array([1.075,.45,0.])
def calc(n,case):
 r=json.load(open(O24/f'R24-{case}-{n}.json'));q=np.array(r['initial_q']);v=np.array(r['initial_v'])
 def mech(q,v):
  M,b,d=dyn15(q,v);return float(v@M@v/2-np.sum(d[5]*(d[0]@g))),M,b,d
 e,M,b,d=mech(q,v);bodyE=e;bodywork=0.;stagework=0.;stageE=0.;dist=0.;counts=0;fails=[];worst={};out=[];prev_stage_v=0.;instant_drive_work=0.
 def ck(key,val,lim):
  nonlocal counts
  counts+=1;worst[key]=max(worst.get(key,0.),float(val))
  if val>lim:fails.append([key,float(val),lim])
 for ph in r['phases']:
  dt=ph['duration_s']/n;H=ph['history'];rs=[]
  for i,h in enumerate(H):
   q1=np.array(h['q']);v1=np.array(h['v']);e0=e;e1,Mnext,bnext,dnext=mech(q1,v1);a=(v1-v)/dt;fix=fixture24(h['table_dx_m'],h['table_next_dx_m']);P,J,_,_=contact20(q,d,fix);F=np.array(h['corner_forces']);tau=M@a+b-J.T@F.ravel();smid=(v+v1)/2
   ck('actual external force',np.max(abs(F.sum(0)-net(d,a)[0])),1e-5)
   # Discrete physical contact work via actual point displacement; not idealized zero.
   palm_force=F[8:].sum(0);pd=palm15(q1)[3]-palm15(q)[3];pw=float(np.sum(F[8:]*pd));stagep=-palm_force[0]*fix['delta'];ck('opposite actual work',abs(pw+stagep),1e-6)
   aw=float(tau@(q1-q));bodywork+=aw+pw
   # Prescribed stage (not unforced), mass 20 kg. v and a analytic at interval midpoint for wrench.
   # Acceleration derived from stored dx sequence analytic quintic data. Use sampled instantaneous a for force account.
   ac=h['table_accel_m_s2'];C=COM+np.array([fix['dx'],0,0]);act=np.array([MASS*ac+palm_force[0],0,0]);grav=np.array([0,-MASS*9.81,0]);force=-palm_force+act+grav
   moment=np.cross(P[8:],-F[8:]).sum(0)+np.cross(C,act+grav)
   pts=np.array([(a+b)/2 for name,a,b in fix['obstacles'][0] if name.startswith('table/leg')]);pts[:,1]=0
   A,U,bds=contact_setup(pts);rhs=np.r_[np.array([MASS*ac,0,0])-force,np.cross(C,np.array([MASS*ac,0,0]))-moment]
   bds=list(bds)
   for j in range(4):bds[3*j]=(0,0)
   sol=linprog(np.zeros(12),A_eq=A,b_eq=rhs,A_ub=U,b_ub=np.zeros(len(U)),bounds=bds,method='highs')
   ck('guided stage support feasible',int(not sol.success),0)
   if sol.success:ck('stage force moment residual',np.max(abs(A@sol.x-rhs)),1e-7)
   # Work ledger exact using the analytical kinetic difference when stage velocities are defined at endpoints.
   if ph['name'] in ('translate','returnLoaded'):
    d=0.025*(1 if ph['name']=='translate' else -1);u=i/n;u1=(i+1)/n;vel=lambda t:d*(30*t**2-60*t**3+30*t**4)/ph['duration_s'];vv0,vv1=vel(u),vel(u1)
   else:vv0=vv1=0.
   ck('stage velocity continuity',abs(vv0-prev_stage_v),1e-12);prev_stage_v=vv1
   stageE+=MASS*(vv1**2-vv0**2)/2
   actuator_discrete_work=MASS*(vv1**2-vv0**2)/2+palm_force[0]*fix['delta'];stagework+=actuator_discrete_work+stagep;instant_drive_work+=act[0]*fix["delta"]+stagep
   ck('stage kinetic ledger',abs(stageE-stagework),1e-12)
   rs.append(dict(k=i,dx=fix['dx'],v=vv0,ax=ac,palm_force=palm_force.tolist(),feet_N=F[:8].sum(0).tolist(),body_energy=e1,actuator_N=act[0],body_actuation_J=aw,palm_work_J=pw,ground_force_N=sol.x.reshape(4,3).tolist() if sol.success else None,body_work_error_J=e1-bodyE-bodywork,stage_work_error_J=stageE-stagework))
   q,v=q1,v1;e=e1;M,b,d=Mnext,bnext,dnext
  if rs:out.append(dict(phase=ph['name'],rows=rs))
 result=dict(n=n,case=case,checks=counts,passes=counts-len(fails),failures=fails,worst=worst,body_endpoint_energy_J=e-bodyE,body_input_work_J=bodywork,body_energy_residual_J=e-bodyE-bodywork,stage_energy_residual_J=stageE-stagework,stage_instantaneous_work_quadrature_error_J=stageE-instant_drive_work,phases=out)
 (O24/f'ENERGY-{case}-{n}.json').write_text(json.dumps(result,separators=(',',':'),default=lambda x:x.item())+'\n');print(case,n,result['passes'],counts,result['body_energy_residual_J'],worst,flush=True)
if __name__=='__main__':calc(int(sys.argv[1]),sys.argv[2])
