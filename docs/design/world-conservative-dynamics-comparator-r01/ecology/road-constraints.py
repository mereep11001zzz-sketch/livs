#!/usr/bin/env python3
"""Frozen native land path edges from WORLD109 sources; grade preservation envelope, not engineering road."""
import pathlib,sys,json,hashlib,numpy as np
s=pathlib.Path(sys.argv[1]);D=pathlib.Path(sys.argv[2]);F=pathlib.Path(sys.argv[3]);o=pathlib.Path(sys.argv[4]);o.mkdir(exist_ok=True,parents=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
orig=json.load(open(s/'review.json'));files=['road-corridors.json','sea-corridors.json','transport-terminals.json','hubs.json','routes.json'];hh={k:sha(s/k) for k in files};assert all(hh[k]==orig['input_sha256'][k] for k in files)
def expand(turn):
 out=[int(turn[0])]
 for a,b in zip(turn,turn[1:]):
  r,c=divmod(a,3000);rr,cc=divmod(b,3000)
  if c==cc:
   step=3000 if rr>r else -3000;out.extend(range(a+step,b+step,step))
  elif r==rr:
   delta=(cc-c+1500)%3000-1500;sgn=1 if delta>0 else -1;out.extend(r*3000+(c+sgn*k)%3000 for k in range(1,abs(delta)+1))
  else:raise ValueError((a,b))
 return out
seg=[]
def add(name,ids):seg.append((name,np.asarray(ids,np.int32)))
for r in json.load(open(s/'road-corridors.json')):
 ids=expand(r['path_turn_cells']);assert len(ids)==r['cell_count'];add(r['id'],ids)
for r in json.load(open(s/'sea-corridors.json')):
 for i,a in enumerate(r['port_access_paths']):add(r['id']+'-access'+str(i),expand(a))
for r in json.load(open(s/'transport-terminals.json')):
 for k in ['road_connector_turn_cells','airport_connector_turn_cells']:
  if r.get(k):add(r['hub_id']+'-'+k,expand(r[k]))
for r in json.load(open(s/'routes.json'))['candidate_routes']:
 for k,a in r['land_candidates'].items():
  if a:add('W107-'+r['hub_id']+'-'+k,a['cells'])
 if r['sea_feeder']:
  for k in ['source_land','target_land']:add('W107-'+r['hub_id']+'-'+k,r['sea_feeder'][k]['cells'])
assert len(seg)==1551
land=np.fromfile(D/'D-land.bin','u1').astype(bool);d=np.fromfile(D/'D-z.bin','<i2').astype(np.int32);f=np.fromfile(F/'F-z.bin','<i2').astype(np.int32)
pairs=[];locations=[];nonland_segment_ids=[]
for n,p in seg:
 r,c=np.divmod(p,3000);assert np.all(np.abs(np.diff(r))+np.minimum(np.abs(np.diff(c)),3000-np.abs(np.diff(c)))==1)
 if not land[p].all():nonland_segment_ids.append(n)
 use=land[p[:-1]]&land[p[1:]];a,b=p[:-1][use],p[1:][use];keys=np.stack([np.minimum(a,b),np.maximum(a,b)],1);pairs.append(keys)
 locations.extend([n]*len(keys))
edges,idx,counts=np.unique(np.concatenate(pairs),axis=0,return_inverse=True,return_counts=True)
a,b=edges.T;ra,ca=np.divmod(a,3000);rb,cb=np.divmod(b,3000);la=np.arcsin(1-2*(ra+.5)/1500);lb=np.arcsin(1-2*(rb+.5)/1500)
m=2500000*np.arcsin(np.clip(np.sqrt(np.sin((lb-la)/2)**2+np.cos(la)*np.cos(lb)*np.sin((cb-ca)*np.pi/3000)**2),0,1))
dabs=np.abs(d[a]-d[b]);fabs=np.abs(f[a]-f[b]);th=np.array([.025,.03,.06,.12]);dpass=dabs[:,None]<=m[:,None]*th[None,:]+1e-9
first=np.where(dpass.any(1),dpass.argmax(1),4)
# Preserve every threshold D passes. If D fails all four, preserve no-worsening D grade.
budget=np.where(first<4,np.floor(m*th[np.minimum(first,3)]+1e-9),dabs).astype(np.int32)
assert np.all(dabs<=budget)
fpass=fabs[:,None]<=m[:,None]*th[None,:]+1e-9
newfail=dpass&~fpass;bad=fabs>budget
np.savez_compressed(o/'frozen-land-corridor-edges.npz',cell_a=a.astype('i4'),cell_b=b.astype('i4'),distance_m=m,visits=counts.astype('i4'),D_delta_m=dabs.astype('i2'),F_delta_m=fabs.astype('i2'),max_delta_m=budget.astype('i2'),D_pass_2p5_3_6_12=dpass,D_invalid_all=first==4,F_new_violation=bad)
# IDs and visit counts reproducible from exact path inputs; no road centerline or new facility claim.
report={'source_sha256':hh,'frozen_source_commit':'8b298edab8733e044cf81ce68df84f2ab5e67f0c','unique_native_land_edges':len(a),'weighted_edges':int(counts.sum()),'segments':len(seg),'nonland_segment_ids':nonland_segment_ids,'thresholds_pct':[2.5,3,6,12],'D_weighted_grade_threshold_failures':[(int((counts*(~dpass[:,i])).sum())) for i in range(4)],'F_weighted_grade_threshold_failures':[(int((counts*(~fpass[:,i])).sum())) for i in range(4)],'F_new_failure_unique_edges_each_threshold':newfail.sum(0).tolist(),'F_new_failure_edge_visits_each_threshold':(counts[:,None]*newfail).sum(0).tolist(),'F_constraint_violation_unique_edges':int(bad.sum()),'F_constraint_violation_edge_visits':int(counts[bad].sum()),'D_invalid_all_unique_edges':int((first==4).sum()),'D_invalid_all_weighted_edges':int(counts[first==4].sum()),'rules':'Use strictest predeclared 2.5/3/6/12% threshold D passed. Integer elevation difference budget floor(threshold*distance). D-invalid >12% retain ≤D absolute height delta, flag existing invalid; no new grade class violations. Graph includes only frozen land-land path edges; not constructed road grade, no facility claim. Protect 397 hub anchor cells; broad noncorridor terrain remains independent.','edge_array_sha256':sha(o/'frozen-land-corridor-edges.npz'),'F_original_height_sha256':sha(F/'F-z.bin'),'D_original_height_sha256':sha(D/'D-z.bin')}
(o/'road-constraint-review.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
