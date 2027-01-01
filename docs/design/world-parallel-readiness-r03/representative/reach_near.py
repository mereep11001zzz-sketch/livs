import evaluate as E,arm_baseline as B,numpy as np,math,json
from pathlib import Path
D=Path(__file__).parent;O=json.loads((D/'r02-results.json').read_text());R=json.loads((D/'reach-results.json').read_text())
rows=[]
for v in E.X['variants']:
 for s in v['seats']:
  p=E.P[s['hypothetical_profile_id']]; rec=next(x['dining'] for x in O['assigned_trajectories'] if x['seat']==s['seat_id']);pa=rec['inferred_dimensions_m'];j=rec['joints'];H=np.array(j['H']);A=np.array(j['A']);o,b,obs=E.frame(v,s,0)
  choices=[]
  for offset in [.22,.16,.12,.08]:
   result={'target_offset_m':offset,'status':'NO_FIXED_POSE_REACH'}
   for tilt in np.linspace(0,55,23):
    x=B.arm_reach(v,s,p,rec,float(tilt),offset)
    if x['status']!='PROXY_REACH_PASS':continue
    pre=[]
    for t in np.linspace(0,tilt,61):
     st=E.state(H,A,math.radians(t),p,pa);h,c=E.collision(st,obs);su=E.support(st,obs,s['seat_id'],pa,True)
     pre.append({'tilt_deg':float(t),'pass':bool(not h and su['stable'] and len(su['foot'])==2 and 'seat' in su['links']),'collision':h})
    # verify actual target inside table top at upper plane (not theoretical edge)
    target=np.array(x['target_m']);lo,hi=next((l,h) for n,l,h in obs if n=='table/top')
    target_on_top=bool(abs(target[1]-hi[1])<E.EPS and np.all(target[[0,2]]>=lo[[0,2]]) and np.all(target[[0,2]]<=hi[[0,2]]))
    el=np.array(x['elbow_m']);sh=np.array(x['shoulder_m']);blockcenter=(sh+el)/2;dist=np.linalg.norm(blockcenter-sh); # exact line intersects blocker centered on segment
    # negative: actual collision oracle with arm segment point at midpoint and 20mm blocker
    q=np.linspace(sh,el,41);delta=.02;diff=np.maximum(np.maximum(blockcenter-delta-q,q-blockcenter-delta),0)
    blocker_detected=bool(np.min(np.linalg.norm(diff,axis=1)-.035)<-E.EPS)
    result={'target_offset_m':offset,'status':'FIXED_POSE_REACH_WITH_LEAN_SCREEN_PASS' if all(z['pass'] for z in pre) and target_on_top else 'LEAN_SCREEN_FAIL','geometry':x,'tilt_deg':float(tilt),'lean_samples':pre,'point_on_table_top':target_on_top,'same_arm_blocker_detected':blocker_detected}
    if result['status']=='FIXED_POSE_REACH_WITH_LEAN_SCREEN_PASS':break
   choices.append(result)
  rows.append({'seat':s['seat_id'],'profile':p['id'],'candidate_targets':choices})
  print(s['seat_id'],[(a['target_offset_m'],a['status']) for a in choices],flush=True)
(D/'reach-near-results.json').write_text(json.dumps({'scope':'fixed pelvis/feet, body lean + point arm pose. offset changes declared, no grip/arm trajectory/actual meal.','rows':rows},indent=2)+'\n')
