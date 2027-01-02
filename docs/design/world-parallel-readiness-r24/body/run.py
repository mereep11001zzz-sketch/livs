from solver import *
import sys
def trial(n,case='move'):
 old=END23[n];q=np.array(old['endpoint']);v=np.array(old['velocity']);qi=q.copy();vi=v.copy();base=q.copy();fix=fixture24();theta=-.18;roll=.24;cap=12.
 point=[.855,fix['height'],.415]
 hover,pre=point_pose(base,point,.015,theta,roll);touch,post=point_pose(base,point,-.001,theta,roll)
 prior_path=P23/f'R23-raised-{n}.json'
 if hover is None or touch is None:
  return dict(n=n,case=case,cap_N=cap,target_point_m=point,fixture={k:v for k,v in fix.items() if k!='obstacles'},initial_q=qi.tolist(),initial_v=vi.tolist(),prior_sha256=hashlib.sha256(prior_path.read_bytes()).hexdigest(),completed=False,hold_pass=False,terminal_pass=False,preflight=False,preflight_detail=[pre,post],events=[],phases=[],endpoint=q.tolist(),velocity=v.tolist())
 targetedge=[pre['corner']];edge=targetedge.copy();shift=base.copy();shift[2]=hover[2]
 finish=base.copy();lift=max(0.,.025-(palm15(base)[2][:,1].min()-fix['height']));wr=arm_kin(base[:13],0)[2]+np.array([0,lift,0]);finish[9:11]=arm_ik(base[:13],0,wr+HAND_OFF)
 # Prescribed translation stage with positive mass, ground actuator recorded separately.
 dx=.025 if case!='unreachable' else .25
 shifted,ps=point_pose(base,[point[0]+dx,point[1],point[2]],-.001,theta,roll)
 if shifted is None:
  return dict(n=n,case=case,completed=False,hold_pass=False,terminal_pass=False,preflight=False,detail=ps,phases=[],events=[],initial_q=qi.tolist(),initial_v=vi.tolist(),endpoint=q.tolist(),velocity=v.tolist())
 phases=[('shift',2.4,base,shift,0,0,0,0),('tilt',2.4,shift,hover,0,0,0,0),('approach',2.4,hover,touch,0,0,0,0),('load8',2.4,touch,touch,0,8,0,0),('hold8',2.4,touch,touch,8,8,0,0),('translate',2.4,touch,shifted,8,8,0,dx),('holdMoved',2.4,shifted,shifted,8,8,dx,dx),('returnLoaded',2.4,shifted,touch,8,8,dx,0),('unload',2.4,touch,touch,8,0,0,0),('release',2.4,touch,hover,0,0,0,0),('level',2.4,hover,shift,0,0,0,0),('return',2.4,shift,finish,0,0,0,0),('terminal',2.4,finish,finish,0,0,0,0)]
 if case=='overload':phases=phases[:7]+[('overload',2.4,shifted,shifted,8,30,dx,dx)]
 if case=='withdrawal':phases=phases[:7]+[('withdrawal',2.4,shifted,shifted,8,8,dx,dx)]
 rows=[];events=[];prev=[]
 if case in ('overload','withdrawal'):
  pos=json.load(open(O24/f'R24-move-{n}.json'));assert pos['completed'] and np.max(abs(q-pos['initial_q']))==0
  rows=pos['phases'][:7];events=[x for x in pos['events'] if x['phase'] in [a[0] for a in phases[:7]]];q=np.array(rows[-1]['endpoint']);v=np.array(rows[-1]['velocity']);prev=targetedge.copy();phases=phases[7:]
  # exact seven-phase prefix; the divergence is not a reset.
 for name,T,q0,q1,l0,l1,d0,d1 in phases:
  dt=T/n;hist=[];bad=None
  for k in range(n):
   t=k*dt;r,rv,ra=ref(t,T,q0,q1);M,b,dat=dyn15(q,v);des=ra+16*(r-q)+8*(rv-v);des[3:9]=0;
   u=t/T;sm=10*u**3-15*u**4+6*u**5;load=l0+(l1-l0)*sm;un=(k+1)/n;smn=10*un**3-15*un**4+6*un**5;dx0=d0+(d1-d0)*sm;dx1=d0+(d1-d0)*smn;fix=fixture24(dx0,dx1);nextfix=fixture24(dx1);P,JJ,gaps,inside=contact20(q,dat,fix)
   Q=M@des+b;hf=np.zeros((4,3));hf[targetedge,1]=load/len(targetedge);Q-=JJ[24:].T@hf.ravel();Fsum=Q[:9].reshape(3,3).sum(0);Q[3:6]-=Fsum/2;Q[6:9]-=Fsum/2
   af=np.linalg.solve(M,Q-b);alt=solve20(q,v,M,af,dat,P,JJ,gaps,dt,inside,edge,0. if name=="withdrawal" else cap,fix,nextfix)
   if not alt:bad=dict(k=k,reason='NO_FEASIBLE_EDGE_MODE',q=q.tolist(),v=v.tolist(),actual_gaps_m=(P[8:,1]-fix["height"]).tolist());break
   vn=alt['vn'];qn=q+dt*vn;c,_,cc,low=palm15(qn);gaps1=low[:,1]-fix["height"];active=[j for j in range(4) if alt['imp'][8+j,1]>1e-8];a=(vn-v)/dt;Q+=COR20@alt['cor'];fc=alt['imp']/dt;F,N,_=net(dat,a);fe=float(np.max(abs(fc.sum(0)-F)));me=float(np.max(abs(np.cross(P,fc).sum(0)-N)));eq=float(np.max(abs(M@a+b-Q-JJ.T@fc.ravel())));gg=geom23(qn,nextfix)
   force=fc.reshape(3,4,3).sum(1);wrench=float(np.cross(P[8:]-palm15(q)[0],fc[8:]).sum(0)[2]);wrist=float(JJ[:,13]@fc.ravel());rolltorque=float(JJ[:,14]@fc.ravel());futureinside=bool(cc[:,0].min()>=fix["x_bounds"][0] and cc[:,0].max()<=fix["x_bounds"][1] and cc[:,2].min()>=fix["z_bounds"][0] and cc[:,2].max()<=fix["z_bounds"][1])
   good=all(x['ok'] for x in gg) and fe<1e-5 and me<1e-5 and eq<1e-6 and np.max(abs(Q[:9].reshape(3,3).sum(0)))<1e-8 and (not futureinside or cc[:,1].min()-fix["height"]>=-1e-6) and (not active or max(abs(gaps1[active]))<=1e-10)
   if not good:bad=dict(k=k,reason='GEOMETRY_OR_REACTION',q=q.tolist(),v=v.tolist(),geometry=gg,actual_gaps_m=gaps1.tolist(),force_error=fe,moment_error=me,forward=eq);break
   state=alt['mode'] if active else []
   if state!=prev:events.append(dict(phase=name,k=k,time_s=t+dt,type='activation' if state else 'release',mode=state,position_reset=0));prev=state
   hist.append(dict(k=k,q=qn.tolist(),v=vn.tolist(),palm_center=c.tolist(),actual_gap_min_m=float(cc[:,1].min()-fix["height"]),actual_gap_max_m=float(gaps1.max()),actual_corner_gaps_m=gaps1.tolist(),active=active,mode=state,forces=force.tolist(),corner_points=P.tolist(),corner_forces=fc.tolist(),net_force=F.tolist(),net_moment=N.tolist(),force_error=fe,moment_error=me,forward_residual=eq,normal_residual=alt['residual'],friction_violation=alt['friction'],tangent_work=alt['tangent_work'],internal_force=Q[:9].reshape(3,3).sum(0).tolist(),correction=alt['cor'].tolist(),wrist_joint_reference_Nm=float(Q[13]),roll_joint_reference_Nm=float(Q[14]),roll_contact_torque_Nm=rolltorque,palm_contact_moment_C_Nm=wrench,palm_contact_generalized_wrist_Nm=wrist,geometry=gg,iterations=alt['iterations'],commanded_load_N=load,active_cap_N=(0. if name=='withdrawal' else cap),actual_corner_point_m=low[targetedge[0]].tolist(),table_dx_m=dx0,table_next_dx_m=dx1,table_accel_m_s2=(d1-d0)*(60*u-180*u*u+120*u**3)/T**2,alignment_error_xz_m=float(np.max(abs((low[targetedge[0]]-np.array(point)-np.array([dx1,0,0]))[[0,2]])))))
   q,v=qn,vn
  if name=='hold4' and case=='unsupported' and bad is None and (not hist or all(h['forces'][2][1]<1e-6 for h in hist)):
   bad=dict(k=n,reason='REQUESTED_LOAD_WITHOUT_SUPPORT',q=q.tolist(),v=v.tolist())
  rows.append(dict(name=name,duration_s=T,history=hist,accepted_steps=len(hist),completed=bad is None,first_fail=bad,endpoint=q.tolist(),velocity=v.tolist()))
  print(n,case,name,len(hist),sum(bool(h['active']) for h in hist),sum(len(h['active'])==2 for h in hist),bad,flush=True)
  if bad:break
  # checkpoint does not replace original candidate.
  if case=='move':
   f=O24/f'R24-{case}-{n}-partial.json';tmp=f.with_suffix('.tmp');tmp.write_text(json.dumps(dict(n=n,case=case,initial_q=qi.tolist(),initial_v=vi.tolist(),phases=rows,events=events,endpoint=q.tolist(),velocity=v.tolist(),completed=False),separators=(',',':'),default=lambda x:x.item())+'\n');tmp.replace(f)
 full=case=='move' and len(rows)==len(phases) and all(x['completed'] for x in rows);last=rows[-1]
 holds={}
 for expected in (8,):
  hold=next((x for x in rows if x['name']==f'hold{expected}'),None)
  holds[str(expected)]=bool(hold and hold['completed'] and all(h['mode']==targetedge for h in hold['history']) and all(abs(h['forces'][2][1]-expected)<=.15 and min(h['forces'][0][1],h['forces'][1][1])>=70 and abs(h['q'][13]-theta)<=.02 and abs(h['q'][14]-roll)<=.02 and h['alignment_error_xz_m']<=.001 and min(h['actual_corner_gaps_m'][j] for j in range(4) if j not in targetedge)>.004 for h in hold['history'][-max(1,int(n*.5/2.4)):]))
 hpass=all(holds.values()) and all(x['completed'] and all(h['active'] and abs(h['forces'][2][1]-8)<=.15 and h['alignment_error_xz_m']<=.001 for h in x['history']) for x in rows if x['name'] in ('translate','holdMoved','returnLoaded'))
 tpass=bool(full and last['name']=='terminal' and all(not h['active'] and h['actual_gap_min_m']>=.015 and np.max(abs(np.array(h['v'][:9])))<=.001 and np.max(abs(np.array(h['v'][9:])))<=.02 for h in last['history'][-max(1,int(n*.5/2.4)):]))
 return dict(n=n,case=case,theta_target_rad=theta,roll_target_rad=roll,cap_N=cap,edge_target=targetedge,target_point_m=point,fixture={k:v for k,v in fix.items() if k!='obstacles'},holds=holds,preflight=True,preflight_detail=[pre,post],initial_q=qi.tolist(),initial_v=vi.tolist(),prior_sha256=hashlib.sha256(prior_path.read_bytes()).hexdigest(),completed=full,hold_pass=hpass,terminal_pass=tpass,events=events,phases=rows,endpoint=q.tolist(),velocity=v.tolist())
if __name__=='__main__':
 n=int(sys.argv[1]);case=sys.argv[2];r=trial(n,case);(O24/f'R24-{case}-{n}.json').write_text(json.dumps(r,separators=(',',':'),default=lambda x:x.item())+'\n');(O24/'SOURCE-LOCK.json').write_text(json.dumps(LOCK24,indent=2)+'\n');p=O24/f'R24-{case}-{n}-partial.json';p.unlink(missing_ok=True);print('result',r['completed'],r['hold_pass'],r['terminal_pass'],flush=True)
