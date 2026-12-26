import json,csv,hashlib,itertools,math
from pathlib import Path
P=Path(__file__).parent; D=P.parent/'w132-district/design-candidate.json'
raw=D.read_bytes(); d=json.loads(raw)
pr=list(csv.DictReader(open(P/'profiles.csv')))
for p in pr:
 for k in list(p)[1:]:p[k]=float(p[k])
table=d['fixture_types']['FX16']; assert table['size_WHD_m']==[1.4,.75,.8]
assert d['garden_ramp']['rise_m']==.4 and d['garden_ramp']['nominal_run_m']==10
def overlap(a,b):return min(a[2],b[2])>max(a[0],b[0])+1e-7 and min(a[3],b[3])>max(a[1],b[1])+1e-7
def knee_rect(p,ch):
 a=ch['seated']; cx=(a[0]+a[2])/2;cz=(a[1]+a[3])/2
 w=(p['hip_width']+.05)/2;depth=max(0,p['buttock_knee_length']-.45)
 if ch['orientation']=='east':return [a[2],cz-w,a[2]+depth,cz+w]
 if ch['orientation']=='west':return [a[0]-depth,cz-w,a[0],cz+w]
 if ch['orientation']=='south':return [cx-w,a[1]-depth,cx+w,a[1]]
 raise ValueError(ch)
rows=[]
for design in d['dining_candidates']:
 seats=design['chairs']; assert len(seats)==3
 for people in itertools.product(pr,repeat=3):
  # distinct slots, body profiles may repeat; this is a parameter sweep, not actual three people
  reasons=[]; kneeboxes=[]
  for p,s in zip(people,seats):
   if p['hip_width']+.05>.52:reasons.append('seat_width')
   if p['mass']>120:reasons.append('nominal_mass')
   if abs(.45-(p['popliteal']+.015))>.05:reasons.append('seat_height')
   if .45+p['thigh_thickness']+.02>.71:reasons.append('table_underside')
   kneeboxes.append(knee_rect(p,s))
  if any(overlap(a,b) for a,b in itertools.combinations(kneeboxes,2)):reasons.append('knee_box_overlap')
  rows.append({'layout':design['tag'],'west_profile':people[0]['id'],'east_profile':people[1]['id'],'north_profile':people[2]['id'],'conditional_fit':not reasons,'reasons':';'.join(sorted(set(reasons)))})
with open(P/'dining-fit.csv','w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
counts={k:{'cases':sum(x['layout']==k for x in rows),'conditional_fit':sum(x['layout']==k and x['conditional_fit'] for x in rows)} for k in sorted({x['layout'] for x in rows})}
checks={'same_chair_spec':all(x['fixture_type_id']=='FX02' and x['seat_height_m']==.45 for q in d['dining_candidates'] for x in q['chairs']),
 'fit_small_set':all(x['conditional_fit'] for x in rows if x['west_profile']==x['east_profile']==x['north_profile']=='P1700'),
 'reject_wide':all(not x['conditional_fit'] for x in rows if 'Hwide' in [x['west_profile'],x['east_profile'],x['north_profile']]),
 'no_actual_pose':all(not x['simultaneous_seat_pose_verified'] for y in d['dining_candidates'] for x in y['path_cases'])}
assert all(checks.values()),checks
o={'status':'design_only','district_sha256':hashlib.sha256(raw).hexdigest(),'counts':counts,'checks':checks,'note':'Knee boxes only, not seated posture or actual physical interaction. no real individual ID assignment.'}
(P/'dining-integration.json').write_text(json.dumps(o,indent=2)+'\n')
print(o)
