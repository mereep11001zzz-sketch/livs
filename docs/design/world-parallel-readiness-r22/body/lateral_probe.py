from solver import *
r=json.load(open(O22/'R22-lateral-limit-120.json'));bad=r['phases'][-1]['first_fail'];q=np.array(bad['q']);v=np.array(bad['v']);base=np.array(r['initial_q']);hover,det=point_pose(base,r['target_point_m'],.015);shift=base.copy();shift[2]=hover[2];dt=.02
rr,rv,ra=ref(bad['k']*dt,2.4,base,shift);M,b,dat=dyn15(q,v);des=ra+16*(rr-q)+8*(rv-v);des[3:9]=0;P,JJ,gaps,inside=contact20(q,dat);Q=M@des+b;Fsum=Q[:9].reshape(3,3).sum(0);Q[3:6]-=Fsum/2;Q[6:9]-=Fsum/2;af=np.linalg.solve(M,Q-b);vf=v+dt*af
free=project20(q,M,af,vf,dat,P,JJ,gaps,dt,False,[],np.zeros((4,3)),12)
out=dict(accepted_prefix=bad['k'],actual_hip_z_m=float(q[2]),requested_hip_z_m=float(shift[2]),foot_only_LP_solution=free is not None,target_arm_reachable=det['reachable'],candidate=None)
if free:
 qn=q+dt*free['vn'];out['candidate']=dict(geometry=geom15(qn),palm_min_gap_m=float(palm15(qn)[2][:,1].min()-.7),correction=free['cor'].tolist(),normal_forces_N=(free['imp'][:,1]/dt).tolist(),normal_impulses_Ns=free['imp'][:,1].tolist(),predicted_q=qn.tolist())
(O22/'R22-LATERAL-PROBE.json').write_text(json.dumps(out,indent=2,default=lambda x:x.item())+'\n');print(out,flush=True)
