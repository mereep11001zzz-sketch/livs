#!/usr/bin/env python3
"""Independent readback of route constraint array; no road edits or routing simulation."""
import argparse,pathlib,json,hashlib
import numpy as np
p=argparse.ArgumentParser();p.add_argument('--K-height',type=pathlib.Path);p.add_argument('--out',type=pathlib.Path,required=True);a=p.parse_args()
ep=pathlib.Path('/tmp/livs-w117-ecology/frozen-land-corridor-edges.npz');ref=json.load(open('/tmp/livs-w117-ecology/road-constraint-review.json'))
def sha(x):return hashlib.sha256(pathlib.Path(x).read_bytes()).hexdigest()
assert sha(ep)==ref['edge_array_sha256'];q=np.load(ep)
D=np.fromfile('/tmp/livs-w111-terrain-work/D-height_m.bin',dtype='<i2');F=np.fromfile('/tmp/livs-w116-terrain-work/F.bin',dtype='<i2')
land=np.load('/tmp/livs-w110-shared/combined-land-topology.npz')['landmask'].ravel()
aa=q['cell_a'];bb=q['cell_b'];visit=q['visits'];assert len(aa)==28162 and int(visit.sum())==39034 and np.all(land[aa]&land[bb])
assert np.all(aa<bb) and len(set(zip(aa.tolist(),bb.tolist())))==len(aa)
ra,ca=np.divmod(aa,3000);rb,cb=np.divmod(bb,3000);assert (np.abs(rb-ra)+np.minimum(np.abs(cb-ca),3000-np.abs(cb-ca))==1).all()
xx=np.arcsin(1-2*(ra+.5)/1500);yy=np.arcsin(1-2*(rb+.5)/1500);distance=2500000*np.arcsin(np.sqrt(np.sin((yy-xx)/2)**2+np.cos(xx)*np.cos(yy)*np.sin((cb-ca)*np.pi/3000)**2))
assert np.max(np.abs(distance-q['distance_m']))<1e-7
dabs=np.abs(D[aa].astype(int)-D[bb]);threshold=np.array([.025,.03,.06,.12]);passes=dabs[:,None]<=distance[:,None]*threshold[None,:]+1e-9
least=np.where(passes.any(1),passes.argmax(1),4)
budget=np.where(least<4,np.floor(distance*threshold[np.minimum(least,3)]+1e-9),dabs).astype(int)
assert np.array_equal(q['D_delta_m'],dabs) and np.array_equal(q['max_delta_m'],budget) and np.array_equal(q['D_pass_2p5_3_6_12'],passes)
values={'D':D,'F':F}
if a.K_height:values['K']=np.fromfile(a.K_height,dtype='<i2')
out={'scope':'Frozen native corridor edge grade envelope only. Not constructed road grade, traffic capacity, walkability or safety. Preserve every D threshold passed; 13 D-invalid existing edges never claimed repaired.','source_sha256':sha(ep),'unique_edges':len(aa),'weighted_visits':int(visit.sum()),'D_invalid_all_unique_edges':int((least==4).sum()),'source_budget_exact':True,'terrains':{}}
for k,z in values.items():
 delta=np.abs(z[aa].astype(int)-z[bb]);f=delta[:,None]<=distance[:,None]*threshold[None,:]+1e-9;bad=delta>budget;new=passes&~f
 out['terrains'][k]={'decoded_sha256':hashlib.sha256(z.tobytes()).hexdigest(),'violating_unique_edges':int(bad.sum()),'violating_weighted_visits':int(visit[bad].sum()),'max_excess_m':int(np.max(delta-budget)),'new_grade_class_violation_unique_count_by_threshold':new.sum(0).tolist(),'new_grade_class_violation_visit_count_by_threshold':(visit[:,None]*new).sum(0).tolist(),'weighted_threshold_failures':(visit[:,None]*(~f)).sum(0).tolist(),'existing_invalid_cases_remain':int(((least==4)&(~f[:,-1])).sum())}
a.out.write_text(json.dumps(out,indent=2)+'\n');print(out)
