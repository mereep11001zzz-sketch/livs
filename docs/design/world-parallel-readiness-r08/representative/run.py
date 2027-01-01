import os,sys,pathlib,json,math,hashlib,ast
import numpy as np
from scipy.optimize import linprog
D=pathlib.Path(__file__).resolve().parent;B=D.parents[1];LOCK=[]
def load(v,n):
 p=B/f'parallel-r{v}'/'representative'/n; manifest=json.loads((p.parent.parent/'PUBLICATION-MANIFEST.json').read_text()); rec=next(x for x in manifest['files'] if x['path']=='representative/'+n); data=p.read_bytes();h=hashlib.sha256(data).hexdigest();assert h==rec['sha256']==hashlib.sha256((p.parent.parent/'readback/restored/representative'/n).read_bytes()).hexdigest();LOCK.append(dict(path=str(p.relative_to(B)),sha256=h,bytes=len(data)));return p
R7=json.loads(load('07','R07-CANDIDATES.json').read_text());R5=json.loads(load('05','PHYSICAL-CANDIDATES.json').read_text());R4=json.loads(load('04','child-step-results.json').read_text());load('04','r01-input.json');load('04','evaluate.py');src=load('06','run.py').read_text();sys.path.insert(0,str(B/'parallel-r04/representative'));import evaluate as E
fn=next(n for n in ast.parse(src).body if isinstance(n,ast.FunctionDef) and n.name=='childstate');exec(compile(ast.Module(body=[fn],type_ignores=[]),'r06-locked','exec'))
g=np.array([0.,-9.81,0.]);mu=.4
# Seven rigid segments; R06 mass fractions & fixed ankle-centred foot COM; solid-cylinder link inertias/cuboid foot inertias are hypothetical.
def bodies(h,A,S,p,pa):
 st=childstate(h,[A,S],p,pa);c=[];R=[];I=[];m=[]
 def cyl(a,b,r,w):
  d=b-a;L=np.linalg.norm(d);u=d/L;v=np.cross(u,[0,0,1.]);v/=np.linalg.norm(v);waxis=np.cross(u,v);rot=np.stack([u,v,waxis],axis=1);mass=p['mass']*w
  c.append((a+b)/2);R.append(rot);I.append(np.diag([mass*r*r/2,mass*(3*r*r+L*L)/12,mass*(3*r*r+L*L)/12]));m.append(mass)
 cyl(h,h+np.array([0,pa['torso'],0]),pa['torso_r'],.58)
 for i in range(2):
  a,b=st['segments'][i*2][1];cyl(a,b,pa['r'],.125);a,b=st['segments'][i*2+1][1];cyl(a,b,pa['lower'],.065)
  ankle=[A,S][i];mass=.02*p['mass'];L=pa['foot_l'];W=pa['foot_w'];H=pa['ankle']+.01;c.append(ankle);R.append(np.eye(3));I.append(mass/12*np.diag([H*H+W*W,L*L+W*W,L*L+H*H]));m.append(mass)
 M=np.array(m);C=np.array(c);assert np.linalg.norm(np.sum(C*M[:,None],axis=0)/sum(M)-st['com'])<1e-12
 return C,np.array(R),np.array(I),M,st

def corners(ank,platform,pa):
 lo=np.maximum(ank+[-.25*pa['foot_l'],-pa['ankle'],-pa['foot_w']/2],platform[0]);hi=np.minimum(ank+[.75*pa['foot_l'],.01,pa['foot_w']/2],platform[1]);assert abs(ank[1]-pa['ankle']-hi[1])<1e-8 and np.all(hi[[0,2]]>lo[[0,2]])
 return np.array([[x,hi[1],z] for x in [lo[0],hi[0]] for z in [lo[2],hi[2]]])
def skew(p):
 x,y,z=p;return np.array([[0,-z,y],[z,0,-x],[-y,x,0.]])
# exact force/moment about world origin; contact uses inscribed 4-sided friction pyramid |fx|+|fz|<=mu*fy.
def contact_setup(P):
 n=len(P);A=np.concatenate([np.vstack([np.eye(3),skew(x)]) for x in P],axis=1);U=np.zeros((n*4,n*3));
 for i in range(n):
  for j,(sx,sz) in enumerate([(1,1),(1,-1),(-1,1),(-1,-1)]):U[4*i+j,3*i:3*i+3]=[sx,-mu,sz]
 return A,U,[(None,None),(0,None),(None,None)]*n

def contact(P,F,T,setup=None):
 A,U,bd=contact_setup(P) if setup is None else setup; rhs=np.concatenate([F,T]);scale=max(1,np.linalg.norm(rhs));res=linprog(np.zeros(A.shape[1]),A_ub=U,b_ub=np.zeros(len(U)),A_eq=A,b_eq=rhs/scale,bounds=bd,method='highs',options={'primal_feasibility_tolerance':1e-9,'dual_feasibility_tolerance':1e-9});
 if not res.success:return None
 x=res.x*scale;eq=float(np.max(np.abs(A@x-rhs)));fr=float(max(0,np.max(U@x)));assert eq<1e-5 and fr<1e-6
 return x.reshape(-1,3),eq,fr

def derivative(X,dt):return np.gradient(X,dt,axis=0,edge_order=2)
def phase_data(H0,H1,A,S0,S1,p,pa,T,n):
 u=np.linspace(0,1,n);q=10*u**3-15*u**4+6*u**5;D=[]
 for f in q:D.append(bodies(H0+(H1-H0)*f,A,S0+(S1-S0)*f,p,pa))
 C=np.array([v[0] for v in D]);R=np.array([v[1] for v in D]);J=np.array([v[2] for v in D]);M=D[0][3];dt=T/(n-1)
 v=derivative(C,dt);a=derivative(v,dt);v[[0,-1]]=0;a[[0,-1]]=0
 # angular velocity from Rdot R^T, take skew part; angular momentum I_world*omega; derivative.
 W=derivative(R,dt)@np.swapaxes(R,-1,-2);W=(W-np.swapaxes(W,-1,-2))/2;w=np.stack([W[:,:,2,1],W[:,:,0,2],W[:,:,1,0]],axis=-1);w[[0,-1]]=0;Iw=R@J@np.swapaxes(R,-1,-2);L=np.einsum('nbij,nbj->nbi',Iw,w);dL=derivative(L,dt);dL[[0,-1]]=0
 F=(a-g)*M[None,:,None];N=np.cross(C,F)+dL
 return F,N,C,D

def phase(H0,H1,A,S0,S1,p,pa,platform,dual,T,n):
 F,N,C,D=phase_data(H0,H1,A,S0,S1,p,pa,T,n);P=corners(A,platform,pa)
 if dual:P=np.vstack([P,corners(S0,platform,pa)])
 setup=contact_setup(P);fail=0;eq=fr=0.;peak=0.;max_force=0.;last=None;worstcop=1e9;rows=[]
 for k in range(n):
  f=F[k].sum(0);t=N[k].sum(0);max_force=max(max_force,np.linalg.norm(f));res=contact(P,f,t,setup)
  if f[1]>0:
   # moment at horizontal support plane gives actual CoP, independent of LP; note contact polygon may be non-rectangular.
   y=platform[1][1];cop=np.array([(t[2]+y*f[0])/f[1],(y*f[2]-t[0])/f[1]]);lo=P[:,[0,2]].min(0);hi=P[:,[0,2]].max(0);margin=float(np.min(np.minimum(cop-lo,hi-cop)));worstcop=min(worstcop,margin)
  else:margin=None
  if res is None:fail+=1;continue
  X,e,b=res;eq=max(eq,e);fr=max(fr,b)
  # Newton-Euler subtree force/moment about each joint. Joint wrench is NOT capacity acceptance.
  st=D[k][4];
  for leg in range(2):
   idx=1+3*leg;th=st['segments'][2*leg][1];sh=st['segments'][2*leg+1][1];force_ext=np.zeros(3);moment_ext=np.zeros(3)
   if leg==0 or dual:
    sl=slice(leg*4,leg*4+4);force_ext=X[sl].sum(0);moment_ext=np.cross(P[sl],X[sl]).sum(0)
   for start,joint in [(idx,th[0]),(idx+1,sh[0]),(idx+2,sh[1])]:
    wrenchF=F[k,start:idx+3].sum(0)-force_ext;wrenchM=N[k,start:idx+3].sum(0)-moment_ext-np.cross(joint,wrenchF);peak=max(peak,float(np.linalg.norm(wrenchM)))
  if k in [0,n//2,n-1]:rows.append(dict(sample=k,contact_points=P.tolist(),forces_N=X.tolist(),required_force_N=f.tolist(),required_moment_Nm=t.tolist(),residual=e))
 return dict(samples=n,failed_contact_samples=fail,all_contact_samples_feasible=fail==0,max_balance_residual=eq,max_friction_violation_N=fr,max_joint_wrench_Nm=peak,max_external_force_N=max_force,min_COP_bbox_margin_m=worstcop,example_wrenches=rows)

# analytic matched controls: centered static, out-of-support, friction violation, applied yaw with no tangential capacity.
P=np.array([[x,0,z] for x in [-.1,.1] for z in [-.05,.05]]);controls=[]
for label,F,T,expected in [('centered_static',[0,100,0],[0,0,0],True),('out_of_polygon',[0,100,0],[0,0,15],False),('outside_friction',[50,100,0],[0,0,0],False),('pure_excess_yaw',[0,100,0],[0,20,0],False)]:
 got=contact(P,np.array(F),np.array(T)) is not None;controls.append(dict(name=label,expected=expected,observed=got,pass_=got==expected))
# test rotating rigid rod about fixed center, angular momentum derivative known I*alpha. Independent matrices and cross/skew based estimate.
for N in [81,161,321]:
 t=np.linspace(0,1,N);theta=.5*2*t*t;R=np.array([[[math.cos(a),-math.sin(a),0],[math.sin(a),math.cos(a),0],[0,0,1]] for a in theta]);Wd=derivative(R,1/(N-1))@R.transpose(0,2,1);W=(Wd-Wd.transpose(0,2,1))/2;L=3*W[:,1,0];m=derivative(L,1/(N-1));err=float(np.max(np.abs(m[2:-2]-6)));controls.append(dict(name=f'analytic_rotating_rod_{N}',expected_Nm=6,error_Nm=err,pass_=err<.01))
results=[]
for row in R4['rows']:
 old=next(x for x in R5['child'] if x['seat']==row['seat']);p=E.P[row['profile']];pa=E.params(p);platform=np.array([row['platform_lo'],row['platform_hi']]);a=np.array(row['r03_ankle']);target=np.array(row['forward_ankle_target']);lat=pa['lat'];h0=np.array(row['r03_standing_H']+[0.]);h1=np.array(old['hip_xyz']);A=np.array([*a,lat]);b0=np.array([*a,-lat]);b1=np.array([*target,-lat]);tr=[]
 for lift in [.04,.08,.12]:
  high=b0+[0,lift,0];eh=b1.copy();eh[1]=high[1];phases=[('load_shift',h0,h1,b0,b0,True,.5),('lift',h1,h1,b0,high,False,.25),('advance',h1,h1,high,eh,False,.5),('lower',h1,h1,eh,b1,False,.25)];ts=[]
  for mult in [1,2,4]:
   out=[]
   for name,x,y,s,e,dual,duration in phases:
    coarse=phase(x,y,A,s,e,p,pa,platform,dual,duration*mult,81);fine=phase(x,y,A,s,e,p,pa,platform,dual,duration*mult,161);out.append(dict(name=name,duration_s=duration*mult,coarse=coarse,fine=fine))
   ts.append(dict(total_s=1.5*mult,phases=out,all_samples_feasible=all(x['fine']['all_contact_samples_feasible'] for x in out)))
  tr.append(dict(lift_m=lift,timed=ts));print(row['seat'],lift,[(t['total_s'],t['all_samples_feasible']) for t in ts],flush=True)
 results.append(dict(seat=row['seat'],profile=row['profile'],trials=tr))
(D/'SOURCE-LOCK.json').write_text(json.dumps({'files':LOCK,'numpy':np.__version__,'algorithm':'Newton–Euler rigid segment, finite derivative and SciPy HiGHS local CPU LP'},indent=2)+'\n');(D/'R08-CANDIDATES.json').write_text(json.dumps(dict(results=results,controls=controls,body_model='7 rigid segments, prescribed exact R07 path, inverse dynamics with distributed contact; no forward actuation or biological capacities',adult_1mm_prior_pass=0,utensil_grip_verified=False,actual_body_actions=0,production_authorization=False),indent=2)+'\n')
