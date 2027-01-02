from continuation import *
def mechanical(q,v):
 C,R,I,m,*_=kin15(q);eps=1e-6/max(1,np.linalg.norm(v));cp,rp,*_=kin15(q+eps*v);cm,rm,*_=kin15(q-eps*v);V=(cp-cm)/(2*eps);W=vee(((rp-rm)/(2*eps))@R.transpose(0,2,1));Iw=R@I@R.transpose(0,2,1)
 return float(np.sum(m[:,None]*V*V)/2+np.sum(W*np.einsum('bij,bj->bi',Iw,W))/2-np.sum(m*(C@g)))
def work(q,q1,F,Q):
 pd=palm15(q1)[3]-palm15(q)[3];fd=np.vstack([np.repeat((q1[3:6]-q[3:6])[None],4,axis=0),np.repeat((q1[6:9]-q[6:9])[None],4,axis=0)])
 return float(Q@(q1-q)),float(np.sum(F[8:]*pd)),float(np.sum(F[:8]*fd))
def audit(n,case='recover'):
 r=json.load(open(O26/f'R26-{case}-{n}.json'));s=START26[n];e=r['event'];fix=fixture24(s['dx']);q0=np.array(e['initial_q']);v0=np.array(e['initial_v']);qe=np.array(e['q']);vm=np.array(e['v_minus']);c=next(x for x in r['choices'] if x['mode']==r['selected_mode'])['chosen'];vp=np.array(c['v_plus']);H=r['history'];checks=0;bad=[];worst={};geo=0;cache={}
 def ck(name,val,lim):
  nonlocal checks
  val=float(val);checks+=1;worst[name]=max(worst.get(name,0.),val)
  if val>lim:bad.append(dict(name=name,value=val,limit=lim))
 def geom(a,b):
  nonlocal geo
  for i,o in enumerate(fix['obstacles']):
   L=C26.bound(a,b);pl,_=C26.plane(a,b,fix);margin,spent=cache.get(i,(-1.,0.))
   if L is not None and pl and margin-spent-L>=0:ok,num=True,1;cache[i]=(margin,spent+L)
   else:
    ma=C26.metrics(a,o);margin=min(ma[:2])
    if L is not None and pl and not ma[3] and margin-L>=0:ok,num=True,1;cache[i]=(margin,L)
    else:
     ok,num=C26.interval(a,b,o,fix);mb=C26.metrics(b,o);cache[i]=(min(mb[:2]) if not mb[3] else -1.,0.)
   ck('continuous geometry',int(not ok),0);geo+=num
 ck('exact prior q',max(abs(q0-s['q'])),0);ck('exact prior v',max(abs(v0-s['v'])),0);ck('free event integration',max(abs(qe-q0-e['offset_s']*vm)),1e-12)
 ck('event bracket width',e['bracket'][1]-e['bracket'][0],1e-12);ck('event gap',abs(gap(qe,s)),1e-10);ck('left side nonpenetrating',max(0,-gap(qe,s)),1e-12);ck('right bracket sign',max(0,e['gap_right_m']),1e-12)
 ck('free force',e['free_force_residual'],1e-5);ck('free moment',e['free_moment_residual'],1e-5);ck('free forward',e['free_forward_residual'],1e-6);geom(q0,qe)
 M,b,d=dyn15(qe,vm);P,J,_,_=contact20(qe,d,fix);lam=np.array(c['impulses_Ns']);G=J[[0,1,2,12,13,14,24+3*s['edge'],25+3*s['edge'],26+3*s['edge']]]
 ck('impact generalized momentum independent',max(abs(M@(vp-vm)-G.T@lam.ravel())),1e-8);ck('impact nonnegative normals',max(0,-lam[:,1].min()),1e-12);ck('impact normal after',abs(float(J[25+3*s['edge']]@vp)),1e-9);ck('impact no positive kinetic',max(0,c['deltaK_J']),1e-12);ck('impact closed-form lambda',c['closed_form_error_Ns'],1e-10)
 E0=mechanical(q0,v0);Em=mechanical(qe,vm);Ep=mechanical(qe,vp);impact=Ep-Em;ck('independent rigid-body kinetic jump',abs(impact-c['deltaK_J']),1e-9)
 fw=work(q0,qe,np.array(e['free_force']),np.array(e['free_generalized_actuation']));W=sum(fw);pre_res=Em-E0-W
 q=qe.copy();v=vp.copy();last_t=s['k']*e['dt']+e['offset_s'];corrW=0.;records=[];max_gap=0.;first_bad=None
 for i,h in enumerate(H):
  q1=np.array(h['q']);v1=np.array(h['v']);dt=h['h'];F=np.array(h['corner_forces']);P=np.array(h['corner_points']);Q=np.array(h['actuation'])
  ck('q continuity',max(abs(q-h['q0'])),0);ck('v continuity',max(abs(v-h['v0'])),0);ck('step integration',max(abs(q1-q-dt*v1)),1e-12)
  ck('force residual',h['force_residual'],1e-5);ck('moment residual',h['moment_residual'],1e-5);ck('forward residual',h['forward_residual'],1e-6);ck('friction',max(0,np.max(abs(F[:,[0,2]]).sum(1)-.4*F[:,1])),1e-5);ck('normal',max(0,-F[:,1].min()),1e-8);ck('physical cap',max(0,F[8:,1].sum()-h['cap_N']),1e-6)
  ck('body internal net force',h['internal_F'],1e-8);ck('plane',max(0,-h['palm_gap_m']),1e-6)
  if h['active']:
   ck('active actual gap',max(abs(palm15(q1)[3][h['active'],1]-.715)),1e-10);ck('active tangent',max(abs((palm15(q1)[3][h['active']]-palm15(q)[3][h['active']])[:,[0,2]]).ravel()),1e-9)
  if i%max(1,n//12)==0 or i==len(H)-1:
   MM,bb,dd=dyn15(q,v);a=(v1-v)/dt;netF,netN,_=net(dd,a);ck('independent finite force',max(abs(netF-F.sum(0))),1e-5);ck('independent finite moment',max(abs(netN-np.cross(P,F).sum(0))),1e-5);ck('independent finite forward',max(abs(MM@a+bb-Q-contact20(q,dd,fix)[1].T@F.ravel())),1e-6)
  geom(q,q1);ww=work(q,q1,F,Q);W+=sum(ww);corr=float((COR20@np.array(h['correction']))@(q1-q));corrW+=corr;energy=mechanical(q1,v1)
  records.append(dict(i=i,phase=h['phase'],physical_time_s=h['t'],dt=dt,body_energy_J=energy,control_work_J=ww[0],correction_work_subset_J=corr,palm_work_J=ww[1],foot_work_J=ww[2],cumulative_residual_J=energy-E0-impact-W))
  q,v=q1,v1
 ans=dict(n=n,case=case,checks=checks,passes=checks-len(bad),failures=bad,worst=worst,continuous_intervals=geo,body_pre_event_work_residual_J=pre_res,independent_impact_energy_J=impact,finite_control_work_J=W,finite_correction_work_subset_J=corrW,body_end_residual_J=mechanical(q,v)-E0-impact-W,physical_impulse_gate=r['physical_impulse_gate'],reduced_trajectory_complete=r['reduced_completed'],records=records)
 (O26/f'AUDIT-{case}-{n}.json').write_text(json.dumps(ans,separators=(',',':'),default=lambda x:x.item())+'\n');print(n,case,ans['passes'],checks,geo,ans['body_end_residual_J'],bad[:3],flush=True)
if __name__=='__main__':audit(int(sys.argv[1]),sys.argv[2] if len(sys.argv)>2 else 'recover')
