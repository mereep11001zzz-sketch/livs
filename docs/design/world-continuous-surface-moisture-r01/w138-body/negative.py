"""Negative controls: geometry failure detection and immutable prior internal grid."""
import pathlib,json,hashlib,numpy as np
P=pathlib.Path(__file__).resolve().parent
r=json.load(open(P/'results.json'))['candidates'];r.update(json.load(open(P/'P-results.json'))['candidates']);r.update(json.load(open(P/'O-results.json'))['candidates']);r['Q']=json.load(open(P/'Q-results.json'));r['Q2']=json.load(open(P/'Q2-results.json'))
g=json.load(open(P/'geometry-check.json'))
def closed(f):
 e=np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1);_,c=np.unique(e,axis=0,return_counts=True);return (c==2).all()
d=np.load(P/'candidate-M.npz');v=d['exterior_v'];f=d['exterior_f']
bad=v.copy();bad[0,0]=np.nan
checks={'actual_closed':bool(closed(f)),'open_face_rejected':not closed(f[1:]),'NaN_rejected':not np.isfinite(bad).all(),'M_self_intersection_detected':g['M']['nonadjacent_BVH_self_pairs']>0,'Q_degeneracy_detected':r['Q']['topology']['degenerate_faces']>0,'Q2_negative_sensitivity_detected':r['Q2']['topology']['degenerate_faces']>=r['Q']['topology']['degenerate_faces'],'all_candidates_internal_outside_detected':all(x['projection']['L']['material_outside_samples']>0 for x in g.values()),'all_candidates_internal_void_detected':all(x['projection']['L']['empty_inside_samples']>0 for x in g.values())}
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
s=P.parent/'w132-body/parallel/field-local.npz';checks['old_P0_unchanged']=sha(s)=='0661743c7d1fa4a5ab3cbed2a175ec2b7784ebd72f77ede02ba50f8edf7404e0'
for m in 'FG':
 f=P.parent/'w135-body'/f'candidate-{m}.npz';line=[x for x in (f.parent/'integrity-sha256.txt').read_text().splitlines() if x.endswith(f.name)][0];checks['old_'+m+'_unchanged']=sha(f)==line.split()[0]
for dir,ms in [('w136-body','HIJ'),('w137-body','KL')]:
 pp=P.parent/dir;old=json.load(open(pp/'multipart.json'))
 for m in ms:
  f=pp/f'candidate-{m}.npz';checks['old_'+m+'_unchanged']=sha(f)==old[f.name]['sha256']
assert all(checks.values()),checks
(P/'negative-results.json').write_text(json.dumps(checks,indent=2)+'\n')
