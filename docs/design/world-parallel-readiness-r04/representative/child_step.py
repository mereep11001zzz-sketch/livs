import evaluate as E,numpy as np,math,json
from pathlib import Path
D=Path(__file__).parent;R=json.loads((D/'r03-motion-results.json').read_text())
rows=[]
for v in E.X['variants']:
 for s in v['seats']:
  if s['settings']['footrest']==0:continue
  q=next(z['shift25_footrest_counterfactual'] for z in R['rows'] if z['seat']==s['seat_id'])
  p=E.P[s['hypothetical_profile_id']];pa=E.params(p);A=np.array(q['samples'][-1]['joints']['A']);H=np.array(q['samples'][-1]['joints']['H'])
  n,l,h=next(z for z in E.frame(v,s,.35)[2] if z[0]=='footrest');l=l-[.25,0,0];h=h-[.25,0,0]
  # Existing foot centers lateral ± lat. For a single supporting foot its actual box defines support.
  zmin=pa['lat']-pa['foot_w']/2; zmax=pa['lat']+pa['foot_w']/2
  shift_min=zmin
  # If ONLY proxy torso shoulder center moves laterally, COM moves .58*(shoulder displacement)/2.
  shoulder=shift_min/(.58/2)
  # End goal forward enough for heel clear of platform; lower ankle by platform height.
  A2=np.array([h[0]+.25*pa['foot_l'],pa['ankle']])
  dist=np.linalg.norm(A2-H);reachable=E.kneeIK(H,A2,pa['l1'],pa['l2']) is not None
  rows.append(dict(seat=s['seat_id'],profile=p['id'],r03_standing_H=H.tolist(),r03_ankle=A.tolist(),platform_lo=l.tolist(),platform_hi=h.tolist(),drop_m=float(h[1]),forward_ankle_target=A2.tolist(),forward_shift_m=float(A2[0]-A[0]),fixed_hip_target_leg_distance_m=float(dist),leg_max_m=pa['l1']+pa['l2'],fixed_hip_target_IK=reachable,single_support_z_interval_m=[zmin,zmax],proxy_COM_z_m=0,single_foot_statically_supported=False,min_lateral_COM_shift_m=shift_min,torso_only_hypothetical_shoulder_shift_m=shoulder,torso_only_hypothetical_lean_deg=math.degrees(math.asin(shoulder/pa['torso'])) if shoulder<=pa['torso'] else None,actual_step_off=False,status='NEEDS_ASYMMETRIC_BODY_AND_DYNAMIC_SUPPORT'))
(D/'child-step-results.json').write_text(json.dumps({'scope':'Necessary geometric bounds on single support after R03 shifted platform rise; not a gait/step-off solution','rows':rows},indent=2)+'\n')
print([(r['seat'],r['forward_shift_m'],r['fixed_hip_target_IK'],r['min_lateral_COM_shift_m']) for r in rows])
