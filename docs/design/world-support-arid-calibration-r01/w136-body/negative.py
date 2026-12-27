"""Deliberate negative controls verify validators; not anatomical acceptance."""
import pathlib,json,hashlib,numpy as np
P=pathlib.Path(__file__).resolve().parent
exec((P/'build.py').read_text().split("if __name__=='__main__':")[0])
d=np.load(P/'candidate-J.npz')
v=d['outer_v'];f=d['outer_f'];m=d['muscle_v'];a=json.load(open(P/'J-results.json'))['outer_adjustment_m']
# shared-coordinate point probes; uncertainty band .5mm only for mesh contour interpolation.
def outside(q):return int(np.count_nonzero(outer(q[:,0],q[:,1],q[:,2],a)>.0005))
def valid_mesh(q,ff):return np.isfinite(q).all() and ff.min()>=0 and ff.max()<len(q) and closed(ff)==0
bad=v.copy();bad[0,0]=np.nan
checks={'intact_outer_closed':valid_mesh(v,f),'open_boundary_rejected':not valid_mesh(v,f[1:]),'nan_rejected':not valid_mesh(bad,f),'large_shift_detected':outside(m+np.array([.15,0,0]))>outside(m),'actual_support_violation_detected':outside(m)>0,'actual_partition_error_detected':abs(json.load(open(P/'J-results.json'))['outer_partition_error_ml'])>0.001,'old_source_unchanged':hashlib.sha256(S.read_bytes()).hexdigest()=='0661743c7d1fa4a5ab3cbed2a175ec2b7784ebd72f77ede02ba50f8edf7404e0'}
# Preserve old F/G exact originals and compare source fixed hashes against previous publication.
chunks={k:hashlib.sha256((P.parent/'w135-body'/f'candidate-{k}.npz').read_bytes()).hexdigest() for k in 'FG'}
for k,h in chunks.items():
 line=[x for x in (P.parent/'w135-body/integrity-sha256.txt').read_text().splitlines() if x.endswith(f'candidate-{k}.npz')][0]
 checks['old_'+k+'_unchanged']=line.split()[0]==h
assert all(checks.values()),checks
(P/'negative-results.json').write_text(json.dumps({'checks':checks,'source_FG_sha256':chunks},indent=2)+'\n')
