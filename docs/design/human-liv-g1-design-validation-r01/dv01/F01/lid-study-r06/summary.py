"""Project matched upper rims and summarize the two sampling scales."""
import argparse
import csv
import json
from pathlib import Path
import numpy as np

root=Path(__file__).resolve().parent
p=argparse.ArgumentParser()
p.add_argument('destination',type=Path)
cfg=p.parse_args()
out=cfg.destination
out.mkdir(parents=True,exist_ok=True)
variants=('base','B','C','D')
data={i:list(csv.DictReader((root/'projections'/(i+'-curves.csv')).open())) for i in variants}

def opening(rows,side,x):
    a=np.array([[float(i[k]) for k in ('x_px','upper_v_px','lower_v_art_only_px')] for i in rows
                if i['view']=='art_head' and i['anatomical']==side])
    a=a[np.argsort(a[:,0])]
    top,bottom=[np.interp(x,a[:,0],a[:,j]) for j in (1,2)]
    return np.array([top,bottom,bottom-top])

def band(rows,v,a,b,key):
    values=[float(q[key]) for q in rows if q['view']==v and a<=float(q['x_px'])<=b]
    return np.round([np.nanmin(values),np.nanmax(values),np.nanstd(values)],6)

def emit(name,rows):
    with (out/name).open('x') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerows(rows)

def triple(t):
    return [f'{v:.6f}' for v in t]

report=[['anatomical','x_px','offset_from_source_pupil_px','source_dark_band_v_approx_px']+
        [f'{s}_{k}_px' for s in variants for k in ('top','bottom','open')]+['C_delta_open_px','D_delta_open_px']]
for side,cx,sgn in [('R',136,-1),('L',213,1)]:
    for d in (0,3,5,8,10,12,14,16,18,19,20,21,22):
        x=cx+sgn*d
        pts=[opening(data[s],side,x) for s in variants]
        if d==0:
            assert all(np.array_equal(t,pts[0]) for t in pts[1:])
        approx=(159 if side=='R' else 160) if d==20 else ''
        report.append([side,x,d,approx]+sum([triple(v) for v in pts],[])+
                      [f'{v[2]-pts[0][2]:.6f}' for v in pts[2:]])
emit('opening.csv',report)

report=[['view','x0_px','x1_px','variant','half_span_mm','theta_min_deg','theta_max_deg','theta_std_deg',
         'kmin_per_mm','kmax_per_mm','kstd_per_mm']]
for v,a,b,width in [('outerq',170,195,76.),('outerq',150,237,76.),('outer',135,220,76.),('outerside',255,300,75.)]:
    for m in (1,2):
        for name,rows in data.items():
            angle=band(rows,v,a,b,'theta_'+str(m)+'_deg')
            curvature=band(rows,v,a,b,'curvature_'+str(m))
            report.append([v,a,b,name,f'{7*m*width/544.:.6f}']+triple(angle)+triple(curvature))
emit('bend.csv',report)

C,D=(np.load(root/s/'delta.npz',allow_pickle=False) for s in ['C','D'])
for key in ['ids','face_ids','ring_fixed','base']:
    assert np.array_equal(C[key],D[key])
q=D['delta']-C['delta']
assert np.max(np.abs(q[:,0]))==0 and np.min(q[:,2])>=0
base=(C['base']*.001).astype(np.float32)
stats={'C_D_same_indices':True,'C_D_same_rest':True,'C_D_same_faces_and_boundary':True,
       'D_minus_C_min_mm':q.min(axis=0).tolist(),'D_minus_C_max_mm':q.max(axis=0).tolist(),
       'D_minus_C_vertex_count':int(np.count_nonzero((q!=0).any(axis=1)))}
for k,l in [('C',C),('D',D)]:
    raw=(base+l['delta']*.001).astype(np.float32)
    stored=json.loads((root/('replay'+k)/'geometry.json').read_text())
    real=int(np.count_nonzero((base!=raw).any(axis=1)))
    assert real==stored['moved']
    stats[k+'_active_float32']=real
    stats[k+'_rounded_to_zero_float32']=len(base)-real
    stats[k+'_max_rounding_difference_mm']=float(np.abs(raw.astype(float)*1000.-l['base']-l['delta']).max())
    for key in ('1','2'):
        assert not any(stored['intersections'][key].values())
    report=json.loads((root/k/'layer.json').read_text())
    stats[k+'_to_nearest_face_point_mm']=min(report['nearest_edited_vertex_to_design_point_mm'].values())
    assert all(report['rejected_unsupported'].values())
assert (root/'C/contours.json').read_bytes()==(root/'replayC/contours.json').read_bytes()
assert (root/'C/contours.json').read_bytes()==(root/'replayD/contours.json').read_bytes()
for k in ('iris','rim'):
    assert (root/'C'/(k+'.csv')).read_bytes()==(root/'replayC'/('sections-'+k+'.csv')).read_bytes()
stats['C_replay_csv_equal']=True
stats['C_D_contours_equal']=True
stats['C_D_same_fixed_pose_hashes']=(json.loads((root/'replayC/geometry.json').read_text())
    ['fixed_geometry_topology_and_materials_sha256']==json.loads((root/'replayD/geometry.json').read_text())
    ['fixed_geometry_topology_and_materials_sha256'])
with (out/'check.json').open('x') as f:
    f.write(json.dumps(stats,indent=2)+'\n')
