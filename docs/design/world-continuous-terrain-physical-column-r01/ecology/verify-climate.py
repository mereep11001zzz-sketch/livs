#!/usr/bin/env python3
"""WORLD113 independent W110 frozen 17+5 and 30 screen readback; D height metadata only, fixed cell lists."""
import argparse,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('--frozen',type=Path,required=True);p.add_argument('--broad-source',type=Path,required=True);p.add_argument('--baseline',type=Path,required=True);p.add_argument('--D-height',type=Path);p.add_argument('--F-height',type=Path);p.add_argument('--D-patch',type=Path);p.add_argument('--L-source',type=Path);p.add_argument('--out',type=Path,required=True);p.add_argument('cases',nargs='+',help='name:L-or-D:path/to/climate-directory');a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
def sha(f):return hashlib.sha256(Path(f).read_bytes()).hexdigest()
def digest(x):return hashlib.sha256(np.ascontiguousarray(x).tobytes()).hexdigest()
gf=a.frozen/'groups.json';cf=a.frozen/'criteria.json';ef=a.frozen/'evaluate.py'
assert sha(gf)=='065ba9076d0c98f9101b6787ce8d17e4db403837fdbe068685c28a5e6e9146d5'
assert sha(cf)=='21677723e1ca837b272f2e0d999e97cf17a6b09165890edc43daec869015fe84'
G=json.loads(gf.read_text())
B=np.load(a.baseline/'climate-candidate.npz');L=B['land_fraction'];H,W=L.shape;assert (H,W)==(300,600)
anchors=json.loads((a.broad_source/'calibration-review.json').read_text())['candidate']
prior={v['id']:v for v in json.loads((a.broad_source/'balanced-review.json').read_text())['regions']}
assert len(anchors)==len(prior)==17
Y,X=np.meshgrid(np.degrees(np.arcsin(1-2*(np.arange(H)+.5)/H)),(np.arange(W)+.5)*360/W-180,indexing='ij')
sites=[]
for r in anchors:
 lo,la=r['lon_lat'];d=2500*np.arcsin(np.clip(np.sqrt(np.sin(np.radians(Y-la)/2)**2+np.cos(np.radians(Y))*np.cos(np.radians(la))*np.sin(np.radians(X-lo)/2)**2),0,1));mask=(d<=r['radius_km'])&(L>=.5)
 assert mask.any();sites.append((r,mask))
contrasts=[('G01 wetter','C1-S','C1-P','p',2.),('C3 tropical wetter','C3-T','C3-D','p',3.),('C6 east wetter','C6-E','C6-D','p',1.5),('C7 coast warmer','C7-C','C7-I','warm_difference',5.),('C4 range colder','C4-P','C4-W','warm_difference',3.)]
def broad(Z):
 rows=[]
 for r,m in sites:
  P=[float(np.average(v[m],weights=L[m])) for v in Z['precip']];T=[float(np.average(v[m],weights=L[m])) for v in Z['temperature']]
  vals={'p':sum(P),'p_min':min(P),'warm':max(T),'cold':min(T),'summer_winter_ratio':P[1]/max(P[3],.1)}
  ck={k:lo<=vals[k]<=hi for k,(lo,hi) in prior[r['id']]['criteria'].items()}
  rows.append(dict(id=r['id'],criteria=prior[r['id']]['criteria'],values=vals,checks=ck,passed=all(ck.values()),P=P,T=T,coarse_cells=np.flatnonzero(m).tolist()))
 by={r['id']:r['values'] for r in rows};cs=[]
 for name,c,d,k,t in contrasts:
  v=by[c]['p']/max(by[d]['p'],.1) if k=='p' else by[c]['warm']-by[d]['warm'];cs.append(dict(name=name,actual=v,threshold=t,passed=v>=t))
 return {'sites':rows,'contrasts':cs,'site_pass':sum(r['passed'] for r in rows),'contrast_pass':sum(r['passed'] for r in cs)}
def L_height():
 s=a.L_source;z=np.load(s/'elevation-candidate.npz')['height_m'].copy();v=np.load(s/'island-patch.npz');r0,r1,c0,c1=v['crop'];z[r0:r1,c0:c1]=v['height_m'];v=np.load(s/'terrain-C-patch.npz');z[v['rows'],v['cols']]=v['height_m'];v=np.load(s/'L-from-C-height-patch.npz');z.ravel()[v['cell_id']]=v['height_m'];assert digest(z)==G['height_L_decoded_sha256'];return z

def updated_groups(f,typ):
 h=np.load(f)['height_m'] if f.suffix=='.npz' else np.fromfile(f,dtype='<i2').reshape(1500,3000)
 assert h.shape==(1500,3000)
 dgroups=json.loads(gf.read_text());geom={}
 for k,g in dgroups['groups'].items():
  ids=np.array(g['cell_ids']);old=np.array(g['height_m']);new=h.ravel()[ids];assert len(old)==len(new)
  prev=g['height_m_min_mean_max'];g['height_m']=new.astype(int).tolist();newm=[int(new.min()),float(new.mean()),int(new.max())];g['height_m_min_mean_max']=newm
  assert g['cell_ids']==G['groups'][k]['cell_ids'] and g['holdout_cell_ids']==G['groups'][k]['holdout_cell_ids'] and g['replicate_even_cell_ids']==G['groups'][k]['replicate_even_cell_ids']
  geom[k]={'same_frozen_ids':True,'cells':len(ids),'changed_height_cells':int(np.count_nonzero(new!=old)),'old_stats_m':prev,'new_stats_m':newm}
 dgroups['selection']=f'Frozen W110 IDs/membership, fixed heldout, {typ} candidate heights only recalculated (no group reselection).'
 dgroups[f'height_{typ}_decoded_sha256']=digest(h);dgroups['source_groups_sha256']=sha(gf)
 dst=a.out/(f'groups-{typ}-same-membership.json');dst.write_text(json.dumps(dgroups,indent=2)+'\n')
 return dst,{f'{typ}_input_sha256':sha(f),f'{typ}_decoded_sha256':digest(h),f'{typ}_groups_derived_sha256':sha(dst),'group_change':geom}
gs={};geomsrc={}
for typ,f in [('D',a.D_height),('F',a.F_height)]:
 if f:gs[typ],geomsrc[typ]=updated_groups(f,typ)
rows=[]
for spec in a.cases:
 name,typ,case=spec.split(':',2);case=Path(case);cl=case/'climate-candidate.npz';review=json.loads((case/'review.json').read_text());Z=np.load(cl)
 checks={'output_hash':sha(cl)==review['output_sha256'],'all_masks_equal':all(np.array_equal(Z[k],B[k]) for k in ['land_fraction','ocean_fraction','inland_fraction']),'finite_precip':bool(np.isfinite(Z['precip']).all() and (Z['precip']>=0).all()),'mass12':len(review['mass_checks'])==12 and max(review['maximum_atmosphere_residual_mm_cell'],review['maximum_land_residual_mm_cell'],review['maximum_precip_partition_residual_mm_cell'])<1e-6}
 if typ in ['D','F']:
  assert typ in gs;checks['height_sha']=review['native_height_sha256']==geomsrc[typ][f'{typ}_decoded_sha256'];gfile=gs[typ]
 else:
  checks['height_sha']=review['native_height_sha256']==G['height_L_decoded_sha256'];gfile=gf
 bd=broad(Z);checks['independent_17_matches_report']=bd['site_pass']==review['new_region_pass'];checks['independent_5_matches_report']=bd['contrast_pass']==review['new_contrast_pass']
 normalized=None
 if name in ['P','PF']:
  normalized=broad({'precip':Z['precip']*(365.25/56),'temperature':Z['temperature']})
  checks['normalized_diagnostic_17_matches_report']=normalized['site_pass']==review['normalized_diagnostic_not_gate']['old17_pass_diagnostic']
  checks['normalized_diagnostic_5_matches_report']=normalized['contrast_pass']==review['normalized_diagnostic_not_gate']['old5_pass_diagnostic']
 assert all(checks.values()),(name,checks)
 dest=a.out/(name+'-temporary-local.json')
 subprocess.run([sys.executable,str(ef),'--groups',str(gfile),'--criteria',str(cf),'--output',str(dest),str(cl)],check=True,stdout=subprocess.DEVNULL)
 rr=json.loads(dest.read_text())['results'][0];dest.unlink()
 # Separate 29 atmospheric/thermal checks from geography; don't combine splits as independent measurements.
 for split,m in rr['split_results'].items():
  geo=[r for r in m['checks'] if r['category']=='geometry'];assert len(geo)==1
  m['geography_pass']=geo[0]['pass'];m['climate_only_pass']=sum(r['pass'] for r in m['checks'] if r['category']!='geometry');m['climate_only_count']=29
 rows.append({'case':name,'geometry':typ,'climate_SHA256':sha(cl),'checks':checks,'broad_17_plus_5':bd,'frozen_local_30':rr,'normalized_365d_secondary_not_gate':normalized,'legacy_raw_threshold_comparability':('diagnostic only: physical 56-day year' if name in ['P','PF'] else 'legacy raw design'), 'note':'Fixed local membership including D, no reselect or thresholds updated'})
 print(name,bd['site_pass'],bd['contrast_pass'],[(k,v['passed'],v['climate_only_pass'],v['geography_pass']) for k,v in rr['split_results'].items()])
report={'schema':'WORLD116 frozen comparison','frozen_source_commit':'W110 b8e14822756b457138763010ce74fa1a8dc249ab','fixed_groups_sha256':sha(gf),'fixed_criteria_sha256':sha(cf),'frozen_evaluator_sha256':sha(ef),'broad_anchor_files_sha256':{q:sha(a.broad_source/q) for q in ['balanced-review.json','calibration-review.json']},'geometry_recompute':geomsrc,'comparison':rows,'adoption':False,'implementation':False}
(a.out/'regional-verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')

