from solver_balanced import *
import sys
def trial(n,case='inclined'):
 old=END19[n];q=np.array(old['endpoint']);v=np.array(old['velocity']);qi=q.copy();vi=v.copy();base=q.copy();theta=.25 if case=='opposite' else -.25
 edge=edge_local(theta);hover=edge_target(base,theta,.8,.015);touch=edge_target(base,theta,.8,-.001)
 phases=[('tilt',2.4,base,hover,0,0),('approach',2.4,hover,touch,0,0),('preload',2.4,touch,touch,0,8),('hold',2.4,touch,touch,8,8),('release',2.4,touch,hover,8,0),('level',2.4,hover,base,0,0),('terminal',2.4,base,base,0,0)]
 if case=='wrong-edge':edge=[j for j in range(4) if j not in edge]
 if case=='overload':phases=[*phases[:2],('overload',2.4,touch,touch,0,500)]
 rows=[];events=[];prev=[];targetedge=edge_local(theta)
 if case=='unload':
  rr=json.load(open(O20/f'R20-balanced-{n}.json'));rows=rr['phases'][:4];assert all(x['completed'] for x in rows);q=np.array(rows[-1]['endpoint']);v=np.array(rows[-1]['velocity']);prev=rows[-1]['history'][-1]['mode'];events=[x for x in rr['events'] if x['phase'] in ('tilt','approach','preload','hold')];phases=[('unload',2.4,touch,touch,8,0),('release',2.4,touch,hover,0,0),('level',2.4,hover,base,0,0),('terminal',2.4,base,base,0,0)]
 for name,T,q0,q1,l0,l1 in phases:
  dt=T/n;hist=[];bad=None
  for k in range(n):
   t=k*dt;r,rv,ra=ref(t,T,q0,q1);M,b,dat=dyn14(q,v);des=ra+16*(r-q)+8*(rv-v);des[3:9]=0;P,JJ,gaps,inside=contact20(q,dat)
   u=t/T;sm=10*u**3-15*u**4+6*u**5;load=l0+(l1-l0)*sm
   Q=M@des+b;hf=np.zeros((4,3));hf[targetedge,1]=load/len(targetedge);Q-=JJ[24:].T@hf.ravel();Fsum=Q[:9].reshape(3,3).sum(0);Q[3:6]-=Fsum/2;Q[6:9]-=Fsum/2
   af=np.linalg.solve(M,Q-b);alt=solve20(q,v,M,af,dat,P,JJ,gaps,dt,inside,edge)
   if not alt:bad=dict(k=k,reason='NO_FEASIBLE_EDGE_MODE',q=q.tolist(),v=v.tolist(),actual_gaps_m=(P[8:,1]-.7).tolist());break
   vn=alt['vn'];qn=q+dt*vn;c,_,cc,low=palm(qn);gaps1=low[:,1]-.7;active=[j for j in range(4) if alt['imp'][8+j,1]>1e-8];a=(vn-v)/dt;Q+=COR20@alt['cor'];fc=alt['imp']/dt;F,N,_=net(dat,a);fe=float(np.max(abs(fc.sum(0)-F)));me=float(np.max(abs(np.cross(P,fc).sum(0)-N)));eq=float(np.max(abs(M@a+b-Q-JJ.T@fc.ravel())));gg=geom14(qn)
   force=fc.reshape(3,4,3).sum(1);wrench=float(np.cross(P[8:]-palm(q)[0],fc[8:]).sum(0)[2]);wrist=float(JJ[:,13]@fc.ravel());futureinside=bool(cc[:,0].min()>=.7 and cc[:,0].max()<=1.5 and abs(cc[:,2]).max()<=.7)
   good=all(x['ok'] for x in gg) and fe<1e-5 and me<1e-5 and eq<1e-6 and np.max(abs(Q[:9].reshape(3,3).sum(0)))<1e-8 and (not futureinside or cc[:,1].min()-.7>=-1e-6) and (not active or max(abs(gaps1[active]))<=1e-10)
   if not good:bad=dict(k=k,reason='GEOMETRY_OR_REACTION',q=q.tolist(),v=v.tolist(),geometry=gg,actual_gaps_m=gaps1.tolist(),force_error=fe,moment_error=me,forward=eq);break
   state=alt['mode'] if active else []
   if state!=prev:events.append(dict(phase=name,k=k,time_s=t+dt,type='activation' if state else 'release',mode=state,position_reset=0));prev=state
   hist.append(dict(k=k,q=qn.tolist(),v=vn.tolist(),palm_center=c.tolist(),actual_gap_min_m=float(cc[:,1].min()-.7),actual_gap_max_m=float(gaps1.max()),actual_corner_gaps_m=gaps1.tolist(),active=active,mode=state,forces=force.tolist(),corner_points=P.tolist(),corner_forces=fc.tolist(),net_force=F.tolist(),net_moment=N.tolist(),force_error=fe,moment_error=me,forward_residual=eq,normal_residual=alt['residual'],friction_violation=alt['friction'],tangent_work=alt['tangent_work'],internal_force=Q[:9].reshape(3,3).sum(0).tolist(),correction=alt['cor'].tolist(),wrist_joint_reference_Nm=float(Q[13]),palm_contact_moment_C_Nm=wrench,palm_contact_generalized_wrist_Nm=wrist,geometry=gg,iterations=alt['iterations']))
   q,v=qn,vn
  rows.append(dict(name=name,duration_s=T,history=hist,accepted_steps=len(hist),completed=bad is None,first_fail=bad,endpoint=q.tolist(),velocity=v.tolist()))
  print(n,case,name,len(hist),sum(bool(h['active']) for h in hist),sum(len(h['active'])==2 for h in hist),bad,flush=True)
  if bad:break
  # checkpoint does not replace original candidate.
  if n==480:
   f=O20/f'R20-{case}-{n}-partial.json';tmp=f.with_suffix('.tmp');tmp.write_text(json.dumps(dict(n=n,case=case,initial_q=qi.tolist(),initial_v=vi.tolist(),phases=rows,events=events,endpoint=q.tolist(),velocity=v.tolist(),completed=False),indent=2,default=lambda x:x.item())+'\n');tmp.replace(f)
 full=len(rows)==len(phases)+(4 if case=='unload' else 0) and all(x['completed'] for x in rows);hold=next((x for x in rows if x['name']=='hold'),None);last=rows[-1]
 hpass=bool(hold and hold['completed'] and all(h['mode']==targetedge for h in hold['history']) and all(4<=h['forces'][2][1]<=12 and min(h['forces'][0][1],h['forces'][1][1])>=70 and abs(h['q'][13]-theta)<=.02 and min(h['actual_corner_gaps_m'][j] for j in range(4) if j not in targetedge)>.01 for h in hold['history'][-max(1,int(n*.5/2.4)):]))
 tpass=bool(full and last['name']=='terminal' and all(not h['active'] and h['actual_gap_min_m']>=.015 and np.max(abs(np.array(h['v'][:9])))<=.001 and np.max(abs(np.array(h['v'][9:])))<=.02 for h in last['history'][-max(1,int(n*.5/2.4)):]))
 return dict(n=n,case=case,theta_target_rad=theta,edge_target=targetedge,initial_q=qi.tolist(),initial_v=vi.tolist(),prior_sha256=hashlib.sha256((P19/f'R19-gentle-{n}.json').read_bytes()).hexdigest(),completed=full,hold_pass=hpass,terminal_pass=tpass,events=events,phases=rows,endpoint=q.tolist(),velocity=v.tolist())
if __name__=='__main__':
 n=int(sys.argv[1]);case=sys.argv[2];r=trial(n,case);(O20/f'R20-{case}-{n}.json').write_text(json.dumps(r,indent=2,default=lambda x:x.item())+'\n');(O20/'SOURCE-LOCK.json').write_text(json.dumps(LOCK20,indent=2)+'\n');print('result',r['completed'],r['hold_pass'],r['terminal_pass'],flush=True)
