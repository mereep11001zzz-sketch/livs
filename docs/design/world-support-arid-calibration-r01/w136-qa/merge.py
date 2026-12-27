"""Merge frozen independent lane and geometry checks, and verify final source and output hashes."""
import json,csv,hashlib,collections
from pathlib import Path
import numpy as np
from PIL import Image
P=Path(__file__).resolve().parent;W=P.parent
d=json.loads((P/'lanes-final.json').read_text());R=d['results'];b=json.loads((P/'body-results.json').read_text())
R+= [r for r in b['results'] if r['test'].startswith('candidate-')]
def check(s,ok,detail=None):R.append(dict(test=s,result='PASS' if bool(ok) else 'FAIL',detail=detail))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
v=W/'w136-reference'
if (v/'fast-map.json').exists():
 m=json.loads((v/'fast-map.json').read_text());pp=[W/'w132-body/parallel/field-local.npz',*sorted((W/'w135-body').glob('candidate-*.npz')),*sorted((W/'w136-body').glob('candidate-*.npz'))];shas={sha(p):p for p in pp}
 for p in [m['validation']['old_render_sha']]+m['crop']+m['wide']:
  check('visual '+p['label']+' actual source and raster SHA',p['source_sha256'] in shas and sha(v/(p['label']+'.png'))==p['render_sha256'])
  if p['source_sha256'] in shas:
   z=np.load(shas[p['source_sha256']]);k='outer' if 'outer_v' in z else 'exterior';check('visual '+p['label']+' source mesh counts',len(z[k+'_v'])==p['mesh_vertices'] and len(z[k+'_f'])==p['mesh_triangles'])
 a=np.asarray(Image.open(v/'fast-M.png'));b=np.asarray(Image.open(W/'w133-visual/M-old.png'));check('visual exact old cropped pixels',a.shape==b.shape and np.array_equal(a[37:437],b[37:437]))
 j=json.loads((W/'w136-body/inputs.json').read_text());check('reference Seidel attribution corrected','Seidel1995' in j and 'Bell1995' not in j and j['data']['inter_head_centers_CT_mean_mm']==160)
 R.append(dict(test='primary anatomical proof unavailable',result='NOT_VERIFIED',detail='Public aggregate source and hypotheses separately labeled, not same human internal-support surface, not actual medical/reconstruction validation.'))
B=W/'w136-body'
if (B/'connection-results.json').exists():
 from scipy.spatial import cKDTree
 conn=json.loads((B/'connection-results.json').read_text())
 for label in ('H','I','J'):
  z=np.load(B/f'candidate-{label}.npz')
  for side,q in conn[label]['connections'].items():
   c=np.array(q['center_mm'])/1000;b=z['pelvic_bone_v'];f=z['femoral_bone_v'];b=b[np.linalg.norm(b-c,axis=1)<.045];f=f[np.linalg.norm(f-c,axis=1)<.037];dist=cKDTree(b).query(f)[0]*1000
   check('connection '+label+' '+side+' actual vertex gap',len(b)==q['pelvic_surface_vertices_near_support'] and len(f)==q['femur_surface_vertices_near_support'] and abs(dist.min()-q['min_vertex_gap_mm'])<1e-8 and abs(np.percentile(dist,5)-q['p05_vertex_gap_mm'])<1e-8)
  for k,q in conn[label]['bilateral_reflection'].items():
   u=z[k+'_v'];p=u.copy();p[:,0]*=-1;g=cKDTree(u).query(p)[0]*1000;check('connection '+label+' '+k+' bilateral geometry reflection',abs(g.max()-q['reflected_sample_max_nn_mm'])<1e-8 and abs(np.percentile(g,95)-q['p95_nn_mm'])<1e-8)
 z=np.load(B/'candidate-I.npz');j=np.load(B/'candidate-J.npz');check('visual I/J identical outside arrays',np.array_equal(z['outer_v'],j['outer_v']) and np.array_equal(z['outer_f'],j['outer_f']))
 R.append(dict(test='connection exact triangle gap/pose mechanics',result='NOT_VERIFIED',detail='vertex proximity and mirrored geometry diagnostic, no real joint contact/mobility or support motion.'))
for lane in ['w136-body','w136-reference','w136-hydro','w136-food','w136-district','w136-root']:
 f=W/lane/'integrity-sha256.txt'
 if not f.exists():continue
 R[:]=[r for r in R if not (r['test']==lane+' manifest' or r['test'].startswith(lane+' manifest '))]
 for line in f.read_text().splitlines():
  h,fn=line.split(None,1);g=f.parent/fn.strip().lstrip('*');check(lane+' manifest '+fn,g.is_file() and sha(g)==h)
d['summary']=dict(collections.Counter(r['result'] for r in R));d['results']=R
(P/'crosscheck.json').write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n');print(d['summary'])
