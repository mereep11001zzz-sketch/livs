import json,pathlib,hashlib,sys,math
import numpy as np
D=pathlib.Path(__file__).resolve().parent; B=D.parents[1]
locks=[]
def source(ver,name):
 p=B/f'parallel-r{ver}'; path='representative/'+name; m={x['path']:x for x in json.loads((p/'PUBLICATION-MANIFEST.json').read_text())['files']};f=p/path
 h=hashlib.sha256(f.read_bytes()).hexdigest(); assert h==m[path]['sha256']==hashlib.sha256((p/'readback/restored'/path).read_bytes()).hexdigest()
 locks.append(dict(parent=f'parallel-r{ver}',path=path,sha256=h,bytes=m[path]['bytes']))
 return f
P5=json.loads(source('05','PHYSICAL-CANDIDATES.json').read_text()); meas=json.loads(source('05','MEASUREMENT-CONTRACT.json').read_text()); R=json.loads(source('04','strict-refined-results.json').read_text()); C=json.loads(source('04','continuous-results.json').read_text()); S=json.loads(source('04','child-step-results.json').read_text())
for n in ['evaluate.py','continuous.py','r01-input.json']:source('04',n)
sys.path.insert(0,str(B/'parallel-r04'/'representative'))
import evaluate as E
import continuous as Q4
g=9.81; W=np.array(P5['weights_prior_static_proxy'])
def dump(f,x): (D/f).write_text(json.dumps(x,indent=2,ensure_ascii=False)+'\n')
dump('SOURCE-LOCK.json',{'fixed_parent_commit':'b62db96d7dc31963cdf2af8c50c0469c21696ab7','files':locks})
# Analytic chain rule in progress q with fourth-order finite derivative in q; fixed route unchanged.
def pos(q,H0,H1,A,pa,tilt):
 H=H0+(H1-H0)*q[:,None]; Q=H+pa['torso']*np.array([np.sin(tilt*(1-q)),np.cos(tilt*(1-q))]).T
 K=np.array([E.kneeIK(h,A,pa['l1'],pa['l2']) for h in H]); AA=np.broadcast_to(A,H.shape)
 return np.stack([(H+Q)/2,(H+K)/2,(K+AA)/2,AA],axis=1)
def kinematics(r,T,N,hq):
 p=E.P[r['profile']]; pa=E.params(p); s=r['result']['samples']; H0=np.array(s[0]['joints']['H']); A=np.array(s[0]['joints']['A']); H1=np.array(s[-1]['joints']['H']); tilt=math.radians(s[0]['tilt_deg']);assert r['result']['power']==1
 u=np.linspace(0,1,N); q=10*u**3-15*u**4+6*u**5; qd=(30*u**2-60*u**3+30*u**4)/T; qdd=(60*u-180*u**2+120*u**3)/T**2
 X=pos(q,H0,H1,A,pa,tilt); xm,xp=pos(q-hq,H0,H1,A,pa,tilt),pos(q+hq,H0,H1,A,pa,tilt); x2m,x2p=pos(q-2*hq,H0,H1,A,pa,tilt),pos(q+2*hq,H0,H1,A,pa,tilt)
 Xq=(x2m-8*xm+8*xp-x2p)/(12*hq); Xqq=(-x2m+16*xm-30*X+16*xp-x2p)/(12*hq**2)
 acc=Xqq*qd[:,None,None]**2+Xq*qdd[:,None,None]
 return X,acc,A,pa,p
def envelope(K,weights,mu,width_error):
 X,acc,A,pa,p=K; F=(acc+[0,g])*p['mass']*weights[None,:,None]
 net=F.sum(axis=1); fy=net[:,1]; moment=np.sum(X[:,:,0]*F[:,:,1]-X[:,:,1]*F[:,:,0],axis=1)
 lo=A[0]-.25*pa['foot_l']+width_error; hi=A[0]+.75*pa['foot_l']-width_error
 valid=fy>0; cop=np.divide(moment,fy,out=np.zeros_like(fy),where=valid); margin=np.minimum(cop-lo,hi-cop); mu_req=np.max(abs(net[:,0])/np.maximum(fy,1e-14)) if np.all(valid) else None
 # Distributed equivalent normal forces at edges, split equally left/right in symmetric proxy.
 front=(moment-lo*fy)/(hi-lo); rear=fy-front
 recon=lo*rear+hi*front
 return dict(min_normal_N=float(fy.min()),max_normal_N=float(fy.max()),min_COP_margin_m=float(margin.min()),max_required_mu=None if mu_req is None else float(mu_req),min_edge_normal_N=float(min(front.min(),rear.min())),force_moment_residual_Nm=float(max(abs(recon-moment))),necessary_pass=bool(np.all(valid) and margin.min()>=0 and mu_req is not None and mu_req<=mu))
adult=[]
for r in R['rows']:
 if r['result']['status']!='SAMPLED_PROXY_PASS':continue
 old=next(x for x in P5['adult'] if x['seat']==r['seat']); trs=[]
 for T in [1.,2.,4.,6.,8.]:
  K=kinematics(r,T,801,1e-4); K2=kinematics(r,T,1601,5e-5)
  base=envelope(K,W,.4,0); fine=envelope(K2,W,.4,0)
  cases=[]
  for delta in [-.05,0,.05]:
   w=W+[delta,-delta,0,0]
   for mu in [.2,.4,.6]:
    for tol in [0,.002,.005]:
     x=envelope(K2,w,mu,tol);cases.append(dict(torso_mass_transfer=delta,mu=mu,support_inset_m=tol,**x))
  oldt=next(x for x in old['trials'] if x['T_s']==T)
  trs.append(dict(T_s=T,base=base,fine=fine,prior_margin_m=oldt['min_COP_margin_m'],difference_prior_m=fine['min_COP_margin_m']-oldt['min_COP_margin_m'],refinement_margin_delta_m=abs(base['min_COP_margin_m']-fine['min_COP_margin_m']),robust_pass_count=sum(x['necessary_pass'] for x in cases),cases=cases))
 adult.append(dict(seat=r['seat'],profile=r['profile'],prior_space_margin_m=old['prior_clearance_budget_m'],trials=trs,actual_bodily_action=False))
# Footstep piecewise sampled with actual fixture boxes, R05 endpoint. First shift COM and load, then swing with toe lift. 
def childstate(hip,ankles,p,pa):
 links=[]; feet=[];com=.58*(hip+[0,pa['torso']/2,0]); minimum_reach_margin=1e9
 for az,ank in zip([pa['lat'],-pa['lat']],ankles):
  h=hip+[0,0,az];d=np.linalg.norm(ank-h);l1,l2=pa['l1'],pa['l2'];minimum_reach_margin=min(minimum_reach_margin,l1+l2-d,d-abs(l1-l2))
  if not abs(l1-l2)<d<l1+l2:return None
  e=(ank-h)/d; v=np.array([1.,0,0]);v-=e*np.dot(v,e);v/=np.linalg.norm(v);ax=(l1*l1-l2*l2+d*d)/(2*d);k=h+ax*e+math.sqrt(l1*l1-ax*ax)*v
  for label,a,b,r,taper in [('thigh',h,k,pa['r'],.65),('shin',k,ank,pa['lower'],1)]:links.append((label,np.array([a,b]),np.array([r,r*taper])))
  feet.append((ank+[-.25*pa['foot_l'],-pa['ankle'],-pa['foot_w']/2],ank+[.75*pa['foot_l'],.01,pa['foot_w']/2]))
  com+=.125*(h+k)/2+.065*(k+ank)/2+.02*ank
 for z in np.linspace(-p['shoulder_width']/2+pa['torso_r'],p['shoulder_width']/2-pa['torso_r'],5):
  a=hip+[0,0,z];links.append(('torso',np.array([a,a+[0,pa['torso'],0]]),np.array([pa['torso_r']]*2)))
 return dict(segments=links,feet=feet,com=com,reach_margin=minimum_reach_margin)
child=[]
for row in S['rows']:
 old=next(x for x in P5['child'] if x['seat']==row['seat']); p=E.P[row['profile']]; pa=E.params(p); var=next(v for v in E.X['variants'] if any(s['seat_id']==row['seat'] for s in v['seats']));seat=next(s for s in var['seats'] if s['seat_id']==row['seat']); o,b,obs=E.frame(var,seat,.35)
 # R03 separate proposed footrest shift, other furniture unchanged. Verify moved platform matches recorded R04 geometry.
 obs=[(n,np.array(row['platform_lo']),np.array(row['platform_hi'])) if n=='footrest' else (n,l,h) for n,l,h in obs]
 a=np.array(row['r03_ankle']); target=np.array(row['forward_ankle_target']); lat=pa['lat'];h0=np.array(row['r03_standing_H']+[0.]);h1=np.array(old['hip_xyz']); A=np.array([*a,lat]); swing0=np.array([*a,-lat]);target=np.array([*target,-lat])
 trials=[]
 for route,lift in [('arc',.04),('arc',.08),('arc',.12),('three_phase',.04),('three_phase',.08),('three_phase',.12)]:
  rows=[]
  for phase in ['load_shift','swing']:
   for t in np.linspace(0,1,81):
    if phase=='load_shift':hip=h0+(h1-h0)*t;swing=swing0
    else:
     hip=h1
     if route=='arc':swing=swing0+(target-swing0)*t+np.array([0,lift*4*t*(1-t),0])
     else:
      peak=np.array([0,lift,0]); end_high=target.copy();end_high[1]=swing0[1]+lift
      if t<.25:swing=swing0+peak*(t/.25)
      elif t<.75:swing=swing0+peak+(end_high-swing0-peak)*((t-.25)/.5)
      else:swing=end_high+(target-end_high)*((t-.75)/.25)
    st=childstate(hip,[A,swing],p,pa)
    if st is None:rows.append(dict(phase=phase,t=float(t),IK=False));continue
    lo,up,pair,fb=Q4.exact_space(st,obs)
    support=[st['feet'][0]] if phase=='swing' else st['feet']; cs=st['com']; mn=min(min(x[0][0] for x in support)-cs[0],0)
    margin=min(cs[0]-min(x[0][0] for x in support),max(x[1][0] for x in support)-cs[0],cs[2]-min(x[0][2] for x in support),max(x[1][2] for x in support)-cs[2])
    floor_ok=all(f[0][1]>=-1e-6 for f in st['feet'])
    rows.append(dict(phase=phase,t=float(t),IK=True,clearance_lower_m=lo,pair=pair,foot_collision=fb,static_support_margin_m=float(margin),floor_ok=floor_ok,pass_sample=bool(lo>=-.001 and not fb and margin>=0 and floor_ok)))
  trials.append(dict(route=route,lift_m=lift,passed_samples=sum(x.get('pass_sample',False) for x in rows),total=len(rows),IK_fail=sum(not x['IK'] for x in rows),min_clearance_lower_m=min(x['clearance_lower_m'] for x in rows if x['IK']),min_static_margin_m=min(x['static_support_margin_m'] for x in rows if x['IK']),fully_sampled_pass=all(x.get('pass_sample',False) for x in rows),samples=rows))
 child.append(dict(seat=row['seat'],profile=row['profile'],footrest_changed_candidate_only=True,actual_step_off=False,trials=trials))
# utensil static force + turning moment proxy: two opposed friction contacts at half spacing along longitudinal shaft.
ut=[]
for mass in [.02,.04,.06]:
 for mu in [.1,.3,.5,.8]:
  for offset in [0,.02,.04]:
   for sep in [.01,.02,.04]:
    # plane moment M=mg*offset; forces f1+f2=mg and (f1-f2)*sep/2=M
    f=mass*g; m=f*offset; f1=f/2+m/sep;f2=f/2-m/sep;N=max(abs(f1),abs(f2))/mu
    ut.append(dict(mass_kg=mass,mu=mu,center_of_mass_offset_m=offset,contact_separation_m=sep,required_normal_each_N=N,translation_residual_N=abs(f1+f2-f),moment_residual_Nm=abs((f1-f2)*sep/2-m),below_slips=bool(mu*.9*N<max(abs(f1),abs(f2))),above_balances=bool(mu*1.1*N>=max(abs(f1),abs(f2))),actual_grasp=False))
dump('R06-CANDIDATES.json',dict(scope='analytic time ramp and distributed contact necessary only; sampled asymmetric child step; ideal two-contact utensil equilibrium; no actual body',adult=adult,child=child,utensil=ut,actual_body_actions=0,actual_action_time_measured=False,production_authorization=False))
for a in adult:print(a['seat'],[(t['T_s'],t['robust_pass_count'],round(t['fine']['min_COP_margin_m'],6)) for t in a['trials']])
for a in child:print(a['seat'],[(t['route'],t['lift_m'],t['passed_samples'],t['IK_fail'],t['min_clearance_lower_m']) for t in a['trials']])
