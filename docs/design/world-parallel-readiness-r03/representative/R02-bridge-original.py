import evaluate as E
from pathlib import Path
import json,math,numpy as np
D=Path(__file__).parent
X=E.X; R=json.loads((D/'results.json').read_text()); out=[]

def pose_from_record(rec,p):
 pa=rec['inferred_dimensions_m']; j=rec['joints']; return E.state(np.array(j['H']),np.array(j['A']),0,p,pa),pa

def swept_chair(v,s,p,rec):
 # Same seated pose translated with chair; support evaluated at every translation.
 if rec.get('status')!='PROXY_GEOMETRY_PASS':return {'status':'UNAVAILABLE_NO_VALID_PULLED_STATE'}
 st,pa=pose_from_record(rec,p); rows=[]
 for pull in np.linspace(.35,0,36):
  _,_,obs=E.frame(v,s,float(pull)); hits,cl=E.collision(st,obs); su=E.support(st,obs,s['seat_id'],pa,True)
  rows.append({'pull_m':float(pull),'status':'PASS' if not hits and len(su['foot'])==2 and su['stable'] else 'FAIL','collision':hits,'contact':su,'min_clearance_m':cl})
 return {'status':'SAMPLED_GEOMETRY_ONLY_PASS' if all(r['status']=='PASS' for r in rows) else 'SAMPLED_GEOMETRY_FAIL','samples':rows,'limits':'feet slide with chair in this geometric screen; no friction/actuation or physical maneuver established'}

def arm_reach(v,s,p,rec,tilt=0):
 if rec.get('status')!='PROXY_GEOMETRY_PASS':return {'status':'NO_POSE'}
 st,pa=pose_from_record(rec,p); o,b,obs=E.frame(v,s,0); st=E.state(st['H'],st['A'],math.radians(tilt),p,pa); bodyhits,_=E.collision(st,obs); su=E.support(st,obs,s['seat_id'],pa,True);
 if bodyhits or not su['stable']:return {'status':'BODY_POSTURE_FAIL','collision':bodyhits,'support':su}
 target=np.array([s['settings']['depth']+.22,v['table_height_m'],0]); # old dining target anchored to table edge, actual geometry
 Q=st['Q']; shoulder=np.array([Q[0],Q[1],p['shoulder_width']/2-pa['torso_r']]);
 L=p['arm_reach']; # two-link equal split purely sensitivity; no arm bone measurements available
 elbow_candidates=[]
 # use spherical two-link elbow locus; evaluate 3D segment clearance against physical parts, final point is top surface only.
 d=target-shoulder; dist=np.linalg.norm(d)
 if dist>L:return {'status':'REACH_LENGTH_FAIL','distance_m':float(dist),'source_max_reach_m':L}
 e=d/dist; a=np.cross(e,[0,0,1]);a/=np.linalg.norm(a); b=np.cross(e,a);h=math.sqrt(max(0,(L/2)**2-(dist/2)**2))
 for t in np.linspace(0,2*math.pi,36,endpoint=False):
  El=shoulder+d/2+h*(a*math.cos(t)+b*math.sin(t));hits=set(); clearance=1e9
  for A,B in [(shoulder,El),(El,target)]:
   q=np.linspace(A,B,41);r=.035*np.ones(len(q));r[-5:]=np.linspace(.035,0,5) if np.all(B==target) else .035
   for n,l,h2 in obs:
    diff=np.maximum(np.maximum(l-q,q-h2),0);cl=float(np.min(np.linalg.norm(diff,axis=1)-r));clearance=min(clearance,cl)
    if cl< -E.EPS:hits.add(n)
  elbow_candidates.append((len(hits),-clearance,El,sorted(hits)))
 k,negcl,El,hits=min(elbow_candidates,key=lambda r:r[:2]); return {'status':'PROXY_REACH_PASS' if not k else 'PROXY_REACH_COLLISION_FAIL','distance_m':float(dist),'source_max_reach_m':L,'elbow_m':El.tolist(),'shoulder_m':shoulder.tolist(),'target_m':target.tolist(),'min_clearance_m':-negcl,'collision':hits,'limits':'equal split, anonymous arm geometry; actual ROM/hand grip and dimensions unverified'}

for v in X['variants']:
 for s in v['seats']:
  p=X['profiles'][s['hypothetical_profile_id']]; rec=next(r for r in R['assigned_trajectories'] if r['seat']==s['seat_id']); route=next(r for r in v['routes'] if r['seat_id']==s['seat_id']); L=route['length_m'];
  # 15 world minutes * 37/288, physical 1x. Unmeasured walking speed and fixed transition durations deliberately just candidate sensitivity.
  timing=[]
  for speed,stand_s in [(0.5,6),(1,4),(1.5,2)]:
   travel=2*L/speed; fixed=2*stand_s; timing.append(dict(assumed_walking_speed_mps=speed,assumed_each_transition_s=stand_s,roundtrip_walk_s=travel,transitions_s=fixed,budget_residual_s=115.625-travel-fixed))
  out.append({'seat':s['seat_id'],'profile':p['id'],'r01_path_m':L,'route_clearance_status':'R01 unoccupied 2D only','chair_translation':swept_chair(v,s,p,rec['pulled']),'meal_arm_proxy':arm_reach(v,s,p,rec['dining']), 'lean_reach_sensitivity':[dict(lean_deg=i,**arm_reach(v,s,p,rec['dining'],i)) for i in range(0,46,5)],'time_budget_only':timing})
(D/'bridge-results.json').write_text(json.dumps({'world_time_seconds':900,'calendar_rate':288/37,'physical_budget_s':115.625,'actual_action_time_measured':False,'rows':out},ensure_ascii=False,indent=2)+'\n')
print([(r['seat'],r['chair_translation']['status'],r['meal_arm_proxy']['status']) for r in out])
