"""Bilateral coverage and approximate actual-surface gap, not biomechanics."""
import json,pathlib,numpy as np
from scipy.spatial import cKDTree
P=pathlib.Path(__file__).resolve().parent
r=json.load(open(P/'results.json'))
hj=r['landmarks_m']['HJC_right'];out={}
for label in 'HIJ':
 d=np.load(P/f'candidate-{label}.npz'); B=d['pelvic_bone_v'];F=d['femoral_bone_v'];cx=hj[0] if label!='J' else .080
 cases={}
 for side in [-1,1]:
  center=np.array([side*cx,hj[1],hj[2]])
  b=B[np.linalg.norm(B-center,axis=1)<.045];f=F[np.linalg.norm(F-center,axis=1)<.037]
  dist=cKDTree(b).query(f)[0]
  cases[str(side)]={'center_mm':(center*1000).tolist(),'pelvic_surface_vertices_near_support':len(b),'femur_surface_vertices_near_support':len(f),'min_vertex_gap_mm':float(dist.min()*1000),'p05_vertex_gap_mm':float(np.percentile(dist,5)*1000)}
 symmetry={}
 for name in ['outer','pelvic_bone','femoral_bone','muscle']:
  v=d[name+'_v'];p=v.copy();p[:,0]*=-1
  gap=cKDTree(v).query(p)[0]
  symmetry[name]={'reflected_sample_max_nn_mm':float(gap.max()*1000),'p95_nn_mm':float(np.percentile(gap,95)*1000)}
 out[label]={'connections':cases,'bilateral_reflection':symmetry,'limitations':'vertex-nearest gap not exact triangle distance; parity/actual intersections independently checked; neutral static pose only'}
(P/'connection-results.json').write_text(json.dumps(out,indent=2)+'\n')
