from solver_v2 import *
import sys
def trial(n,case):
 r=END18[n];q=np.r_[r['endpoint'],0.];v=np.r_[r['velocity'],0.];qi=q.copy();vi=v.copy()
 base=q.copy();rot=base.copy();rot[13]=.25;other=base.copy();other[13]=-.20
 contact=base.copy();z=palm(q)[0][2];contact[9:11]=arm_ik(base[:13],0,np.array([.8,.718,z]))
 phases=[('wrist-up',2.4,base,rot,0,0),('wrist-down',2.4,rot,other,0,0),('level',2.4,other,base,0,0),('contact',2.4,base,contact,0,0),('preload',2.4,contact,contact,0,8),('hold',2.4,contact,contact,8,8),('release',2.4,contact,base,8,0),('terminal',2.4,base,base,0,0)]
 if case=='tilted-negative':
  neg=base.copy();neg[13]=-.9;phases=[('tilted',2.4,base,neg,0,0)]
 if case=='overload-negative':phases=[('contact',2.4,base,contact,0,500),('hold',2.4,contact,contact,500,500)]
 rows=[];events=[];prev=False
 if case.startswith('gentle'):
  old=json.load(open(O19/f'R19-selected-{n}.json'));rows=old['phases'][:3];assert all(x['completed'] for x in rows);q=np.array(rows[-1]['endpoint']);v=np.array(rows[-1]['velocity']);phases=phases[3:]
 for name,T,q0,q1,l0,l1 in phases:
  dt=T/n;hist=[];bad=None
  for k in range(n):
   t=k*dt;r,rv,ra=ref(t,T,q0,q1);M,b,dat=dyn14(q,v);des=ra+16*(r-q)+8*(rv-v);des[3:9]=0;P,JJ,gaps,inside=contact19(q,dat)
   u=t/T;sm=10*u**3-15*u**4+6*u**5;load=l0+(l1-l0)*sm
   Q=M@des+b;hf=np.array([0.,load,0.]);Q-=JJ[24:].T@np.tile(hf/4,4);Fsum=Q[:9].reshape(3,3).sum(0);Q[3:6]-=Fsum/2;Q[6:9]-=Fsum/2
   af=np.linalg.solve(M,Q-b);vf=v+dt*af;alt=None;iterations=0;best=None
   for mode in ([False,True] if inside else [False]):
    defect=np.zeros(3);cd=np.zeros(4);cand=None
    for it in range(1,9):
     can=project19(q,M,af,vf,dat,P,JJ,gaps,dt,inside,defect,mode,cd)
     if can is None:break
     vn=can['vn'];qn=q+dt*vn;c,_,cc,low=palm(qn);c0=palm(q)[0];active=bool(can['imp'][8:,1].sum()>1e-8)
     if (not mode and (not inside or cc[:,1].min()-.7>=-1e-6)) or (mode and abs(c[1]-.72)<=1e-10 and np.max(abs((c-c0)[[0,2]]))<=1e-9 and abs(qn[13])<=1e-10):
      if all(x['ok'] for x in geom14(qn)):cand=can
      break
     defect=c-c0-dt*(dat[2][9]@vn);cd=low[:,1]-P[8:,1]-dt*(JJ[24:]@vn).reshape(4,3)[:,1]
    if cand is not None and (best is None or cand['objective']<best):
     alt=cand;best=cand['objective'];iterations=it
   if alt is None:bad=dict(k=k,reason='NO_PHYSICAL_SOLUTION',q=q.tolist(),v=v.tolist());break
   vn=alt['vn'];qn=q+dt*vn;c,_,cc,low=palm(qn);minimum=cc[:,1].min()-.7;maximum=low[:,1].max()-.7;active=bool(alt['imp'][8:,1].sum()>1e-8)
   a=(vn-v)/dt;Q+=COR@alt['cor'];fc=alt['imp']/dt;F,N,_=net(dat,a);fe=float(np.max(abs(fc.sum(0)-F)));me=float(np.max(abs(np.cross(P,fc).sum(0)-N)));eq=float(np.max(abs(M@a+b-Q-JJ.T@fc.ravel())));gg=geom14(qn)
   force=fc.reshape(3,4,3).sum(1);wrench=float(np.cross(P[8:]-palm(q)[0],fc[8:]).sum(0)[2]);wrist=float(JJ[:,13]@fc.ravel())
   futureinside=bool(cc[:,0].min()>=.7 and cc[:,0].max()<=1.5 and abs(cc[:,2]).max()<=.7)
   ok=all(x['ok'] for x in gg) and fe<1e-5 and me<1e-5 and eq<1e-6 and np.max(abs(Q[:9].reshape(3,3).sum(0)))<1e-8 and (not futureinside or minimum>=-1e-6) and (not active or max(abs(minimum),abs(maximum),abs(qn[13]))<=1e-10)
   if not ok:bad=dict(k=k,reason='GEOMETRY_OR_CONTACT',q=q.tolist(),v=v.tolist(),geometry=gg,palm_min_gap_m=minimum,palm_max_gap_m=maximum,theta=qn[13],force_error=fe,moment_error=me,forward_residual=eq);break
   if active!=prev:events.append(dict(phase=name,k=k,time_s=t+dt,type='activation' if active else 'release',position_reset=0));prev=active
   hist.append(dict(k=k,q=qn.tolist(),v=vn.tolist(),palm_center=c.tolist(),actual_gap_min_m=float(minimum),actual_gap_max_m=float(maximum),active=active,forces=force.tolist(),corner_points=P.tolist(),corner_forces=fc.tolist(),net_force=F.tolist(),net_moment=N.tolist(),force_error=fe,moment_error=me,forward_residual=eq,normal_residual=alt['residual'],friction_violation=alt['friction'],tangent_work=alt['tangent_work'],internal_force=Q[:9].reshape(3,3).sum(0).tolist(),correction=alt['cor'].tolist(),wrist_joint_reference_Nm=float(Q[13]),palm_contact_moment_C_Nm=wrench,palm_contact_generalized_wrist_Nm=wrist,geometry=gg,iterations=iterations))
   q,v=qn,vn
  rows.append(dict(name=name,duration_s=T,history=hist,accepted_steps=len(hist),completed=bad is None,first_fail=bad,endpoint=q.tolist(),velocity=v.tolist()))
  print(n,case,name,len(hist),sum(h['active'] for h in hist),bad,flush=True)
  if n==480 and case.startswith('gentle'):
   partial=O19/f'R19-{case}-{n}-partial.json';tmp=partial.with_suffix('.tmp');tmp.write_text(json.dumps(dict(n=n,case=case,initial_q=qi.tolist(),initial_v=vi.tolist(),phases=rows,events=events,endpoint=q.tolist(),velocity=v.tolist(),complete=False),indent=2,default=lambda x:x.item())+'\n');tmp.replace(partial)
  if bad:break
 full=len(rows)==len(phases)+(3 if case.startswith('gentle') else 0) and all(x['completed'] for x in rows);hold=next((x for x in rows if x['name']=='hold'),None);last=rows[-1]
 hpass=bool(hold and hold['completed'] and all(h['active'] for h in hold['history']) and all(4<=h['forces'][2][1]<=12 and min(h['forces'][0][1],h['forces'][1][1])>=70 for h in hold['history'][-max(1,int(n*.5/2.4)):]))
 tpass=bool(full and last['name']=='terminal' and all(not h['active'] and h['actual_gap_min_m']>=.015 and np.max(abs(np.array(h['v'][:9])))<=.001 and np.max(abs(np.array(h['v'][9:])))<=.02 for h in last['history'][-max(1,int(n*.5/2.4)):]))
 return dict(n=n,case=case,initial_q=qi.tolist(),initial_v=vi.tolist(),prior_sha256=hashlib.sha256((P18/f'R18-strict-{n}.json').read_bytes()).hexdigest(),completed=full,hold_pass=hpass,terminal_pass=tpass,events=events,phases=rows,endpoint=q.tolist(),velocity=v.tolist())
if __name__=='__main__':
 n=int(sys.argv[1]);case=sys.argv[2];r=trial(n,case);(O19/f'R19-{case}-{n}.json').write_text(json.dumps(r,indent=2,default=lambda x:x.item())+'\n');(O19/'SOURCE-LOCK.json').write_text(json.dumps(LOCK19,indent=2)+'\n');print('result',r['completed'],r['hold_pass'],r['terminal_pass'],flush=True)
