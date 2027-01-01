import json,pathlib,hashlib,sys,math,ast
import numpy as np
D=pathlib.Path(__file__).resolve().parent;B=D.parents[1];locks=[]
def source(ver,name):
 p=B/f'parallel-r{ver}'; path='representative/'+name; m={x['path']:x for x in json.loads((p/'PUBLICATION-MANIFEST.json').read_text())['files']};f=p/path
 h=hashlib.sha256(f.read_bytes()).hexdigest(); assert h==m[path]['sha256']==hashlib.sha256((p/'readback/restored'/path).read_bytes()).hexdigest()
 locks.append(dict(parent=f'parallel-r{ver}',path=path,sha256=h,bytes=m[path]['bytes']))
 return f
def dump(f,x): (D/f).write_text(json.dumps(x,indent=2,ensure_ascii=False)+'\n')
P5=json.loads(source('05','PHYSICAL-CANDIDATES.json').read_text());M=json.loads(source('05','MEASUREMENT-CONTRACT.json').read_text());S=json.loads(source('04','child-step-results.json').read_text());R=json.loads(source('06','R06-CANDIDATES.json').read_text())
code=source('06','run.py').read_text()
for n in ['evaluate.py','continuous.py','r01-input.json','continuous-results.json','strict-refined-results.json']:source('04',n)
sys.path.insert(0,str(B/'parallel-r04'/'representative'));import evaluate as E;import continuous as Q4
fn=next(n for n in ast.parse(code).body if isinstance(n,ast.FunctionDef) and n.name=='childstate');exec(compile(ast.Module(body=[fn],type_ignores=[]),'r06-locked','exec'))
g=9.81
dump('SOURCE-LOCK.json',{'fixed_parent_commit':'ba583ae8c607a09d6a3080865109488a8b67265d','files':locks})
def speed_bounds(h0,h1,a0,a1,pa):
 # knee = h + ax*e + b*v ; v is normalized projection of +X.
 Vh=np.linalg.norm(h1-h0);Va=np.linalg.norm(a1-a0);r=a0-h0;dr=(a1-a0)-(h1-h0);V=np.linalg.norm(dr)
 q=np.clip(-np.dot(r,dr)/max(1e-30,np.dot(dr,dr)),0,1);ds=[np.linalg.norm(r+t*dr) for t in [0,q,1]];d0,d1=min(ds),max(ds)
 l1,l2=pa['l1'],pa['l2'];C=l1*l1-l2*l2
 if not abs(l1-l2)<d0<=d1<l1+l2:return None
 ax=lambda d:.5*(d+C/d)
 A=max(abs(ax(d0)),abs(ax(d1)), math.sqrt(C) if C>0 and d0<=math.sqrt(C)<=d1 else 0)
 bmin=math.sqrt(max(0,l1*l1-A*A))
 # projected unit vector |v_raw| >= sqrt(1-max|e_x|²)
 ex=max(abs(r[0]),abs((r+dr)[0]))/d0;vmin=math.sqrt(max(0,1-ex*ex))
 if bmin<=0 or vmin<=0:return None
 Ed=V/d0;Ad=.5*(1+abs(C)/d0**2)*V;Bd=A*Ad/bmin;Vd=2*Ed/vmin
 Vk=Vh+Ad+A*Ed+Bd+l1*Vd
 return max(Vh,Va,Vk),.125*(Vh+Vk)/2+.065*(Vk+Va)/2+.02*Va
def phase_proxy(h0,h1,a0,a1,b0,b1,p,pa,obs,dual,platform,duration):
 lat=pa['lat'];bs=[speed_bounds(h0+[0,0,z],h1+[0,0,z],v,w,pa) for z,v,w in [(lat,a0,a1),(-lat,b0,b1)]]
 if any(v is None for v in bs):return {'continuous_proxy_pass':False,'reason':'IK bound'}
 L=max(x[0] for x in bs);Lc=.58*np.linalg.norm(h1-h0)+sum(x[1] for x in bs)
 def state(q):return childstate(h0+(h1-h0)*q,[a0+(a1-a0)*q,b0+(b1-b0)*q],p,pa)
 # stance support surface is platform, not foot's bounding box beyond platform edges.
 st=state(0);flo=np.array([max(st['feet'][0][0][i],platform[0][i]) for i in [0,2]]);fhi=np.array([min(st['feet'][0][1][i],platform[1][i]) for i in [0,2]])
 if dual:
  flo=np.minimum(flo,[max(st['feet'][1][0][i],platform[0][i]) for i in [0,2]]);fhi=np.maximum(fhi,[min(st['feet'][1][1][i],platform[1][i]) for i in [0,2]])
 # Feet translate linearly in each route phase, axis-aligned sweep is exact in these single-axis phases.
 footbad=[];floor=True
 for f0,f1 in zip(st['feet'],state(1)['feet']):
  lo=np.minimum(f0[0],f1[0]);hi=np.maximum(f0[1],f1[1]);floor &= bool(lo[1]>=-1e-6)
  for n,l,h in obs:
   depth=float(np.min(np.minimum(h,hi)-np.maximum(l,lo)))
   if depth>.001:footbad.append([n,depth])
 # Contact geometry independently recorded at both endpoints; plane contact does not prove normal force.
 def endpoint_contact(q):
  f=state(q)['feet'];res=[]
  for lo,hi in f:
   area=float(np.prod(np.maximum(np.minimum(hi[[0,2]],platform[1][[0,2]])-np.maximum(lo[[0,2]],platform[0][[0,2]]),0)))
   res.append(dict(platform_contact=bool(area>0 and abs(lo[1]-platform[1][1])<=1e-6),platform_overlap_m2=area,sole_y_m=float(lo[1]),floor_contact=bool(abs(lo[1])<=1e-6)))
  return res
 contacts=[endpoint_contact(0),endpoint_contact(1)]
 stance_contact=all(c[0]['platform_contact'] for c in contacts) and (not dual or all(c[1]['platform_contact'] for c in contacts))
 stack=[(0.,1.,0)];ncert=0;uncertain=0;bad=[];lmin=1e9;smin=1e9
 while stack:
  a,b,dep=stack.pop();st=state((a+b)/2);lo,up,pair,fb=Q4.exact_space(st,obs);x=st['com'][[0,2]]
  m=float(min(*(x-flo),*(fhi-x)));lbound=lo-L*(b-a)/2;sbound=m-Lc*(b-a)/2
  if up<-.001 or m<0:bad.append([a,b,up,m,pair]);break
  if lbound>=-.001 and sbound>=0:ncert+=1;lmin=min(lmin,lbound);smin=min(smin,sbound);continue
  if dep>=15:uncertain+=1;continue
  stack.extend([(a,(a+b)/2,dep+1),((a+b)/2,b,dep+1)])
 # Quintic each phase: zero velocity/acceleration at join, point-mass COM COP no angular momentum estimate.
 def timed(T,N):
  t=np.linspace(0,T,N);u=t/T;q=10*u**3-15*u**4+6*u**5;X=np.array([state(x)['com'] for x in q])
  acc=np.gradient(np.gradient(X,t,axis=0,edge_order=2),t,axis=0,edge_order=2);acc[[0,-1]]=0
  fy=acc[:,1]+g;cop=X[:,[0,2]]-(X[:,1,None]-platform[1][1])*acc[:,[0,2]]/np.maximum(fy[:,None],1e-14)
  margin=float(np.min(np.minimum(cop-flo,fhi-cop)));mu=float(np.max(np.linalg.norm(acc[:,[0,2]],axis=1)/np.maximum(fy,1e-14)))
  return dict(min_normal_N=float(p['mass']*fy.min()),min_COP_margin_m=margin,max_mu=mu,necessary_pass=bool(fy.min()>0 and margin>=0 and mu<=.4))
 times=[]
 for T in duration:
  c=timed(T,161);f=timed(T,321);times.append(dict(duration_s=T,coarse=c,fine=f,COP_refine_delta_m=abs(c['min_COP_margin_m']-f['min_COP_margin_m'])))
 return dict(continuous_proxy_pass=bool(not footbad and floor and stance_contact and not bad and uncertain==0),certified_intervals=ncert,uncertain_intervals=uncertain,fail=bad,certified_clearance_lower_m=lmin if ncert else None,certified_COM_lower_m=smin if ncert else None,foot_sweep_collision=footbad,floor_ok=floor,stance_contact_proxy=stance_contact,endpoint_contacts=contacts,stance_surface_top_m=float(platform[1][1]),support_bounds_xz_m=[flo.tolist(),fhi.tolist()],timed=times)
child=[]
for row in S['rows']:
 old=next(x for x in P5['child'] if x['seat']==row['seat']);p=E.P[row['profile']];pa=E.params(p);var=next(v for v in E.X['variants'] if any(s['seat_id']==row['seat'] for s in v['seats']));seat=next(s for s in var['seats'] if s['seat_id']==row['seat']);_,_,obs=E.frame(var,seat,.35)
 platform=(np.array(row['platform_lo']),np.array(row['platform_hi']));obs=[(n,*platform) if n=='footrest' else (n,l,h) for n,l,h in obs]
 a=np.array(row['r03_ankle']);target=np.array(row['forward_ankle_target']);lat=pa['lat'];h0=np.array(row['r03_standing_H']+[0.]);h1=np.array(old['hip_xyz']);A=np.array([*a,lat]);b0=np.array([*a,-lat]);b1=np.array([*target,-lat]);tr=[]
 for lift in [.04,.08,.12]:
  high=b0+[0,lift,0];endhigh=b1.copy();endhigh[1]=high[1]
  phases=[('load_shift',h0,h1,b0,b0,True,[.5,1.,2.]),('lift',h1,h1,b0,high,False,[.25,.5,1.]),('advance',h1,h1,high,endhigh,False,[.5,1.,2.]),('lower',h1,h1,endhigh,b1,False,[.25,.5,1.])]
  results=[dict(phase=n,**phase_proxy(x,y,A,A,u,v,p,pa,obs,d,platform,T)) for n,x,y,u,v,d,T in phases]
  tr.append(dict(lift_m=lift,phases=results,continuous_proxy_pass=all(x['continuous_proxy_pass'] for x in results),timed_all_pass=[all(x.get('timed',[{'fine':{'necessary_pass':False}}]*3)[j]['fine']['necessary_pass'] for x in results) for j in range(3)],actual_step_off=False))
 child.append(dict(seat=row['seat'],profile=row['profile'],trials=tr));print(row['seat'],[(t['lift_m'],t['continuous_proxy_pass'],t['timed_all_pass']) for t in tr],flush=True)
# R06 adult discrete support with independent COP and prior geometric bounds, no offset chosen to erase failure.
adult=[]
for a in R['adult']:
 rows=[]
 for t in a['trials']:
  for inset in [0,.001,.002,.005]:
   margins=[x['min_COP_margin_m'] for x in t['cases'] if x['mu']==.4 and abs(x['support_inset_m'])<1e-12]
   prior=a['prior_space_margin_m']; space=prior-inset
   co=min(margins)-inset-t['refinement_margin_delta_m']
   rows.append(dict(T_s=t['T_s'],uncertainty_m=inset,worst_COP_m=co,prior_clearance_lower_m=prior,clearance_budget_remaining_m=space,sampled_robust_necessary_pass=bool(co>=0 and space>=0 and all(x['necessary_pass'] for x in t['cases'] if x['mu']==.4 and x['support_inset_m']==0))))
 adult.append(dict(seat=a['seat'],profile=a['profile'],cases=rows))
# Ideal two-contact grasp with inertial vertical acceleration and unknown CG/separation offsets.
ut=[]
for x in R['utensil']:
 for ay in [-2.,0.,2.]:
  for err in [0.,.002]:
   sep=x['contact_separation_m']-err;offset=x['center_of_mass_offset_m']+err
   f=x['mass_kg']*(g+ay);m=f*offset
   f1=f/2+m/sep;f2=f/2-m/sep;N=max(abs(f1),abs(f2))/x['mu']
   ut.append(dict(mass_kg=x['mass_kg'],mu=x['mu'],nominal_offset_m=x['center_of_mass_offset_m'],nominal_sep_m=x['contact_separation_m'],vertical_acc_m_s2=ay,geometry_uncertainty_m=err,required_normal_each_N=N,force_residual=abs(f1+f2-f),moment_residual=abs((f1-f2)*sep/2-m),below_slips=bool(.9*N*x['mu']<max(abs(f1),abs(f2))),above_balances=bool(1.1*N*x['mu']>=max(abs(f1),abs(f2))),actual_grasp=False))
dump('R07-CANDIDATES.json',dict(scope='bounded geometric proxy, sampled timed point-mass necessary support, adult uncertainty budget, ideal utensil load proxy',child=child,adult=adult,utensil=ut,actual_body_actions=0,actual_action_time_measured=False,production_authorization=False))
