from event import *
import importlib.util
spec=importlib.util.spec_from_file_location('r26_clearance',O26/'clearance.py');C26=importlib.util.module_from_spec(spec);spec.loader.exec_module(C26)
def distribution(s,q,v,c):
 M,b,d=dyn15(q,v);P,J,_,_=contact20(q,d,fixture24(s['dx']));C,st,Jc,Jw,Iw,m,*_=d;vp=np.array(c['v_plus']);dv=vp-v;df=m[:,None]*(Jc@dv);dn=np.einsum('bij,bj->bi',Iw,Jw@dv)+np.cross(C,df);F=df.sum(0);N=dn.sum(0);f=np.array(c['impulses_Ns']);palm=f[2];pc=P[8+s['edge']]
 AA,U,bds=contact_setup(P[:8]);E=np.zeros((6,24))
 for j in range(2):
  for k in range(4):E[3*j:3*j+3,12*j+3*k:12*j+3*k+3]=np.eye(3)
 eq=np.vstack([E,AA[3:]]);rhs=np.r_[f[:2].ravel(),N-np.cross(pc,palm)]
 sol=linprog(np.zeros(24),A_eq=eq,b_eq=rhs,A_ub=U,b_ub=np.zeros(len(U)),bounds=bds,method='highs',options={'primal_feasibility_tolerance':1e-9,'dual_feasibility_tolerance':1e-9})
 if not sol.success:return dict(success=False,reason=str(sol.message),global_force_residual=float(np.max(abs(f.sum(0)-F))),target_angular_impulse_Nms=N.tolist())
 foot=sol.x.reshape(8,3);allf=np.vstack([foot,palm]);allp=np.vstack([P[:8],pc])
 return dict(success=True,foot_corner_impulses_Ns=foot.tolist(),points_m=allp.tolist(),palm_impulse_Ns=palm.tolist(),global_force_residual=float(np.max(abs(allf.sum(0)-F))),global_angular_residual=float(np.max(abs(np.cross(allp,allf).sum(0)-N))),foot_friction_violation=float(max(0,np.max(U@sol.x))),target_angular_impulse_Nms=N.tolist())
def advance(s,q,v,t,h,phase,cap=12.):
 M,b,d,Q,af,fix,P,J,gaps,inside,load=control(s,q,v,t,phase);z=solve20(q,v,M,af,d,P,J,gaps,h,inside,[s['edge']],cap,fix,fix)
 if z is None:return None
 vn=z['vn'];qn=q+h*vn;F=z['imp']/h;Q2=Q+COR20@z['cor'];a=(vn-v)/h;netF,netN,_=net(d,a);g0=gap(q,s);g1=gap(qn,s);active=[j for j in range(4) if F[8+j,1]*h>1e-8];c,R,cc,low=palm15(qn)
 row=dict(t=t,h=h,phase=phase,q=qn.tolist(),v=vn.tolist(),q0=q.tolist(),v0=v.tolist(),palm_gap_m=float(cc[:,1].min()-.715),corner_gaps_m=(low[:,1]-.715).tolist(),active=active,corner_points=P.tolist(),corner_forces=F.tolist(),forces=F.reshape(3,4,3).sum(1).tolist(),force_residual=float(np.max(abs(netF-F.sum(0)))),moment_residual=float(np.max(abs(netN-np.cross(P,F).sum(0)))),forward_residual=float(np.max(abs(M@a+b-Q2-J.T@F.ravel()))),friction_violation=float(max(0,np.max(abs(F[:,[0,2]]).sum(1)-.4*F[:,1]))),normal_min=float(F[:,1].min()),internal_F=float(np.max(abs(Q2[:9].reshape(3,3).sum(0)))),correction=z['cor'].tolist(),actuation=Q2.tolist(),actual_target_error_m=float(max(abs((low[s['edge']]-np.array(s['target'])-[s['dx'],0,0])[[0,2]]))),gap_before=g0,gap_after=g1,relative_tangent_m=float(max(abs((palm15(qn)[3][s['edge']]-palm15(q)[3][s['edge']])[[0,2]]))),command_N=load,cap_N=cap,geometry=geom23(qn,fix))
 good=all(x['ok'] for x in row['geometry']) and row['force_residual']<=1e-5 and row['moment_residual']<=1e-5 and row['forward_residual']<=1e-6 and row['friction_violation']<=1e-5 and row['normal_min']>=-1e-8 and row['internal_F']<=1e-8 and row['palm_gap_m']>=-1e-6 and (not active or max(abs(row['corner_gaps_m'][j]) for j in active)<=1e-10 and row['relative_tangent_m']<=1e-9)
 row['passes_prior_step']=bool(good)
 return qn,vn,row
def trial(n,case='recover'):
 ev=json.load(open(O26/f'R26-EVENT-{n}.json'));s=ev['source'];e=ev['event'];assert e['success'];q=np.array(e['q']);v=np.array(e['v_minus']);dt=e['dt'];remain=dt-e['offset_s'];t=s['k']*dt+e['offset_s'];choices=[]
 for mode in ('stick','full-stick','normal'):
  a=impact(s,q,v,mode)
  if a['chosen']:
   c=a['chosen'];a['distribution']=distribution(s,q,v,c);z=advance(s,q,np.array(c['v_plus']),t,remain,'lowerRecontact') if remain>1e-12 else None
   a['remainder']=None if z is None else z[2]
  choices.append(a)
 # Select passive finite continuation with old stick and physical impulse distribution.
 feasible=[a for a in choices if a['chosen'] and a.get('distribution',{}).get('success') and a['distribution']['global_force_residual']<=1e-8 and a['distribution']['global_angular_residual']<=1e-8 and a['chosen']['deltaK_J']<=1e-12 and a.get('remainder') and a['remainder']['passes_prior_step']]
 # prefer normal-only palm (foot stick) if it can actually continue; otherwise full-stick palm.
 physical_gate=bool(feasible)
 if not feasible:
  feasible=[a for a in choices if a['chosen'] and a['chosen']['deltaK_J']<=1e-12 and a.get('remainder') and a['remainder']['passes_prior_step']]
 if not feasible:return dict(n=n,case=case,completed=False,reduced_completed=False,reason='NO_REDUCED_IMPULSE_AND_REMAINDER',event=e,choices=choices,history=[])
 chosen=next((x for x in feasible if x['mode']=='stick'),feasible[0]);r0=chosen['remainder'];q=np.array(r0['q']);v=np.array(r0['v']);H=[r0];failure=None
 phases=[('lowerRecontact',s['k']+1,n),('reload4',0,n),('hold4',0,n)]
 if case=='withdrawal':phases=[('lowerRecontact',s['k']+1,n),('reload4',0,n),('hold4',0,n)]
 for phase,begin,end in phases:
  for k in range(begin,end):
   cap=0. if (case in ('withdrawal','withdrawal-permanent') and phase=='reload4') or (case=='withdrawal-permanent' and phase=='hold4') else 12.
   z=advance(s,q,v,k*dt,dt,phase,cap)
   if z is None:failure=dict(phase=phase,k=k,reason='NO_FEASIBLE_CONTACT',q=q.tolist(),v=v.tolist());break
   q1,v1,row=z
   if not row['passes_prior_step']:failure=dict(phase=phase,k=k,reason='PRIOR_GATE_FAIL',row=row);break
   H.append(row);q,v=q1,v1
  if case=='withdrawal-permanent' and phase=='reload4' and failure is None:
   rr=[x for x in H if x['phase']=='reload4']
   if rr and rr[-1]['command_N']>3.9 and rr[-1]['forces'][2][1]<.1:
    failure=dict(phase=phase,k=n,reason='REQUESTED_LOAD_WITHOUT_SUPPORT',requested_N=rr[-1]['command_N'],actual_N=rr[-1]['forces'][2][1],q=q.tolist(),v=v.tolist())
  print(n,case,phase,'accepted',len(H),'failure',None if failure is None else failure['reason'],flush=True)
  if failure:break
 hold=[x for x in H if x['phase']=='hold4'];hp=bool(len(hold)==n and all(x['active']==[s['edge']] and abs(x['forces'][2][1]-4)<=.15 and min(x['forces'][0][1],x['forces'][1][1])>=70 and x['actual_target_error_m']<=.001 for x in hold[-max(1,int(n*.5/2.4)):]))
 return dict(n=n,case=case,completed=physical_gate and failure is None and hp,reduced_completed=failure is None and hp,physical_impulse_gate=physical_gate,hold_pass=hp,reason=failure,event=e,choices=choices,selected_mode=chosen['mode'],history=H,endpoint=q.tolist(),velocity=v.tolist())
if __name__=='__main__':
 n=int(sys.argv[1]);case=sys.argv[2] if len(sys.argv)>2 else 'recover';r=trial(n,case);(O26/f'R26-{case}-{n}.json').write_text(json.dumps(r,separators=(',',':'),default=lambda x:x.item())+'\n');print(n,case,r['completed'],r.get('selected_mode'),r.get('reason'),flush=True)
