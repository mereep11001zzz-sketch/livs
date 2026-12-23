"""Necessary-condition audit: project old illustrative reference points into old 2D candidate masks.
No human reconstruction, fit, new bone coordinate, or anatomical acceptance.
"""
from pathlib import Path
import csv,json,hashlib
import numpy as np
P=Path(__file__).parent
FILES={'aligned-masks.npz':'16db43d3eced87928043f747b621454f079f553e',
'joint-centers.csv':'189041a48432d6f4ce25a2f0f9e1e694b1429a5c',
'summary.csv':'2d7546df9dadcb48f294634f83ecb09fb50e73a7',
'segmentation.json':'ab22c8c10133e52839c1f6e7dd46e7c241535910'}
for f,h in FILES.items():
 b=(P/'input'/f).read_bytes(); assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==h,(f,h)
N=np.load(P/'input/aligned-masks.npz',allow_pickle=False)
j=list(csv.DictReader(open(P/'input/joint-centers.csv',encoding='utf-8-sig')))
S=2; W=600; C=(W-1)/2
H={'M01':1800,'F01':1700}
AXES={'front-back':'x_mm','left-right':'y_mm'}
OFF=np.arange(-200,201,S)
views={'front-back':('front','back_mirrored_aligned'),'left-right':('left','right_mirrored_aligned')}
EXCL={'TOP','MAND','TIP_R','TIP_L','HEEL_R','HEEL_L','TOE_R','TOE_L','MTP_R','MTP_L'}
def zrow(z,height):return int(np.floor((height-z)/S+0.5))
def col(coord,off):return int(np.floor(C+(-coord+off)/S+0.5))
def signed(row,k):
 """Signed horizontal sample-center distance to nearest opposite occupancy along same row.
 Positive inside, negative outside. No claim of tissue thickness/closest 3D point.
 """
 if not 0<=k<len(row):return -float('inf')
 idx=np.flatnonzero(~row if row[k] else row)
 if not len(idx):return float('inf') if row[k] else -float('inf')
 return float((np.min(np.abs(idx-k))-.5)*S*(1 if row[k] else -1))
def eval_point(m,p,axis,offset,height):
 i=zrow(float(p['z_mm']),height); k=col(float(p[axis]),offset)
 return signed(m[i],k)
def score(a,b,points,axis,o,height):
 ds=np.array([[eval_point(a,p,axis,o,height),eval_point(b,p,axis,o,height)] for p in points])
 both=np.min(ds,axis=1)
 return int((both>0).sum()),float(np.maximum(-both,0).sum()),both,ds
def interval_str(vals):
 if not len(vals):return ''
 runs=np.split(vals,np.where(np.diff(vals)>S)[0]+1)
 return ';'.join(f'{r[0]}:{r[-1]}' for r in runs)
def dump(name,r):
 with (P/name).open('w',encoding='utf-8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(r[0].keys()));w.writeheader();w.writerows(r)
rows=[];case=[];sweep=[];exclusions=[];points_all=[];best_by={}
for person,height in H.items():
 pts=[p for p in j if p['individual']==person and p['landmark_id'] not in EXCL]
 assert len(pts)==28
 for p in j:
  if p['individual']==person and p['landmark_id'] in EXCL:
   exclusions.append(dict(individual=person,landmark_id=p['landmark_id'],z_mm=p['z_mm'],reason='crown/floor or surface endpoint; not included in joint/structural point test'))
 for pair,axis in AXES.items():
  a,b=[N[f'{person}_{pair}_{v}'] for v in ['A','B']]
  sc=[score(a,b,pts,axis,o,height) for o in OFF]
  idx=min(range(len(OFF)),key=lambda i:(-sc[i][0],sc[i][1],abs(OFF[i]),OFF[i]))
  best=int(OFF[idx]);best_by[(person,pair)]=best;si=sc[idx];s0=sc[len(OFF)//2]
  common=[int(o) for o,s in zip(OFF,sc) if s[0]==len(pts)]
  candidate=[int(o) for o,s in zip(OFF,sc) if s[0]==si[0]]
  assert len(candidate)>0
  case.append(dict(individual=person,projection_pair=pair,points=len(pts),original_center_supported=s0[0],best_single_global_offset_mm=best,best_supported=si[0],all_joint_common_offset_ranges_mm=interval_str(np.array(common)) or 'NONE',best_count_ranges_mm=interval_str(np.array(candidate)),sum_outside_at_best_mm=si[1],scope='old drawing mask; necessary only, not geometry'))
  for i,o in enumerate(OFF):
   sweep.append(dict(individual=person,pair=pair,global_offset_mm=o,points_supported_both=sc[i][0],sum_outside_mm=sc[i][1]))
  for i,p in enumerate(pts):
   vals=np.array([s[2][i] for s in sc]);valid=OFF[vals>0]
   label=p['landmark_id']
   mid=si[2][i]
   n20=OFF[(np.abs(OFF-best)<=20)&(vals>0)]
   n50=OFF[(np.abs(OFF-best)<=50)&(vals>0)]
   points_all.append(dict(individual=person,point_id=label,point_name=p['name_ja'],pair=pair,x_mm=p['x_mm'],y_mm=p['y_mm'],z_mm=p['z_mm'],old_reference_status=p['status'],best_offset_mm=best,supported_at_best=bool(mid>0),signed_min_clearance_at_best_mm=mid,feasible_offsets_mm=interval_str(valid) or 'NONE',support_in_best_plusminus20mm=f'{len(n20)}/{int((abs(OFF-best)<=20).sum())}',support_in_best_plusminus50mm=f'{len(n50)}/{int((abs(OFF-best)<=50).sum())}',decision='joint position UNDETERMINED; if outside investigate pose/camera/fitting/landmark definition'))
   for vi,v in enumerate(views[pair]):
    rows.append(dict(individual=person,point_id=label,point_name=p['name_ja'],view=v,x_mm=p['x_mm'],y_mm=p['y_mm'],z_mm=p['z_mm'],mask_row=zrow(float(p['z_mm']),height),col_at_original_center=col(float(p[axis]),0),clearance_original_mm=s0[3][i,vi],global_offset_mm=best,col_at_best=col(float(p[axis]),best),clearance_best_mm=si[3][i,vi],status='INSIDE_MASK_ONLY' if si[3][i,vi]>0 else 'OUTSIDE_CANDIDATE_MASK',not_anatomical_proof=True))
dump('pair-summary.csv',case);dump('offset-sweep.csv',sweep);dump('point-pair-constraints.csv',points_all);dump('projection-samples.csv',rows);dump('excluded-points.csv',exclusions)
joint_summary=[]
for person in H:
 a={r['point_id']:r for r in points_all if r['individual']==person and r['pair']=='front-back'}
 b={r['point_id']:r for r in points_all if r['individual']==person and r['pair']=='left-right'}
 joint_summary.append(dict(person=person,points=len(a),inside_all_four=sum(bool(a[p]['supported_at_best'] and b[p]['supported_at_best']) for p in a),outside_ids=[p for p in a if not(a[p]['supported_at_best'] and b[p]['supported_at_best'])],common_offset_both_axis_exists=all(r['all_joint_common_offset_ranges_mm']!='NONE' for r in case if r['individual']==person)))
# Mathematical ambiguity: solid rectangle and plus shape have exactly same silhouette support on both axes; mass/area differs.
full=np.ones((9,13),bool);plus=np.zeros_like(full);plus[:,6]=True;plus[4,:]=True
tests=[]
def ck(n,b):tests.append({'id':n,'pass':bool(b)})
ck('J01_input_digests',len(FILES)==4)
ck('J02_mask_grid',N['M01_front-back_A'].shape==(901,600) and N['F01_left-right_B'].shape==(851,600))
ck('J03_axis_sign',col(40,0)<col(-40,0) and zrow(1700,1800)==50)
ck('J04_signed_inside',signed(np.array([0,0,1,1,1,0],bool),3)==3)
ck('J05_signed_outside',signed(np.array([0,0,1,1,1,0],bool),0)==-3)
ck('J06_gap_not_filled',signed(np.array([0,1,1,0,1,1,0],bool),3)<0)
ck('J07_one_offset_per_pair',all(len({r['global_offset_mm'] for r in rows if r['individual']==c['individual'] and r['view'] in views[c['projection_pair']]})==1 for c in case))
ck('J08_exhaustive_grid',len(sweep)==4*201)
ck('J09_not_per_point_fit',all(c['best_supported']<=c['points'] for c in case))
ck('J10_four_samples_per_point',len(rows)==224 and len(points_all)==112)
ck('J11_exclusions',len(exclusions)==20 and all(r['point_id'] not in EXCL for r in rows))
ck('J12_ambiguous_cross_section',np.array_equal(full.any(axis=0),plus.any(axis=0)) and np.array_equal(full.any(axis=1),plus.any(axis=1)) and full.sum()!=plus.sum())
ck('J13_no_coordinate_replacement',all(r['old_reference_status']=='PROVISIONAL_NOT_MEASURED' for r in points_all))
ck('J14_status_never_anatomy',all(r['not_anatomical_proof'] for r in rows))
# source errors or empty mask must not slip through; finite outputs
ck('J15_finite',all(np.isfinite(r['clearance_best_mm']) and np.isfinite(r['clearance_original_mm']) for r in rows))
assert all(t['pass'] for t in tests),tests
# Conflict certificate for F01 front/back: both temporomandibular reference points
# must accept the SAME translation. Check vertical sensitivity without changing adopted coordinates.
fpts=[p for p in j if p['individual']=='F01' and p['landmark_id'] in ('TM_L','TM_R')]
aa,bb=[N[f'F01_front-back_{v}'] for v in ['A','B']]
jaw=[]
for dz in range(-10,11,2):
 vv={p['landmark_id']:[] for p in fpts}
 for p in fpts:
  q=dict(p);q['z_mm']=float(q['z_mm'])+dz
  for o in OFF:
   if min(eval_point(aa,q,'x_mm',o,H['F01']),eval_point(bb,q,'x_mm',o,H['F01']))>0:vv[p['landmark_id']].append(int(o))
 overlap=sorted(set(vv['TM_L']) & set(vv['TM_R']))
 jaw.append(dict(common_vertical_shift_mm=dz,right_feasible_mm=interval_str(np.array(vv['TM_R'])),left_feasible_mm=interval_str(np.array(vv['TM_L'])),shared_feasible_mm=interval_str(np.array(overlap)) or 'NONE',shared_count=len(overlap)))
dump('jaw-sensitivity.csv',jaw)
ck('J16_jaw_conflict_certificate',jaw[5]['shared_count']==0)
ck('J17_global_sensitivity_only',len(jaw)==11 and jaw[5]['common_vertical_shift_mm']==0)
assert all(t['pass'] for t in tests),tests
result={'scope':'necessary 2D mask intersection only; old 3D coordinate proxies; not human geometry or acceptance','tests':tests,'passed':sum(r['pass'] for r in tests),'total':len(tests),'pair_summary':case,'joint_summary':joint_summary,'jaw_sensitivity':jaw,'ambiguity_fixture':dict(full_area_pixels=int(full.sum()),plus_area_pixels=int(plus.sum()),same_two_axis_projections=True)}
(P/'audit-result.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
print(json.dumps(result,indent=2,ensure_ascii=False))
