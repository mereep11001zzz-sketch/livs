import csv,json,hashlib,subprocess,itertools,math
import numpy as np
from scipy.ndimage import label
from pathlib import Path
P=Path(__file__).resolve().parent;W=P.parent
base='13570f7789ed55360dfeb62757e8e902b6f1938a'
prev='cdf73059c0fbf1bc4726bc79205ace9c0397a695'
def load(f,commit,folder):
 p=W/f
 if not p.exists():p=W.parent/folder/f
 raw=p.read_bytes();path='docs/design/'+folder+'/'+f
 blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
 expected=subprocess.check_output(['git','-C',str(W/'livs-geo-cache'),'rev-parse',commit+':'+path],text=True).strip()
 assert blob==expected
 sources[f]={'commit':commit,'path':path,'blob':blob,'sha256':hashlib.sha256(raw).hexdigest()}
 return raw
sources={}
d=json.loads(load('w132-district/design-candidate.json',base,'world-reference-production-evidence-r01'))
profiles=list(csv.DictReader(load('w132-contact/profiles.csv',base,'world-reference-production-evidence-r01').decode().splitlines()))
old=list(csv.DictReader(load('w132-contact/dining-fit.csv',base,'world-reference-production-evidence-r01').decode().splitlines()))
life=json.loads(load('w131-life/fixture.json',prev,'world-district-country-conditions-r01'))
meals=list(csv.DictReader(load('w131-life/room-action-bridge.csv',prev,'world-district-country-conditions-r01').decode().splitlines()))
for p in profiles:
 for k in list(p)[1:]:p[k]=float(p[k])
# Child is a separate explicitly invented example, NOT percentile/actual Mio or scaled adult.
child=dict(id='C10-hypothetical',height=1.33,mass=32.,shoulder_width=.31,hip_width=.29,popliteal=.30,buttock_knee_length=.39,thigh_thickness=.10,shoulder_h=1.05,arm_reach=.42,hand_aperture=.05,foot_length=.20,foot_width=.08,carry_limit_kg=3,step_lift_limit_m=.12)
adults=profiles[:]
# seated shoulder above seat separately specified design envelopes (not sourced measurements)
shoulders=dict(zip([p['id'] for p in profiles]+[child['id']],[.58,.63,.51,.68,.59,.61,.44]))
# exact original ID preservation separate from profile assignments
def rect_center(a):return ((a[0]+a[2])/2,(a[1]+a[3])/2)
def overlap(a,b):return min(a[2],b[2])>max(a[0],b[0])+1e-7 and min(a[3],b[3])>max(a[1],b[1])+1e-7
def contains(a,b):return all(x>=y-1e-7 for x,y in zip(b[:2],a[:2])) and all(x<=y+1e-7 for x,y in zip(b[2:],a[2:]))
def expand(a,h):return [a[0]-h,a[1]-h,a[2]+h,a[3]+h]
def chairbox(s,wd,depth):
 a=s['seated'];cx,cz=rect_center(a)
 if s['orientation']=='east':return [a[2]-depth,cz-wd/2,a[2],cz+wd/2]
 if s['orientation']=='west':return [a[0],cz-wd/2,a[0]+depth,cz+wd/2]
 return [cx-wd/2,a[1],cx+wd/2,a[1]+depth]
def pull(s,b):
 dx,dz=s['pull_delta_XZ'];p=[b[0]+dx,b[1]+dz,b[2]+dx,b[3]+dz]
 return p,[min(b[0],p[0]),min(b[1],p[1]),max(b[2],p[2]),max(b[3],p[3])]
def knee(p,s,b,depth_ref=.45):
 cx,cz=rect_center(b);w=(p['hip_width']+.05)/2
 depth=max(0,p['buttock_knee_length']-depth_ref)
 if s['orientation']=='east':return [b[2],cz-w,b[2]+depth,cz+w]
 if s['orientation']=='west':return [b[0]-depth,cz-w,b[0],cz+w]
 return [cx-w,b[1]-depth,cx+w,b[1]]
def origfit(pp,q):
 rs=[];knees=[]
 for p,s in zip(pp,q['chairs']):
  if p['hip_width']+.05>.52:rs.append('width')
  if p['mass']>120:rs.append('load')
  if abs(.45-(p['popliteal']+.015))>.05:rs.append('height')
  if .45+p['thigh_thickness']+.02>.71:rs.append('thigh')
  knees.append(knee(p,s,s['seated']))
 if any(overlap(x,y) for x,y in itertools.combinations(knees,2)):rs.append('knees')
 return not rs
# fixed A/B chair empty footprint; adaptive width only if necessary; depth chosen to allow 30mm leg reserve.
# Seat and footrest adjust on 10mm levels; common table height adjustable, no discrete per-place table planes.
def choices(p,mode):
 if mode=='fixed':return [dict(width=.52,depth=.55,seat=.45,footrest=0.,capacity=120)]
 w=.68 if p['hip_width']+.05>.52 else .52
 dep=max(d for d in [.35,.42,.49,.55] if d<=p['buttock_knee_length']-.03+1e-8)
 return [dict(width=w,depth=dep,seat=h,footrest=max(0,round(h-(p['popliteal']+.015),2)),capacity=160)
      for h in np.arange(.35,.621,.01).round(2).tolist() if 0<=h-(p['popliteal']+.015)+.05 and h-(p['popliteal']+.015)<=.30]
def test(p,s,c,th):
 notes=[];b=chairbox(s,c['width'],c['depth']);pbox,sweep=pull(s,b)
 for ok,key in [(p['hip_width']+.05<=c['width']+1e-8,'width'),(p['mass']<=c['capacity'],'load'),
  (abs(c['seat']-c['footrest']-(p['popliteal']+.015))<=.05,'foot_support'),
  (p['buttock_knee_length']-c['depth']>=.03-1e-8,'seat_depth'),
  (c['seat']+p['thigh_thickness']+.02<=th-.04+1e-8,'thigh')]:
  if not ok:notes.append(key)
 # meal target 0.22m inward table edge, shoulder approximated at back half of seat (0.28m)
 dist=math.hypot(c['depth']*.5+.22,th-(c['seat']+shoulders[p['id']]))
 if dist>p['arm_reach']+1e-8:notes.append('reach')
 return dict(**c,table_height=th,reach_m=dist,fixture_bbox=b,pulled=pbox,sweep=sweep,knee=knee(p,s,b,c['depth']),pass_individual=not notes,reasons=notes)
# plan geometry: no moving walls/table/kitchen, check table legs for knee conflicts; 3 chair sweep + seat box
def plan(q,ccc):
 table=q['table_bbox'];x1,z1,x2,z2=table
 legs=[[x,z,x+.06,z+.06] for x in [x1+.10,x2-.16] for z in [z1+.10,z2-.16]]
 if not all(contains(q['room_bbox'],a['sweep']) and not overlap(a['sweep'],q['kitchen_bbox']) and not overlap(a['sweep'],table) for a in ccc):return False,'sweep'
 if any(overlap(a['sweep'],b['sweep']) for a,b in itertools.combinations(ccc,2)):return False,'sweeps_overlap'
 if any(overlap(a['knee'],b['knee']) for a,b in itertools.combinations(ccc,2)):return False,'knee_overlap'
 if any(overlap(a['knee'],leg) for a in ccc for leg in legs):return False,'leg_overlap'
 return True,''
# repeated plan identical footprint cache; independent approach + exit static same path.
cache={}
def route(q,c,p):
 # 25 mm grid; square standing envelope shoulder + 60mm clothing + 20mm total clearance
 width=round(p['shoulder_width']+.08,3);half=width/2
 if width>.90:return False
 key=(q['tag'],tuple(tuple(a['pulled']) for a in c),width)
 if key in cache:return cache[key]
 r=q['room_bbox']; xs=np.arange(r[0]+half,r[2]-half+1e-8,.025);zs=np.arange(r[1]+half,r[3]-half+1e-8,.025)
 X,Z=np.meshgrid(xs,zs);free=np.ones(X.shape,bool)
 for b in [q['table_bbox'],q['kitchen_bbox']]+[a['pulled'] for a in c]:
  x,z,x2,z2=expand(b,half)
  free &= ~((X>x+1e-8)&(X<x2-1e-8)&(Z>z+1e-8)&(Z<z2-1e-8))
 # door center projected into room along inward direction; nearest grid cell with clearance
 sx,sz=q['door_center'];sx=min(max(sx,xs[0]),xs[-1]);sz=min(max(sz,zs[0]),zs[-1])
 iy=int(np.argmin(abs(zs-sz)));ix=int(np.argmin(abs(xs-sx)))
 l,_=label(free);v=l[iy,ix]
 # each chair approached from designated side, targets outside chair by half radius+1 cell
 goals=[]
 for s,a in zip(q['chairs'],c):
  b=a['pulled'];cx,cz=rect_center(b)
  gx,gz=(cx,b[1]-half-.025) if s['approach_side']=='south' else (b[2]+half+.025,cz)
  gi=int(np.argmin(abs(zs-gz)));gj=int(np.argmin(abs(xs-gx)))
  goals.append(gx>=xs[0]-.025 and gx<=xs[-1]+.025 and gz>=zs[0]-.025 and gz<=zs[-1]+.025 and v>0 and l[gi,gj]==v)
 cache[key]=goals
 return goals
def assess(pp,q,mode):
 # find shared table height; seat choice individually ranked by clearance/footrest, no per-occupant table
 heights=[.75] if mode=='fixed' else np.arange(.70,.851,.01).round(2).tolist()
 why=set()
 for h in heights:
  sets=[]
  for p,s in zip(pp,q['chairs']):
   cs=[test(p,s,c,h) for c in choices(p,mode)]
   good=[x for x in cs if x['pass_individual']]
   if not good:why.update(r for x in cs for r in x['reasons']);break
   sets.append(sorted(good,key=lambda x:(x['footrest'],abs(x['seat']-(p['popliteal']+.015)))))
  if len(sets)<3:continue
  c=[a[0] for a in sets]
  ok,reason=plan(q,c)
  if not ok:why.add(reason);continue
  if not all(route(q,c,p)[i] for i,p in enumerate(pp)):why.add('approach_exit_grid');continue
  return True,c,''
 return False,[], ';'.join(sorted(why))
rows=[];family=[]
for q in d['dining_candidates']:
 for pp in itertools.product(profiles,repeat=3):
  match=[x for x in old if x['layout']==q['tag'] and [x['west_profile'],x['east_profile'],x['north_profile']]==[p['id'] for p in pp]][0]
  assert origfit(pp,q)==(match['conditional_fit']=='True')
  for mode in ['fixed','adaptive']:
   ok,c,why=assess(pp,q,mode)
   rows.append(dict(layout=q['tag'],mode=mode,west=pp[0]['id'],east=pp[1]['id'],north=pp[2]['id'],old_fit=origfit(pp,q),fit=ok,reasons=why,table_height=c[0]['table_height'] if ok else ''))
 for mode in ['fixed','adaptive']:
  for label_pp,pp in [('adult_A/adult_B/child_example',[profiles[0],profiles[1],child])]:
   ok,c,why=assess(pp,q,mode)
   family.append(dict(layout=q['tag'],mode=mode,profile_ids=[p['id'] for p in pp],seat_ids=[s['seat_id'] for s in q['chairs']],fit=ok,settings=c,reasons=why))
with open(P/'adult-triplets.csv','w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
summary=[]
for q in d['dining_candidates']:
 for mode in ['fixed','adaptive']:
  rr=[r for r in rows if r['layout']==q['tag'] and r['mode']==mode]
  summary.append(dict(layout=q['tag'],mode=mode,n=len(rr),old_fit=sum(r['old_fit'] for r in rr),fit=sum(r['fit'] for r in rr)))
# fictional family breakfast only ID and time join; never claim the profile is measured or assigned to the actual child
family_source=[r for r in meals if r['scenario']=='normal' and r['action']=='meal' and r['start_min']=='390']
assert len(family_source)==3
assert len({r['actor_id'] for r in family_source})==3
result={'scope':'design_only_no_actual_body_or_game','base':base,'sources':sources,'summary':summary,'family':family,'breakfast_source':[dict(actor_id=r['actor_id'],start_min=r['start_min'],end_min=r['end_min'],status=r['status']) for r in family_source],'child_profile':child,'seated_shoulder_relative_height_m':shoulders,'limits':['footrest only a height reservation; no 3D model or structural strength','route uses standing square envelope, empty pulled seats, no concurrent occupancy or motion','knee boxes are W132 conservative approximation; no actual anatomy, seated pose, contact or child measurement','seat height adjustment and common table mechanism unverified','meal reach only single target sphere; no joint limits or support proof','real food consumption event remains separate, no actual seat assignment','no runtime adoption']}
assert all(x['old_fit']==27 for x in summary),summary
assert all(x['fit']<=216 for x in summary)
assert all(len(set(x['seat_ids']))==3 for x in family)
assert not any(x['fit'] for x in family if x['mode']=='fixed')
assert not any(r['fit'] for r in rows if r['mode']=='fixed' and 'Hwide' in [r['west'],r['east'],r['north']])
assert not route(d['dining_candidates'][0],[test(profiles[0],s,choices(profiles[0],'fixed')[0],.75) for s in d['dining_candidates'][0]['chairs']],dict(shoulder_width=.9))
matrix=[]
for x in family:
 if not x['fit']:continue
 q=next(q for q in d['dining_candidates'] if q['tag']==x['layout'])
 for p in profiles+[child]:
  for s,c in zip(q['chairs'],x['settings']):
   cc=test(p,s,{k:c[k] for k in ('width','depth','seat','footrest','capacity')},c['table_height'])
   matrix.append(dict(layout=q['tag'],seat_id=s['seat_id'],profile_id=p['id'],individual_fit=cc['pass_individual'],reasons=';'.join(cc['reasons']),reach_m=cc['reach_m'],**{k:c[k] for k in ('width','depth','seat','footrest','capacity','table_height')}))
with open(P/'family-seat-matrix.csv','w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=matrix[0].keys());w.writeheader();w.writerows(matrix)
result['individual_matrix_rows']=len(matrix)
result['checks']=['432 exact W132 original comparisons','all four sweep groups 216 cases each','distinct three seat IDs and 3 breakfast source actor IDs','fixed family negative','fixed wide negative','door width negative','all old match 27 each','no actual-body verdict']
(P/'results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(summary,[(x['layout'],x['mode'],x['fit'],x['reasons']) for x in family])
