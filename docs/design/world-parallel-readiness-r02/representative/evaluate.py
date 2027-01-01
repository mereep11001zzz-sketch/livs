import json,csv,math,hashlib,pathlib,itertools
import numpy as np
D=pathlib.Path(__file__).parent
X=json.loads((D/'r01-input.json').read_text()); P=X['profiles']
SH=dict(zip(['P1700','P1800','H1500','H1950','Hwide','Hshortreach','C10-hypothetical'],[.58,.63,.51,.68,.59,.61,.44])) # exactly W133
EPS=.003

def source_verify():
 root=D.parents[1]/'parallel-r01'; manifest=json.loads((D/'r01-publication-hash-subset.json').read_text()); names={'r01-input.json':'candidate-input.json','w132-profiles.csv':'source/w132-profiles.csv','w133-build.py':'source/w133-build.py','r01-source-hashes.json':'source-hashes.json'}
 ev={}
 for dest,src in names.items():
  r=next(a for a in manifest['files'] if a['path']=='representative/'+src); h=hashlib.sha256((D/dest).read_bytes()).hexdigest(); assert h==r['sha256']; original=root/'readback/restored/representative'/src;
  if original.exists():assert h==hashlib.sha256(original.read_bytes()).hexdigest()
  ev[dest]={'sha256':h,'r01_fixed_file':r['path'],'r01_manifest_source':manifest['source']}
 return ev

def frame(v,s,pull):
 # x forward from seat rear, y vertical, z lateral; original world transforms retained.
 u={'east':np.array([1,0,0]),'west':np.array([-1,0,0]),'south':np.array([0,0,-1])}[s['orientation']]; w=np.array([-u[2],0,u[0]])
 b=np.array(next(i['world_box_XYZ_m'] for i in s['world_parts'] if i['part_id']=='seat')).reshape(2,3); origin=b.mean(0)-u*s['settings']['depth']/2;origin[1]=0; origin-=u*pull
 basis=np.vstack([u,[0,1,0],w]); obst=[]
 for obj,parts in [(s['seat_id'],s['world_parts']),('table',v['table_parts'])]+[(t['seat_id'],t['world_parts']) for t in v['seats'] if t!=s]:
  for part in parts:
   b=np.array(part['world_box_XYZ_m']).reshape(2,3); b=b-u*pull if obj==s['seat_id'] else b
   q=(b-origin)@basis.T; obst.append((obj+'/'+part['part_id'],np.min(q,axis=0),np.max(q,axis=0)))
 if s['footrest_box_XYZ_m']:
  q=(np.array(s['footrest_box_XYZ_m']).reshape(2,3)-origin)@basis.T; obst.append(('footrest',q.min(0),q.max(0)))
 return origin,basis,obst

def params(p):
 r=p['thigh_thickness']/2; ankle=.04 # candidate fixed proxy offset, not anatomy
 return dict(r=r,ankle=ankle,l1=p['buttock_knee_length']-2*r, l2=p['popliteal']+r-ankle,torso=SH[p['id']]-r,lower=min(r*.70,p['foot_width']/2),torso_r=min(r,.09),foot_l=p['foot_length'],foot_w=p['foot_width'],lat=p['hip_width']/4)

def kneeIK(H,A,l1,l2):
 delta=A-H; d=np.linalg.norm(delta)
 if d>l1+l2+1e-9 or d<abs(l1-l2)+1e-9 or d<1e-7:return None
 e=delta/d; a=(l1*l1-l2*l2+d*d)/(2*d); h=math.sqrt(max(0,l1*l1-a*a)); K=H+a*e+h*np.array([-e[1],e[0]])
 return K

def seg(A,B,z,r,end_ratio=1):
 steps=max(2,math.ceil(np.linalg.norm(B-A)/.015)); q=np.linspace(A,B,steps+1); return np.column_stack([q,np.full(len(q),z)]),np.linspace(r,r*end_ratio,len(q))

def state(H,A,tilt,p,pa):
 K=kneeIK(H,A,pa['l1'],pa['l2']);
 if K is None:return None
 Q=H+pa['torso']*np.array([math.sin(tilt),math.cos(tilt)]); # shoulder center; upper geometry deliberately limited, not head/arms
 legs=[('thigh',*seg(H,K,z,pa['r'],pa.get('taper',1))) for z in [-pa['lat'],pa['lat']]]+[('shin',*seg(K,A,z,pa['lower'])) for z in [-pa['lat'],pa['lat']]]
 torso=[('torso',*seg(H,Q,z,pa['torso_r'])) for z in np.linspace(-p['shoulder_width']/2+pa['torso_r'],p['shoulder_width']/2-pa['torso_r'],5)]
 # foot box with exact declared length/width; candidate ankle offset 25% from heel.
 feet=[(np.array([A[0]-.25*pa['foot_l'],A[1]-pa['ankle'],z-pa['foot_w']/2]),np.array([A[0]+.75*pa['foot_l'],A[1]+.01,z+pa['foot_w']/2])) for z in [-pa['lat'],pa['lat']]]
 # arbitrary proxy mass weights for static screening ONLY, not an anatomical mass claim
 com=.58*(H+Q)/2+.25*(H+K)/2+.13*(K+A)/2+.04*A
 return dict(H=H,A=A,K=K,Q=Q,segments=legs+torso,feet=feet,com=com,tilt=tilt)

def collision(st,obs):
 hits=[]; closest=1e9
 for name,lo,hi in obs:
  for label,points,r in st['segments']:
   diff=np.maximum(np.maximum(lo-points,points-hi),0); clearance=float(np.min(np.linalg.norm(diff,axis=1)-r))
   closest=min(closest,clearance)
   if clearance< -EPS:hits.append(f'{label}:{name}')
  for lo2,hi2 in st['feet']:
   overlap=float(np.min(np.minimum(hi,hi2)-np.maximum(lo,lo2)))
   if overlap>EPS:hits.append('foot:'+name)
 return sorted(set(hits)),closest

def support(st,obs,seat_id,pa,allow_seat):
 foot=[]
 for lo,hi in st['feet']:
  if abs(lo[1])<EPS:foot.append('floor')
  else:
   n=next((name for name,l,h in obs if name=='footrest' and abs(lo[1]-h[1])<EPS and np.all(lo[[0,2]]>=l[[0,2]]-EPS) and np.all(hi[[0,2]]<=h[[0,2]]+EPS)),None)
   if n:foot.append(n)
 links=[]; interval=[]
 if len(foot)==2:interval.extend([st['feet'][0][0][0],st['feet'][0][1][0]]);links.append('feet')
 if allow_seat:
  l,h=next((l,h) for n,l,h in obs if n==seat_id+'/seat'); H=st['H']; r=pa['r'];
  if abs(H[1]-r-h[1])<EPS and H[0]-r>=l[0]-EPS and H[0]+r<=h[0]+EPS:
   interval.extend([H[0]-r,H[0]+r]);links.append('seat')
 margin=None if not interval else float(min(st['com'][0]-min(interval),max(interval)-st['com'][0]))
 return dict(foot=foot,links=links,margin_m=margin,stable=bool(margin is not None and margin>=-EPS))

def chosen_pose(v,s,p,pull,force_floor=False,taper=1):
 o,b,obs=frame(v,s,pull); pa=params(p); pa['taper']=taper; dep=s['settings']['depth']; seat=s['settings']['seat']; best=None
 # Use interval and actual footprint; inferred joints are never source measurements.
 for u in np.linspace(pa['r']+.02,max(pa['r']+.02,dep*.45),5):
  H=np.array([u,seat+pa['r']]); sh=0 if force_floor else s['settings']['footrest'];
  positions=list(np.linspace(dep-.04,dep+.25,16));
  for n,l,h in obs:
   if n=='footrest':positions.append(float((l[0]+h[0])/2-pa['foot_l']/4))
  for a in positions:
   st=state(H,np.array([a,sh+pa['ankle']]),0,p,pa)
   if st is None:continue
   hits,cl=collision(st,obs); su=support(st,obs,s['seat_id'],pa,True); width=s['settings']['width']-(p['hip_width']+.05)
   bad=len(hits)+int(not su['stable'])+int(len(su['foot'])!=2)+int(width<0)+int('seat' not in su['links']);score=(bad,-cl,-(su['margin_m'] if su['margin_m'] is not None else -1))
   record=(score,st,hits,cl,su,width,obs,pa,o,b)
   if best is None or score<best[0]:best=record
 return best

def public(rec):
 if rec is None:return {'status':'IK_NO_FEASIBLE_CANDIDATE'}
 score,st,hits,cl,su,width,obs,pa,o,b=rec
 return dict(status='PROXY_GEOMETRY_PASS' if score[0]==0 else 'PROXY_GEOMETRY_FAIL',joints={k:st[k].tolist() for k in ('H','K','A','Q','com')},collision=hits,min_clearance_m=cl,support=su,width_remaining_m=width,origin_world_xyz=o.tolist(),basis_local_to_world=b.tolist(),inferred_dimensions_m=pa)

def transfer(v,s,p,rec,pull):
 if rec is None:return {'status':'NO_STATE'}
 _,st,_,_,_,_,obs,pa,_,_=rec; A=st['A']; H=st['H']; standing=np.array([A[0], A[1]+pa['l1']+pa['l2']-.015]); rows=[]
 # Search for lean of the torso at each sample (static geometry criterion, not inverse dynamics).
 for t in np.linspace(0,1,41):
  h=H*(1-t)+standing*t; candidates=[]
  for tilt in np.linspace(0,math.radians(55),12):
   q=state(h,A,tilt,p,pa)
   if q is None:continue
   hits,cl=collision(q,obs);su=support(q,obs,s['seat_id'],pa,t==0);score=(len(hits)+int(not su['stable'])+int(len(su['foot'])!=2),abs(tilt),-(su['margin_m'] or 0)); candidates.append((score,q,hits,su,cl))
  if not candidates:rows.append(dict(fraction=float(t),status='IK_FAIL'));continue
  score,q,hits,su,cl=min(candidates,key=lambda a:a[0]);rows.append(dict(fraction=float(t),status='PASS' if score[0]==0 else 'FAIL',joints={k:q[k].tolist() for k in ('H','K','A','Q','com')},tilt_deg=math.degrees(q['tilt']),collision=hits,support=su,min_clearance_m=cl))
 # reversible sample path candidate only, no dynamic momentum, pose reset or teleport.
 invalid=[i for i,r in enumerate(rows) if r['status']!='PASS']; checkpoints=[]
 for i in [0,10,20,30,40]:
  checkpoints.append({'fraction':rows[i]['fraction'],'hold_proxy_valid':rows[i]['status']=='PASS','return_to_seated_proxy_valid':all(r['status']=='PASS' for r in rows[:i+1]),'continue_to_standing_proxy_valid':all(r['status']=='PASS' for r in rows[i:])})
 return {'status':'SAMPLED_PROXY_PASS' if not invalid else 'SAMPLED_PROXY_FAIL','invalid_sample_count':len(invalid),'first_invalid_fraction':None if not invalid else rows[invalid[0]]['fraction'],'samples':rows,'interruption_checkpoints':checkpoints,'limits':'independent tilt search; no smoothness/velocity/dynamics/strength certification'}

def main(taper=.65, output='results.json'):
 src=source_verify();
 for row in csv.DictReader((D/'w132-profiles.csv').open()):
  assert all(P[row['id']][k] == (v if k=='id' else float(v)) for k,v in row.items())
 rows=[]; tests=[]; trajectories=[]
 for v,s in [(v,s) for v in X['variants'] for s in v['seats']]:
  for p in P.values():
   rec=chosen_pose(v,s,p,0,taper=taper); result=public(rec); rows.append(dict(variant=v['variant_id'],seat=s['seat_id'],profile=p['id'],assigned=p['id']==s['hypothetical_profile_id'],**result))
  p=P[s['hypothetical_profile_id']]; rec=chosen_pose(v,s,p,.35,taper=taper); assigned=chosen_pose(v,s,p,0,taper=taper);tr=transfer(v,s,p,rec,.35); trajectories.append(dict(variant=v['variant_id'],seat=s['seat_id'],profile=p['id'],pulled=public(rec),dining=public(assigned),transfer_pulled=tr))
  # Matched counterfactuals applied to identical state, not a separate optimized pose.
  if assigned is not None:
   _,st,_,_,su,width,obs,pa,_,_=assigned
   for kind,obs2,st2 in [('blocker',obs+[('inserted_blocker',np.array([st['K'][0]-.025,st['K'][1]-.025,-pa['lat']-.025]),np.array([st['K'][0]+.025,st['K'][1]+.025,-pa['lat']+.025]))],st),('removed_footrest',[r for r in obs if r[0]!='footrest'],st),('seat_height_mismatch',[(n,l+np.array([0,.07,0]),h+np.array([0,.07,0])) if n==s['seat_id']+'/seat' else (n,l,h) for n,l,h in obs],st)]:
    hits,_=collision(st2,obs2);su2=support(st2,obs2,s['seat_id'],pa,True);tests.append(dict(seat=s['seat_id'],profile=p['id'],test=kind,baseline_support=su,new_support=su2,detected=(('inserted_blocker' in ' '.join(hits)) if kind=='blocker' else ('seat' not in su2['links'] if kind=='seat_height_mismatch' else len(su2['foot'])<len(su['foot']))),collision=hits))
 for t in tests:
  t['expected_detected']=t['test']!='removed_footrest' or t['profile']=='C10-hypothetical';t['matched_control_pass']=t['detected']==t['expected_detected']
 out=dict(scope='Proxy candidate only / no actual physiology, structural strength, visual, runtime or dynamic acceptance',source_evidence=src,assumptions={'joint_radius':f'thigh_thickness / 2 proximal; candidate distal radius factor {taper}; anatomical taper NOT measured', 'ankle_height_m':.04,'width_reserve_m':.05,'fixed_leg_mass_weights':[.58,.25,.13,.04],'seat_contact_tolerance_m':EPS,'segment_sampling_m':.015,'sit_stand_samples':41},static_rows=rows,assigned_trajectories=trajectories,matched_controls=tests)
 (D/output).write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
 print('static',sum(r['status']=='PROXY_GEOMETRY_PASS' for r in rows),len(rows));print('assigned',[(r['seat'],r['profile'],r['status'],r.get('collision'),r.get('support')) for r in rows if r['assigned']]);print('pulled',[(r['seat'],r['pulled']['status'],r['transfer_pulled']['status'],r['transfer_pulled'].get('invalid_sample_count')) for r in trajectories]);print('controls',sum(r['detected'] for r in tests),len(tests))
if __name__=='__main__':
 import sys
 main(float(sys.argv[1]) if len(sys.argv)>1 else .65,sys.argv[2] if len(sys.argv)>2 else 'results.json')
