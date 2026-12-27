"""W136 regression: exact support overlap for 17 old representative screens, 5 contrasts,
partial national precipitation tests for 5 new areas; no pretend thermal/subgroup pass."""
import numpy as np,csv,json,ast,hashlib
from pathlib import Path
P=Path('w136-hydro');R=1250.;S=P/'source';x=np.load(P/'regional-bucket-arrays.npz');active=x['indices'];mask=np.zeros(180000,dtype=bool);mask[active]=True;mask=mask.reshape(300,600)
lf=np.load('w134-hydro/source/seasonal-water.npz')['land_fraction']
lon=(np.arange(600)+.5)*.6-180; lat=np.degrees(np.arcsin(1-2*(np.arange(300)+.5)/300));X,Y=np.meshgrid(lon,lat)
def xyz(lo,la):
 lo,la=np.broadcast_arrays(np.radians(lo),np.radians(la));return np.stack([np.cos(la)*np.cos(lo),np.cos(la)*np.sin(lo),np.sin(la)],axis=-1)
Q=xyz(X,Y)
old=json.loads((S/'W109-L-review.json').read_text()); oldr={r['id']:r for r in old['new_regions']}
tree=ast.parse((S/'W109-build-global-climate.py').read_text())
targets=next(ast.literal_eval(t.value) for t in tree.body if isinstance(t,ast.Assign) and any(isinstance(k,ast.Name) and k.id=='targets' for k in t.targets))
rows=[]
for key,name,lo,la,rad,spec in targets:
 d=2*R*np.arcsin(np.clip(np.linalg.norm(Q-xyz(lo,la),axis=-1)/2,0,1));sel=(d<=rad)&(lf>=.5);overlap=int(np.count_nonzero(sel&mask));assert sel.sum()==oldr[key]['cells']
 rows.append(dict(region=key,name=name,count=int(sel.sum()),changed_support_overlap=overlap,old_L_pass=oldr[key]['passed'],conditional_offline_pass_if_no_overlap=oldr[key]['passed'] if overlap==0 else None,limits='only P/ET land offline support; new atmosphere indirect effects unknown'))
assert not any(q['changed_support_overlap'] for q in rows)
country=list(csv.DictReader(open(P/'country-seasonal-calibration.csv')))
qnew=[]
for id,ref in [('P143','OMN'),('P144','ARE'),('P145','KWT'),('P146','QAT'),('P147','PSX')]:
 for sc in sorted(set(x['scenario'] for x in country)):
  ss=[z for z in country if z['country_id']==id and z['scenario']==sc]
  p=np.array([float(z['land_P_m3']) for z in ss])
  # national P shares not held-out checkerboard gates or T/geometry.
  tests={}
  if ref=='ARE': tests={'winter_plus_spring_vs_warm_half_1.5':bool(p[0]+p[3]>=1.5*(p[1]+p[2])),'winter_gt_summer':bool(p[3]>p[1])}
  elif ref in ['KWT','QAT']:tests={'summer_minimum':bool(p[1]<=p.min()+1e-9),'winter_plus_spring_vs_warm_half_2':bool(p[0]+p[3]>=2*(p[1]+p[2])),'winter_ge_2summer':bool(p[3]>=2*p[1])}
  elif ref=='PSX':tests={'winter_ge_2summer':bool(p[3]>=2*p[1]),'winter_plus_spring_vs_warm_half_1.5':bool(p[0]+p[3]>=1.5*(p[1]+p[2]))}
  else: tests={}
  qnew.append(dict(country=id,reference=ref,scenario=sc,P_season_fraction=(p/p.sum()).tolist(),national_precip_partial_checks=tests,full_holdout_pass=None,unverified='OMN coast/inner + geometry + summer temperature, UAE thermal/relief, KWT/QAT temperature/dryness, PSX temperature, all heldout checkerboard & native temperature'))
sha=lambda path:hashlib.sha256(Path(path).read_bytes()).hexdigest()
(P/'regional-regression.json').write_text(json.dumps(dict(old17=rows,old5_contrasts=old['new_contrasts'],old17_zero_overlap=len(rows),contrasts_inherited_offline_only=5,new5_national_precip_only=qnew,new5_complete_pass=None,source_sha256={q.name:sha(q) for q in S.glob('*') if q.is_file()}),ensure_ascii=False,indent=2))
