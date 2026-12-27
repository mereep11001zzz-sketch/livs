"""Negative controls; old O and fixed K/L raw assets preserved."""
import numpy as np,json,pathlib,hashlib
P=pathlib.Path(__file__).resolve().parent
sha=lambda x:hashlib.sha256(x.read_bytes()).hexdigest()
old=np.load(P.parent/'w138-body/candidate-O.npz');t=np.load(P/'candidate-T.npz');q=np.load(P/'candidate-R2.npz');raw=np.load(P/'candidate-R.npz')
def closed(f):
 e=np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1);_,cnt=np.unique(e,axis=0,return_counts=True);return bool((cnt==2).all())
mask=np.ones(len(old['exterior_v']),bool);mask[t['changed_indices']]=False
checks={'raw_R_open_rejected':not closed(raw['exterior_f']),'R2_closed_after_stitch':closed(q['exterior_f']),'R2_same_vertices_as_R':np.array_equal(q['exterior_v'],raw['exterior_v']),'T_source_outside_exact':np.array_equal(t['exterior_v'][mask],old['exterior_v'][mask]),'T_source_topology_exact':np.array_equal(t['exterior_f'],old['exterior_f']),'deliberate_missing_triangle_rejected':not closed(t['exterior_f'][1:]),'old_O_unchanged':sha(P.parent/'w138-body/candidate-O.npz')=='192c0176df6ba96d28a45c333d02ac55bb90ed6c8b0306315542b7837b4f496c'}
for m in 'KL':
 q=P.parent/'w137-body'/f'candidate-{m}.npz';checks['old_'+m+'_unchanged']=sha(q)==json.load(open(q.parent/'multipart.json'))[q.name]['sha256']
if (P/'geometry-check.json').exists():
 g=json.load(open(P/'geometry-check.json'))
 checks['internal_outside_detected_all']=all(x['projection']['L']['material_outside_samples']>0 for x in g.values())
 checks['inside_empty_detected_all']=all(x['projection']['L']['empty_inside_samples']>0 for x in g.values())
assert all(checks.values()),checks
(P/'negative-results.json').write_text(json.dumps(checks,indent=2)+'\n')
