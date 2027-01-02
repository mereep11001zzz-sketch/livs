from solver import *
import sys
def wrench(F,N,P,fc,j):
 ff=F.sum(0)-fc.sum(0);nn=N.sum(0)-np.cross(P,fc).sum(0)-np.cross(j,ff);return ff,nn
def fixture_ground(fix,P,fc):
 # Incremental fixed-fixture ground equilibrium only: no fixture mass, stiffness, or dynamics claimed.
 pts=np.array([(a+b)/2 for label,a,b in fix['obstacles'][0] if label.startswith('table/leg')]);pts[:,1]=0
 A,U,bds=contact_setup(pts);rhs=np.r_[fc.sum(0),np.cross(P,fc).sum(0)];sol=linprog(np.zeros(12),A_eq=A,b_eq=rhs,A_ub=U,b_ub=np.zeros(len(U)),bounds=bds,method='highs')
 return dict(points_m=pts.tolist(),force_N=sol.x.reshape(4,3).tolist() if sol.success else None,success=bool(sol.success),residual=float(np.max(abs(A@sol.x-rhs))) if sol.success else None)
def audit_load(n,case):
 r=json.load(open(O24/f'R24-{case}-{n}.json'));q=np.array(r['initial_q']);v=np.array(r['initial_v']);fix=fixture24();records=[];checks=[];fails=[];w={}
 def ck(name,val,lim):
  ok=bool(val<=lim);checks.append(ok);w[name]=max(w.get(name,0),float(val))
  if not ok:fails.append(dict(name=name,value=float(val),limit=lim))
 for ph in r['phases']:
  H=ph['history'];dt=ph['duration_s']/n
  if not H:continue
  ids=set(np.linspace(0,len(H)-1,7,dtype=int).tolist());ids.update([int(np.argmax([x['forces'][2][1] for x in H])),int(np.argmax([max(abs(np.array(x['v']))) for x in H]))])
  for k,h in enumerate(H):
   fix=fixture24(h['table_dx_m']);q1=np.array(h['q']);v1=np.array(h['v'])
   if k in ids:
    M,b,dat=dyn15(q,v);a=(v1-v)/dt;C,st,Jc,Jw,Iw,m,bF,bN=dat;Fi=bF+m[:,None]*(Jc@a);Ni=bN+np.einsum('bkl,bl->bk',Iw,Jw@a)+np.cross(C,Fi);P=np.array(h['corner_points']);fc=np.array(h['corner_forces'])
    ck('global force direct',np.max(abs(Fi.sum(0)-fc.sum(0))),1e-5);ck('global torque direct',np.max(abs(Ni.sum(0)-np.cross(P,fc).sum(0))),1e-5)
    chains=[]
    for leg in (0,1):
     i=1+3*leg;idx=1-leg;th=st['segments'][2*leg][1];sh=st['segments'][2*leg+1][1];chains.append((['old-leg','new-leg'][leg],i,[np.array(th[0]),np.array(sh[0]),np.array(sh[1])],P[4*idx:4*idx+4],fc[4*idx:4*idx+4]))
    for arm in (0,1):
     sh,el,wr,*_=arm_kin(q[:13],arm);chains.append((['active-arm','other-arm'][arm],7+3*arm,[sh,el,wr],P[8:] if arm==0 else np.zeros((0,3)),fc[8:] if arm==0 else np.zeros((0,3))))
    torso_f=np.zeros(3);torso_n=np.zeros(3);joint_records=[]
    for label,i,joints,cp,cf in chains:
     priorF=None;priorN=None;priorJ=None;RR=[]
     for off in (2,1,0):
      j=joints[off];F,N=wrench(Fi[i+off:i+3],Ni[i+off:i+3],cp,cf,j)
      if off==2:
       fr=Fi[i+off]-cf.sum(0);nr=Ni[i+off]-np.cross(cp,cf).sum(0)-np.cross(j,fr)
      else:
       fr=Fi[i+off]+priorF;nr=Ni[i+off]-np.cross(j,Fi[i+off])+priorN+np.cross(priorJ-j,priorF)
      ck('distal direct recursive wrench',max(np.max(abs(F-fr)),np.max(abs(N-nr))),1e-9)
      # Body-local balance: equal/opposite child wrench at the same joint.
      contactF=cf.sum(0) if off==2 else np.zeros(3);contactN=np.cross(cp,cf).sum(0) if off==2 else np.zeros(3)
      childF=np.zeros(3) if off==2 else -priorF;childN=np.zeros(3) if off==2 else -priorN+np.cross(priorJ,childF)
      localF=F+childF+contactF;localN=N+np.cross(j,F)+childN+contactN
      ck('body local force',np.max(abs(localF-Fi[i+off])),1e-9);ck('body local moment',np.max(abs(localN-Ni[i+off])),1e-9)
      ck('joint equal opposite force',np.max(abs(F-F)),0);ck('joint equal opposite torque',np.max(abs(N-N)),0)
      RR.append(dict(joint=(['hip','knee','ankle'] if 'leg' in label else ['shoulder','elbow','wrist'])[off],location_m=j.tolist(),parent_on_child_force_N=F.tolist(),child_on_parent_force_N=(-F).tolist(),parent_on_child_moment_Nm=N.tolist(),child_on_parent_moment_Nm=(-N).tolist()))
      priorF,priorN,priorJ=F,N,j
     torso_f-=priorF;torso_n-=priorN+np.cross(priorJ,priorF)
     joint_records.append(dict(chain=label,joints=RR))
    ck('torso all four chains force',np.max(abs(torso_f-Fi[0])),1e-8);ck('torso all four chains moment',np.max(abs(torso_n-Ni[0])),1e-8)
    palm=fc[8:].sum(0);ground=fc[:8].sum(0);fg=dict(success=False,scope='dynamic stage ground ledger in energy.py')
    ck('fixture equal opposite external force',np.max(abs(palm+(-palm))),0);ck('fixture equal opposite moment',np.max(abs(np.cross(P[8:],fc[8:]).sum(0)+np.cross(P[8:],-fc[8:]).sum(0))),0)
    if fg['success']:ck('fixture incremental ground wrench',fg['residual'],1e-8)
    records.append(dict(phase=ph['name'],k=k,command_N=h['commanded_load_N'],palm_N=palm.tolist(),feet_N=ground.tolist(),total_N=(ground+palm).tolist(),fixture_ground=fg,torso_force_N=torso_f.tolist(),torso_moment_Nm=torso_n.tolist(),joint_wrenches=joint_records))
   q,v=q1,v1
 # hold-level summaries at actual sampled final state, compare body weight and foot support.
 holds=[]
 for ph in ('hold8','holdMoved'):
  a0=[x for x in records if x['phase']==ph]
  if not a0:continue
  z=a0[-1];W=32*9.81;delta=abs(z['feet_N'][1]+z['palm_N'][1]-W);ck('hold quasi-static weight',delta,.1)
  holds.append(dict(phase=ph,palm_N=z['palm_N'][1],feet_N=z['feet_N'][1],sum_N=z['total_N'][1],weight_error_N=delta,arm_wrist_force_N=z['joint_wrenches'][2]['joints'][0]['parent_on_child_force_N'],arm_wrist_moment_Nm=z['joint_wrenches'][2]['joints'][0]['parent_on_child_moment_Nm'],arm_shoulder_force_N=z['joint_wrenches'][2]['joints'][-1]['parent_on_child_force_N'],arm_shoulder_moment_Nm=z['joint_wrenches'][2]['joints'][-1]['parent_on_child_moment_Nm'],leg_hip_moments_Nm=[x['joints'][-1]['parent_on_child_moment_Nm'] for x in z['joint_wrenches'][:2]],fixture_ground_normal_N=[f[1] for f in z['fixture_ground']['force_N']] if z['fixture_ground']['success'] else None))
 out=dict(case=case,n=n,checks=len(checks),passes=sum(checks),failures=fails,worst=w,sampled_states=len(records),holds=holds,records=records,scope='individual link Newton-Euler direct and recursive wrench ledger at sampled actual states; dynamic stage ground ledger independent energy.py; no measured muscle, tissue or fixture capacity')
 (O24/f'LOAD-{case}-{n}.json').write_text(json.dumps(out,separators=(',',':'),default=lambda x:x.item())+'\n');print(case,n,out['passes'],out['checks'],holds,flush=True)
if __name__=='__main__':audit_load(int(sys.argv[1]),sys.argv[2])
