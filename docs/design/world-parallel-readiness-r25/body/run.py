from solver import *
import sys
def trial(n,case='move'):
 # Exact loaded midpoint in the previously accepted R24 trajectory, no reset.
 old=START25[n];q=np.array(old['q']);v=np.array(old['v']);qi=q.copy();vi=v.copy();base=np.array(old['terminal_q']);theta=-.18;roll=.24;cap=12.;point=old['target_point'];targetedge=[3];edge=targetedge.copy()
 dx0=old['dx'];v0=.025*1.875/2.4;Tstop=1.2;dxstop=dx0+v0*Tstop*.5
 def pose(dx,gap):
  z,info=point_pose(base,[point[0]+dx,point[1],point[2]],gap,theta,roll)
  assert z is not None,info
  return z
 touch=pose(dxstop,-.001);hover=pose(dxstop,.025);home=pose(0.,-.001);homehover=pose(0.,.025)
 shift=base.copy();shift[2]=homehover[2]
 # At interruption the moving support decelerates smoothly from its actual nonzero velocity.
 phases=[('stop',Tstop,pose(dx0,-.001),touch,8,8,dx0,dxstop),
 ('holdStop',2.4,touch,touch,8,8,dxstop,dxstop),('unload',2.4,touch,touch,8,0,dxstop,dxstop),
 ('releaseLift',2.4,touch,hover,0,0,dxstop,dxstop),('hover',2.4,hover,hover,0,0,dxstop,dxstop),
 ('lowerRecontact',2.4,hover,touch,0,0,dxstop,dxstop),('reload4',2.4,touch,touch,0,4,dxstop,dxstop),
 ('hold4',2.4,touch,touch,4,4,dxstop,dxstop),('returnLoaded',2.4,touch,home,4,4,dxstop,0.),
 ('unloadFinal',2.4,home,home,4,0,0.,0.),('releaseFinal',2.4,home,homehover,0,0,0.,0.),
 ('level',2.4,homehover,shift,0,0,0.,0.),('return',2.4,shift,base,0,0,0.,0.),('terminal',2.4,base,base,0,0,0.,0.)]
 if case=='overload':phases=phases[:8]+[('overload',2.4,touch,touch,4,30,dxstop,dxstop)]
 if case=='withdrawal':phases=phases[:2]+[('withdrawal',2.4,touch,touch,8,8,dxstop,dxstop)]
 rows=[];events=[];prev=edge.copy()
 if case in ('overload','withdrawal'):
  pos=json.load(open(O25/f'R25-move-{n}.json'));assert pos['completed'] and pos['initial_q']==qi.tolist() and pos['initial_v']==vi.tolist();prefix=8 if case=='overload' else 2
  rows=pos['phases'][:prefix];events=[x for x in pos['events'] if x['phase'] in [p['name'] for p in rows]];q=np.array(rows[-1]['endpoint']);v=np.array(rows[-1]['velocity']);prev=edge.copy();phases=phases[prefix:]
 def stage(name,u,d0,d1,T):
  if name=='stop':return d0+v0*T*(u-u**3+.5*u**4),v0*(1-3*u*u+2*u**3),v0*(-6*u+6*u*u)/T
  return d0+(d1-d0)*(10*u**3-15*u**4+6*u**5),(d1-d0)*(30*u*u-60*u**3+30*u**4)/T,(d1-d0)*(60*u-180*u*u+120*u**3)/T**2
 for name,T,q0,q1,l0,l1,d0,d1 in phases:
  dt=T/n;hist=[];bad=None
  for k in range(n):
   t=k*dt;r,rv,ra=ref(t,T,q0,q1);M,b,dat=dyn15(q,v)
   if name=='stop':
    d,vd,ad=stage(name,k/n,d0,d1,T);r=pose(d,-.001);eps=1e-5;rp=pose(d+eps,-.001);rm=pose(d-eps,-.001);rv=(rp-rm)/(2*eps)*vd;ra=(rp-2*r+rm)/eps**2*vd**2+(rp-rm)/(2*eps)*ad
   des=ra+16*(r-q)+8*(rv-v);des[3:9]=0;
   u=t/T;sm=10*u**3-15*u**4+6*u**5;load=l0+(l1-l0)*sm;un=(k+1)/n;smn=10*un**3-15*un**4+6*un**5;dx0,sv0,sa0=stage(name,u,d0,d1,T);dx1,sv1,sa1=stage(name,un,d0,d1,T);fix=fixture24(dx0,dx1);nextfix=fixture24(dx1);P,JJ,gaps,inside=contact20(q,dat,fix)
   Q=M@des+b;hf=np.zeros((4,3));hf[targetedge,1]=load/len(targetedge);Q-=JJ[24:].T@hf.ravel();Fsum=Q[:9].reshape(3,3).sum(0);Q[3:6]-=Fsum/2;Q[6:9]-=Fsum/2
   af=np.linalg.solve(M,Q-b);alt=solve20(q,v,M,af,dat,P,JJ,gaps,dt,inside,edge,0. if name=="withdrawal" else cap,fix,nextfix)
   if not alt:bad=dict(k=k,reason='NO_FEASIBLE_EDGE_MODE',q=q.tolist(),v=v.tolist(),actual_gaps_m=(P[8:,1]-fix["height"]).tolist());break
   vn=alt['vn'];qn=q+dt*vn;c,_,cc,low=palm15(qn);gaps1=low[:,1]-fix["height"];active=[j for j in range(4) if alt['imp'][8+j,1]>1e-8];a=(vn-v)/dt;Q+=COR20@alt['cor'];fc=alt['imp']/dt;F,N,_=net(dat,a);fe=float(np.max(abs(fc.sum(0)-F)));me=float(np.max(abs(np.cross(P,fc).sum(0)-N)));eq=float(np.max(abs(M@a+b-Q-JJ.T@fc.ravel())));gg=geom23(qn,nextfix)
   force=fc.reshape(3,4,3).sum(1);wrench=float(np.cross(P[8:]-palm15(q)[0],fc[8:]).sum(0)[2]);wrist=float(JJ[:,13]@fc.ravel());rolltorque=float(JJ[:,14]@fc.ravel());futureinside=bool(cc[:,0].min()>=fix["x_bounds"][0] and cc[:,0].max()<=fix["x_bounds"][1] and cc[:,2].min()>=fix["z_bounds"][0] and cc[:,2].max()<=fix["z_bounds"][1])
   good=all(x['ok'] for x in gg) and fe<1e-5 and me<1e-5 and eq<1e-6 and np.max(abs(Q[:9].reshape(3,3).sum(0)))<1e-8 and (not futureinside or cc[:,1].min()-fix["height"]>=-1e-6) and (not active or max(abs(gaps1[active]))<=1e-10)
   if not good:bad=dict(k=k,reason='GEOMETRY_OR_REACTION',q=q.tolist(),v=v.tolist(),geometry=gg,actual_gaps_m=gaps1.tolist(),force_error=fe,moment_error=me,forward=eq);break
   prev_before=prev.copy();state=alt['mode'] if active else []
   if state!=prev:events.append(dict(phase=name,k=k,time_s=t+dt,type='activation' if state else 'release',mode=state,position_reset=0));prev=state
   hist.append(dict(k=k,q=qn.tolist(),v=vn.tolist(),palm_center=c.tolist(),actual_gap_min_m=float(cc[:,1].min()-fix["height"]),actual_gap_max_m=float(gaps1.max()),actual_corner_gaps_m=gaps1.tolist(),active=active,mode=state,forces=force.tolist(),corner_points=P.tolist(),corner_forces=fc.tolist(),net_force=F.tolist(),net_moment=N.tolist(),force_error=fe,moment_error=me,forward_residual=eq,normal_residual=alt['residual'],friction_violation=alt['friction'],tangent_work=alt['tangent_work'],internal_force=Q[:9].reshape(3,3).sum(0).tolist(),correction=alt['cor'].tolist(),wrist_joint_reference_Nm=float(Q[13]),roll_joint_reference_Nm=float(Q[14]),roll_contact_torque_Nm=rolltorque,palm_contact_moment_C_Nm=wrench,palm_contact_generalized_wrist_Nm=wrist,geometry=gg,iterations=alt['iterations'],commanded_load_N=load,active_cap_N=(0. if name=='withdrawal' else cap),actual_corner_point_m=low[targetedge[0]].tolist(),table_dx_m=dx0,table_next_dx_m=dx1,table_accel_m_s2=sa0,table_velocity_m_s=sv0,table_next_velocity_m_s=sv1,generalized_actuation=Q.tolist(),body_energy_J=float(v@M@v/2-np.sum(dat[5]*(dat[0]@g))),free_vn=alt['free_vn'].tolist() if state and not prev_before else None,free_imp=alt['free_imp'].tolist() if state and not prev_before else None,free_cor=alt['free_cor'].tolist() if state and not prev_before else None,alignment_error_xz_m=float(np.max(abs((low[targetedge[0]]-np.array(point)-np.array([dx1,0,0]))[[0,2]])))))
   q,v=qn,vn
  if name=='hold4' and case=='unsupported' and bad is None and (not hist or all(h['forces'][2][1]<1e-6 for h in hist)):
   bad=dict(k=n,reason='REQUESTED_LOAD_WITHOUT_SUPPORT',q=q.tolist(),v=v.tolist())
  rows.append(dict(name=name,duration_s=T,history=hist,accepted_steps=len(hist),completed=bad is None,first_fail=bad,endpoint=q.tolist(),velocity=v.tolist()))
  print(n,case,name,len(hist),sum(bool(h['active']) for h in hist),sum(len(h['active'])==2 for h in hist),bad,flush=True)
  if bad:break
  # checkpoint does not replace original candidate.
  if case=='move':
   f=pathlib.Path('/tmp')/f'livs-R25-{case}-{n}-partial.json';tmp=f.with_suffix('.tmp');tmp.write_text(json.dumps(dict(n=n,case=case,initial_q=qi.tolist(),initial_v=vi.tolist(),phases=rows,events=events,endpoint=q.tolist(),velocity=v.tolist(),completed=False),separators=(',',':'),default=lambda x:x.item())+'\n');tmp.replace(f)
 full=case=='move' and len(rows)==len(phases) and all(x['completed'] for x in rows);last=rows[-1]
 holds={}
 for expected in (4,):
  hold=next((x for x in rows if x['name']==f'hold{expected}'),None)
  holds[str(expected)]=bool(hold and hold['completed'] and all(h['mode']==targetedge for h in hold['history']) and all(abs(h['forces'][2][1]-expected)<=.15 and min(h['forces'][0][1],h['forces'][1][1])>=70 and abs(h['q'][13]-theta)<=.02 and abs(h['q'][14]-roll)<=.02 and h['alignment_error_xz_m']<=.001 and min(h['actual_corner_gaps_m'][j] for j in range(4) if j not in targetedge)>.004 for h in hold['history'][-max(1,int(n*.5/2.4)):]))
 hpass=all(holds.values()) and all(x['completed'] and all(h['active'] and abs(h['forces'][2][1]-(4 if x['name']=='returnLoaded' else 8))<=.15 and h['alignment_error_xz_m']<=.001 for h in x['history']) for x in rows if x['name'] in ('stop','holdStop','returnLoaded'))
 tpass=bool(full and last['name']=='terminal' and all(not h['active'] and h['actual_gap_min_m']>=.015 and np.max(abs(np.array(h['v'][:9])))<=.001 and np.max(abs(np.array(h['v'][9:])))<=.02 for h in last['history'][-max(1,int(n*.5/2.4)):]))
 return dict(n=n,case=case,theta_target_rad=theta,roll_target_rad=roll,cap_N=cap,edge_target=targetedge,target_point_m=point,fixture={'height':.715,'initial_dx':old['dx'],'stop_dx':dxstop,'initial_stage_velocity':v0},holds=holds,preflight=True,preflight_detail={'exact_prior_midpoint':old['prior_k']},initial_q=qi.tolist(),initial_v=vi.tolist(),prior_sha256=old['prior_sha256'],completed=full,hold_pass=hpass,terminal_pass=tpass,events=events,phases=rows,endpoint=q.tolist(),velocity=v.tolist())
if __name__=='__main__':
 n=int(sys.argv[1]);case=sys.argv[2];r=trial(n,case);(O25/f'R25-{case}-{n}.json').write_text(json.dumps(r,separators=(',',':'),default=lambda x:x.item())+'\n');(O25/'SOURCE-LOCK.json').write_text(json.dumps(LOCK25,indent=2)+'\n');p=pathlib.Path('/tmp')/f'livs-R25-{case}-{n}-partial.json';p.unlink(missing_ok=True);print('result',r['completed'],r['hold_pass'],r['terminal_pass'],flush=True)
