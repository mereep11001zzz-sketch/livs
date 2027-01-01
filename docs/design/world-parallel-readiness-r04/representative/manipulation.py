import evaluate as E,numpy as np,json,math
from pathlib import Path
D=Path(__file__).parent;E.EPS=.001
O=json.loads((D/'r02-results.json').read_text());R=json.loads((D/'r03-reach-near-results.json').read_text())
def arm(sh,target,L,obs,prev):
 d=target-sh;dist=np.linalg.norm(d)
 if dist>L or dist<1e-8:return None
 e=d/dist;a=np.cross(e,[0,0,1]);a/=np.linalg.norm(a);b=np.cross(e,a);h=math.sqrt(max(0,(L/2)**2-(dist/2)**2))
 cs=[]
 for theta in np.linspace(0,2*np.pi,72,endpoint=False):
  el=sh+d/2+h*(a*math.cos(theta)+b*math.sin(theta))
  pts=np.concatenate([np.linspace(sh,el,81),np.linspace(el,target,81)])
  rad=np.ones(162)*.035;rad[-9:]=np.linspace(.035,0,9)
  lo=np.array([l for n,l,h in obs]);hi=np.array([h for n,l,h in obs])
  val=np.linalg.norm(np.maximum(np.maximum(lo[:,None,:]-pts,pts-hi[:,None,:]),0),axis=-1)-rad
  cl=float(val.min());move=np.linalg.norm(el-prev) if prev is not None else 0
  if cl>=-.001:cs.append((move,-cl,el,cl))
 if not cs:return None
 c=min(cs,key=lambda x:x[:2]);return c[2],c[3],float(c[0])
def spoon_clear(point,obs):
 # Civil utensil mock object: 160mm x 16mm capsule-shaped proxy, fixed across slots.
 # Radius and length are declared sensitivity, not actual measured product.
 pts=point+np.column_stack([np.linspace(-.08,.08,81),np.zeros(81),np.zeros(81)])
 a=np.array([l for n,l,h in obs]);b=np.array([h for n,l,h in obs])
 x=np.linalg.norm(np.maximum(np.maximum(a[:,None,:]-pts,pts-b[:,None,:]),0),axis=-1)-.008
 return float(x.min()-.001) # 2mm axis spacing -> 1mm conservative Lipschitz spatial bound
rows=[]
for v in E.X['variants']:
 for s in v['seats']:
  p=E.P[s['hypothetical_profile_id']];rec=next(z['dining'] for z in O['assigned_trajectories'] if z['seat']==s['seat_id']);rr=next(z for z in R['rows'] if z['seat']==s['seat_id']);old=rr['candidate_targets'][0]
  result={'seat':s['seat_id'],'profile':p['id'],'old_target':old['status'],'scope':'rigid utensil lift-and-stage pose, no grasp or consumption'}
  if old['status']!='FIXED_POSE_REACH_WITH_LEAN_SCREEN_PASS':result['status']='NO_R03_ARM_POSE';rows.append(result);continue
  pa=rec['inferred_dimensions_m'];obs=E.frame(v,s,0)[2];st=E.state(np.array(rec['joints']['H']),np.array(rec['joints']['A']),math.radians(old['tilt_deg']),p,pa)
  hits,cl=E.collision(st,obs);support=E.support(st,obs,s['seat_id'],pa,True)
  result['body_1mm_pass']=not hits and support['stable'] and len(support['foot'])==2 and 'seat' in support['links']
  origin=np.array(old['geometry']['target_m'])+[0,.010,0];sh=np.array(old['geometry']['shoulder_m']);points=[]
  for f in np.linspace(0,1,31):points.append(origin+[0,.06*f,0])
  for f in np.linspace(0,1,31)[1:]:points.append(origin+[-.08*f,.06,0])
  prev=np.array(old['geometry']['elbow_m']);samples=[]
  for t in points:
   a=arm(sh,t,p['arm_reach'],obs,prev);c=spoon_clear(t,obs)
   samples.append({'handle_m':t.tolist(),'arm_candidate':a is not None,'arm_sampled_clearance_m':None if a is None else a[1],'elbow_step_m':None if a is None else a[2],'utensil_axis_lower_m':c})
   if a is not None:prev=a[0]
  block=points[15];neg=obs+[('injected_spoon_block',block-.02,block+.02)]
  result.update(samples=samples,body_clearance_m=cl,negative_spoon_block_detected=spoon_clear(block,neg)<-.001,status='SAMPLED_LIFT_STAGE_PROXY_PASS' if result['body_1mm_pass'] and all(r['arm_candidate'] and r['utensil_axis_lower_m']>=-.001 for r in samples) else 'LIFT_STAGE_PROXY_FAIL')
  rows.append(result);print(s['seat_id'],result['status'],sum(r['arm_candidate'] for r in samples),min(r['utensil_axis_lower_m'] for r in samples),flush=True)
(D/'manipulation-results.json').write_text(json.dumps({'scope':'inferred static arm, rigid utensil capsule, position staging not gripping/food swallowing','rows':rows},indent=2)+'\n')
