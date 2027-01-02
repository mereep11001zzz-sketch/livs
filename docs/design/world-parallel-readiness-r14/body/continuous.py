# Conservative continuous geometry certificate for actual linearly integrated q segments. Not continuous-time force certification.
import pathlib,json,hashlib,ast,numpy as np
D=pathlib.Path(__file__).resolve().parent;source=(D/'run.py').read_text().split('\ncases=[(120,')[0];exec(compile(source,str(D/'continuous.py'),'exec'))
P7=B/'parallel-r07/representative/run.py';M7=json.load(open(B/'parallel-r07/PUBLICATION-MANIFEST.json'));rec=next(x for x in M7['files'] if x['path']=='representative/run.py');sha=hashlib.sha256(P7.read_bytes()).hexdigest();assert sha==rec['sha256']==hashlib.sha256((B/'parallel-r07/readback/restored/representative/run.py').read_bytes()).hexdigest();fn=next(x for x in ast.parse(P7.read_text()).body if isinstance(x,ast.FunctionDef) and x.name=='speed_bounds');exec(compile(ast.Module(body=[fn],type_ignores=[]),'R07-locked','exec'))
# Exact swept overlap of fixed axis-aligned foot at linear translation; strict .001 m overlap criterion identical to Q4.
def swept_foot(a,b,obstacles):
 flo=a+np.array([-.25*pa['foot_l'],-pa['ankle'],-pa['foot_w']/2]);fhi=a+np.array([.75*pa['foot_l'],.01,pa['foot_w']/2]);d=b-a;bad=[]
 for name,lo,hi in obstacles:
  # overlap > 1mm demands foot high > obstacle low+1mm and foot low < obstacle high-1mm.
  L=0.;H=1.;valid=True
  for i in range(3):
   lower=lo[i]+.001-fhi[i];upper=hi[i]-.001-flo[i]
   if abs(d[i])<1e-18:
    if not lower<0<upper:valid=False;break
   else:
    x=lower/d[i];y=upper/d[i];L=max(L,min(x,y));H=min(H,max(x,y));
  if valid and H>L+1e-14:bad.append(dict(obstacle=name,overlap_fraction=[L,H]))
 return bad

def verify_step(q0,q1,obs):
 # Lipschitz bounds for knee position and segment endpoints follow the fixed R07 analytic IK derivative bound.
 bs=[]
 for j,z in [(6,pa['lat']),(3,-pa['lat'])]:
  h0=q0[:3]+[0,0,z];h1=q1[:3]+[0,0,z];a0=q0[j:j+3];a1=q1[j:j+3];res=speed_bounds(h0,h1,a0,a1,pa)
  if res is None:return dict(pass_=False,reason='IK derivative bound unavailable')
  bs.append(res[0])
 L=max(*bs,float(np.linalg.norm(q1[:3]-q0[:3])));footbad=[]
 for j in [3,6]:footbad+=swept_foot(q0[j:j+3],q1[j:j+3],obs)
 if footbad:return dict(pass_=False,reason='swept foot',footbad=footbad)
 # Floor bottom is linear; the same -1um tolerance applies.
 if min(q0[4],q1[4],q0[7],q1[7])-pa['ankle'] < -1e-6:return dict(pass_=False,reason='floor')
 stack=[(0.,1.,0)];count=0;worst=1e9
 while stack:
  a,b,depth=stack.pop();t=(a+b)/2;qq=q0+(q1-q0)*t;st=childstate(qq[:3],[qq[6:],qq[3:6]],p,pa)
  if st is None:return dict(pass_=False,reason='IK state')
  lo,up,pair,fb=Q4.exact_space(st,obs);lower=lo-L*(b-a)/2
  if up<-.001:return dict(pass_=False,reason='body collision',fraction=t,clearance_upper_m=up)
  if lower>=-.001:count+=1;worst=min(worst,lower);continue
  if depth>=15:return dict(pass_=False,reason='interval uncertified',fraction=[a,b],lower_m=lower)
  stack.extend([(a,t,depth+1),(t,b,depth+1)])
 return dict(pass_=True,intervals=count,min_clearance_lower_m=worst)

def audit_route(r,prior_prefix=False):
 q=np.array(r['initial_q']);groups=[]
 if prior_prefix and r['start_kind']=='center':
  rr=next(x for x in R13C['results'] if x['steps']==r['steps'] and x['plan']=='com-3' and x['correction_limit_N']==20);p0=json.load(open(B/'parallel-r10/representative/R10-COMPLIANT.json'))['baseline'];oldq=np.r_[p0['endpoint'],A];q=oldq
  for p0 in rr['phases']:
   if p0['name'] in ['settle','hold','lower','center']:groups.append(('R13-'+p0['name'],p0['history']))
   if p0['name']=='center':break
 groups.extend((p0['name'],p0['history']) for p0 in r['phases']);res=[]
 for name,history in groups:
  bad=[];count=0;mincl=1e9
  for h in history:
   qn=np.array(h['q'])
   for i,o in enumerate(obs):
    v=verify_step(q,qn,o)
    if not v['pass_']:bad.append(dict(k=h['k'],seat=i,detail=v))
    else:count+=v['intervals'];mincl=min(mincl,v['min_clearance_lower_m'])
   q=qn
  res.append(dict(phase=name,steps=len(history),certified_subintervals=count,min_clearance_lower_m=mincl if count else None,unverified_or_failed=bad,pass_=not bad))
 return dict(steps=r['steps'],case=r['case'],limit_N=r['limit_N'],terminal_hold_pass=r.get('terminal_hold_pass'),scope='geometry of accepted linear q integration segments; forces at discrete accepted samples',phases=res,pass_=all(x['pass_'] for x in res))
rows=[]
only=int(sys.argv[1]) if len(sys.argv)>1 else None
# Select complete bridge from each family and highest resolution; not skip failed evidence (all route files retained separately).
for label,fn in [('base','R14-CANDIDATES.json'),('tracked','R14-TRACKED.json')]:
 f=D/fn
 if f.exists():x=json.load(open(f))
 else:x=dict(results=[json.load(open(k)) for k in sorted(D.glob('R14-RUN-*.json' if label=='base' else 'R14-TRACKED-RUN-*.json'))])
 if not x['results']:continue

 for n in ([120] if label=='base' else [120,240,480]):
  if only is not None and n!=only:continue
  rr=[r for r in x['results'] if r['steps']==n and r.get('start_kind')=='center'];
  if not rr:continue
  r=max(rr,key=lambda z:(z.get('terminal_hold_pass',False),z['completed'],len(z['phases']),sum(p['accepted_steps'] for p in z['phases'])));v=audit_route(r,True);v['family']=label;rows.append(v);print(label,n,v['pass_'],[(p['phase'],p['steps'],p['pass_'],len(p['unverified_or_failed'])) for p in v['phases']],flush=True)
(D/(f'R14-CONTINUOUS-{only}.json' if only is not None else 'R14-CONTINUOUS-GEOMETRY.json')).write_text(json.dumps(dict(scope='conservative continuous swept geometry; not continuous-time dynamics/contact force',source_r07_sha256=sha,results=rows),indent=2,default=lambda x:x.item())+'\n')
