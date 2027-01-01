import evaluate as E,json,numpy as np,math
from pathlib import Path
D=Path(__file__).parent; R=json.loads((D/'results.json').read_text()); X=E.X
out={'scope':'Fixed candidate collider primitive inputs for runtime adapter; no authoritative dimensions or visual asset approval','axis':'EX01 X-east Y-up Z-north; m','variants':[]};
for v in X['variants']:
 recs=[]
 for seat in v['seats']:
  p=X['profiles'][seat['hypothetical_profile_id']]; r=next(t['dining'] for t in R['assigned_trajectories'] if t['seat']==seat['seat_id']); pa=r['inferred_dimensions_m'];st=E.state(np.array(r['joints']['H']),np.array(r['joints']['A']),0,p,pa);o,b,_=E.frame(v,seat,0); primitives=[]
  for label,pts,rad in st['segments']:
   points=pts@b+o;primitives.append({'type':'sample_spheres','role':label,'centres_world_xyz_m':points.tolist(),'radii_m':rad.tolist()})
  for l,h in st['feet']:
   a=np.array([l,h])@b+o;primitives.append({'type':'foot_AABB','box_world_xyz_m':np.r_[a.min(0),a.max(0)].tolist()})
  recs.append({'seat_id':seat['seat_id'],'fixture_id':seat['entity_id'],'original_actor_id':seat['reference_actor'],'profile_id':p['id'],'joints_world_xyz_m':{k:(np.r_[j,0]@b+o).tolist() for k,j in r['joints'].items() if k!='com'},'primitives':primitives,'state':'SEATED_GEOMETRIC_CANDIDATE','actual_implementation_status':'NOT_VERIFIED'})
 out['variants'].append({'variant_id':v['variant_id'],'table_entity_id':v['table_entity_id'],'table_parts':v['table_parts'],'seat_geometry':[{k:s[k] for k in ('seat_id','entity_id','world_parts','footrest_box_XYZ_m')} for s in v['seats']],'seated_body_inputs':recs,'route_receipts':v['routes']})
(D/'proxy-asset-input.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print(len(out['variants']),sum(len(v['seated_body_inputs']) for v in out['variants']))
