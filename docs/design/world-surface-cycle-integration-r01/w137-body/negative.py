"""Negative controls and source preservation for single-interface lattice."""
import pathlib,json,hashlib,numpy as np
P=pathlib.Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
checks={}
for m in 'KL':
 d=np.load(P/f'candidate-{m}.npz');v=d['vertex_v'];q=d['interface_q'];o=d['interface_owner'];names=d['material_names'];lab=d['label_grid']
 # A face is uniquely owned by two distinct labels, exactly sampled cell face.
 def good(q,o):
  return len(q)==len(o) and len(np.unique(np.sort(q,axis=1),axis=0))==len(q) and np.all(o[:,0]!=o[:,1]) and np.all(o<len(names)) and q.min()>=0 and q.max()<len(v)
 checks[m+'_unique_actual_faces']=bool(good(q,o))
 checks[m+'_duplicate_interface_rejected']=not good(np.vstack([q,q[0]]),np.vstack([o,o[0]]))
 oo=o.copy();oo[0,1]=oo[0,0];checks[m+'_same_owner_rejected']=not good(q,oo)
 oo=o.copy();oo[0,0]=255;checks[m+'_invalid_owner_rejected']=not good(q,oo)
 r=json.load(open(P/('results.json' if m=='K' else 'L-results.json')))
 # Scientific failures intentionally detected; good partition is not full shape pass.
 checks[m+'_raw_overlap_detected']=r['raw_multiple_occupancy_cells']>0
 checks[m+'_material_topology_fail_detected']=any(k!='outer' and x['non2_edges']>0 for k,x in r['partition'].items())
 checks[m+'_mass_deviation_detected']=abs(r['mass_kg']-34.19957562147709)>.01
 checks[m+'_all_materials_single_ownership']=r['partition_missing_cells']==0 and r['partition_outside_cells']==0 and abs(r['surface_volume_error_ml'])<1e-6
s=P.parent/'w132-body/parallel/field-local.npz';checks['P0_sha_unchanged']=sha(s)=='0661743c7d1fa4a5ab3cbed2a175ec2b7784ebd72f77ede02ba50f8edf7404e0'
for m in 'FG':
 f=P.parent/'w135-body'/f'candidate-{m}.npz';match=[x for x in (f.parent/'integrity-sha256.txt').read_text().splitlines() if x.endswith(f.name)][0];checks['old_'+m+'_sha_unchanged']=sha(f)==match.split()[0]
old=json.load(open(P.parent/'w136-body/multipart.json'))
for m in 'HIJ':
 f=P.parent/'w136-body'/f'candidate-{m}.npz';checks['old_'+m+'_sha_unchanged']=sha(f)==old[f.name]['sha256']
assert all(checks.values()),checks
(P/'negative-results.json').write_text(json.dumps(checks,indent=2)+'\n')
