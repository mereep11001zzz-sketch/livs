import evaluate as E,arm_baseline as B,numpy as np,math,json
from pathlib import Path
D=Path(__file__).parent;OLD=json.loads((D/'r02-results.json').read_text())
def run(v,s):
 p=E.P[s['hypothetical_profile_id']];pa=E.params(p);pa['taper']=.65;o,b,obs=E.frame(v,s,0)
 rec=next(r['dining'] for r in OLD['assigned_trajectories'] if r['seat']==s['seat_id'])
 oldH=np.array(rec['joints']['H']);oldA=np.array(rec['joints']['A']); candidates=[]
 # seated torso lean from original upright. fixed feet and pelvis
 for tilt in np.linspace(0,55,23):
  x=B.arm_reach(v,s,p,rec,float(tilt))
  if x['status']=='PROXY_REACH_PASS':
   return {'status':'FIXED_SEATED_LEAN_REACH_PASS','lean_deg':float(tilt),'geometry':x,'seated_pose_changed':False}
 # alternative seated position with verified posture; no claim of reaching that posture from old
 h=pa['r'];dep=s['settings']['depth'];sh=s['settings']['seat'];foot=s['settings']['footrest']
 for hx in np.linspace(h+.02,dep-h-.02,10):
  positions=np.linspace(dep-.04,dep+.25,12) if not foot else [float((l[0]+hi[0])/2-pa['foot_l']/4) for n,l,hi in obs if n=='footrest']
  for ax in positions:
   H=np.array([hx,sh+h]);A=np.array([ax,foot+pa['ankle']]);st=E.state(H,A,0,p,pa)
   if st is None:continue
   hits,cl=E.collision(st,obs);su=E.support(st,obs,s['seat_id'],pa,True)
   if hits or not su['stable'] or len(su['foot'])!=2 or 'seat' not in su['links']:continue
   proxy={'status':'PROXY_GEOMETRY_PASS','inferred_dimensions_m':pa,'joints':{'H':H.tolist(),'A':A.tolist()}}
   for tilt in [25,35,45,55,15,0]:
    x=B.arm_reach(v,s,p,proxy,tilt)
    if x['status']=='PROXY_REACH_PASS':
     candidates.append((np.linalg.norm(H-oldH)+np.linalg.norm(A-oldA),tilt,x,H,A))
 if not candidates:return {'status':'NO_REACH_CANDIDATE','seated_pose_changed':False}
 delta,tilt,x,H,A=min(candidates,key=lambda x:(x[0],x[1]))
 # Verify torso-only lean trajectory from alternative upright, exact selected foot and H
 rows=[]
 for tt in np.linspace(0,tilt,61):
  st=E.state(H,A,math.radians(tt),p,pa);hit,cl=E.collision(st,obs);su=E.support(st,obs,s['seat_id'],pa,True)
  rows.append({'lean_deg':float(tt),'pass':not hit and su['stable'] and len(su['foot'])==2,'collision':hit,'margin_m':su['margin_m']})
 return {'status':'ALTERNATIVE_SEATED_REACH_CANDIDATE','lean_deg':tilt,'geometry':x,'seated_pose_changed':True,'H':H.tolist(),'A':A.tolist(),'torso_lean_screen':rows,'original_to_alternative_transition_measured':False}
rows=[]
for v in E.X['variants']:
 for s in v['seats']:
  x=run(v,s);rows.append({'seat':s['seat_id'],**x});print(s['seat_id'],x['status'],flush=True)
(D/'reach-results.json').write_text(json.dumps({'scope':'point reach proxy, not grasp, meal, motion or strength; alternative starting posture unconnected','rows':rows},indent=2)+'\n')
