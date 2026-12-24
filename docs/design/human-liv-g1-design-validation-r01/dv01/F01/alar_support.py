"""F01 DV01-07 | Local alar roll and cheek return, in millimetres.

The body passes the DV01-06 upper-lid stage first. Reject any untested
vertex set, ordering, scale or connectivity. The generated sparse archive
describes the exact result without serving as a mesh input.
"""
import hashlib
import json
from pathlib import Path
import numpy as np

from field import g,gate
from portrait import HEAD_ADVANCE,nose_void
from outer_lid import digest,GUIDE_COMMIT


BASE_COMMIT='442fc1b0aee7c2295f0d8d1ac87682349a536a7a'
SOURCE_SHA256='83c72c654f61763f8d2af10742f1bf9755082bfa041f73c5362e54c47fd001ad'
PRE_EDIT={
    'Body':'89e2d7e996e38fc1618f921963aaf803c31af1c520c40ec6d60cd561b40cd607',
    'Body_A':'8d74c585bfc73e466198479597fb48c8919ddc7077173ddd0333e41e31b5a478',
    'Body_T':'71898fbb80e10aa2af90d7413cda94890f790640d2fde1286f12565182b3f23f'}
TRIAL_D='87ea8162b6c70dbb62512fc537304c7be12d3311233a89ef66cff5b07cffb45f'
TRIAL_POINTS='17eb0c6af12939f3fb950b7f5b02b7de08ab2938067a33377598084488bf1bae'


def validate(key,values):
    if digest(values)!=PRE_EDIT[key]:
        raise ValueError('Unsupported F01 DV01-06 surface or ordering: '+key)


def control(p):
    x,y,z=p.T
    i=np.flatnonzero((np.abs(x)>13.4)&(np.abs(x)<31.)&(y>119.)&(z>1527.)&(z<1553.))
    x,y,z=p[i].T
    a=np.abs(x)
    # Increase the protected half-width just above the nostril.
    low=gate(z,1537.5,1534.2)
    size=.99+.18*(x>0)
    h=z-1537.76
    span=gate(z,1528.,1533.4)*gate(z,1550.,1542.)*gate(y,119.,129.)
    lower=gate(z,1537.4,1532.3)
    # Shorten the lateral wall, with zero displacement at the cheek.
    outer=gate(a,13.5+2.06*low,20.93-.43*lower)*gate(a,29.84,21.94)
    inward=(1.95+.63*lower+.46*gate(z,1538.1,1543.6))*size*outer*span*g(h/8.84)
    # Roll the root inward near the lower end and taper its recess. A
    # straight vertical trough would darken the attachment at oblique views.
    root=20.28-.034*h*h-.52*lower
    radius=2.19+.32*lower
    select=gate(a,13.5+2.06*low,17.12+.88*low)*gate(a,29.46,22.68)*span
    roll=.70*g((a-16.8)/2.53)*g(h/4.34)
    groove=(1.02-.42*lower)*g((a-root)/radius)*g(h/6.23)
    dy=(roll-groove)*select
    d=np.column_stack((-inward*np.sign(x),dy,np.zeros(len(a))))
    k=np.linalg.norm(d,axis=1)>1.e-5
    return i[k],d[k]


def compose(out,p,t,pose):
    for name,array in [('Body',p),('Body_A',pose),('Body_T',t)]:
        validate(name,array)
    ids,d=control(p)
    if digest(d)!=TRIAL_D or np.any(d[:,2]!=0.):
        raise ValueError('Alar support differs from registered comparison D')
    x,y,z=p[ids].T
    field=nose_void(x,y-HEAD_ADVANCE,z)
    if field.min()<=1. or np.any(abs(x)>=30.):
        raise ValueError('Alar support enters nostril or outer cheek')
    fixed=np.ones(len(p),bool)
    fixed[ids]=False
    fi=np.flatnonzero(~fixed[t].all(axis=1))
    ring=np.unique(t[fi])
    ring=ring[fixed[ring]]
    q=p.copy()
    a=pose.copy()
    q[ids]+=d
    a[ids]+=d
    if not (digest(q)==TRIAL_POINTS and np.array_equal(q[fixed],p[fixed]) and
            np.array_equal(a[fixed],pose[fixed]) and
            np.array_equal((q[ids]*.001).astype('f4'),(a[ids]*.001).astype('f4'))):
        raise ValueError('Alar change failed correspondence or pose check')
    archive=out/'alar-layer.npz'
    np.savez_compressed(archive,ids=ids,base=p[ids],delta=d,face_ids=fi,ring_fixed=ring)
    info=dict(person='F01',version='DV01-07',source_version='DV01-06',poses=['Standing','A'],
              source_commit=BASE_COMMIT,source_blend_sha256=SOURCE_SHA256,workflow_commit=GUIDE_COMMIT,
              unit='mm',mesh='Body',index_origin=0,candidate='D',pre_edit_arrays_sha256=PRE_EDIT,
              layer_code_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              layer_file_sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),
              displacement_D_sha256=digest(d),post_edit_arrays_sha256={'Body':digest(q),'Body_A':digest(a)},
              poses_fixed_region_identical=True,indices=len(ids),touching_triangles=len(fi),
              boundary_vertices=len(ring),fixed_vertices=int(fixed.sum()),min_nostril_field=float(field.min()),
              minimum_displacement_mm=d.min(axis=0).tolist(),maximum_displacement_mm=d.max(axis=0).tolist(),
              max_offset_mm=float(np.linalg.norm(d,axis=1).max()))
    (out/'alar-layer.json').write_text(json.dumps(info,indent=2)+'\n')
    print('Alar layer D',len(ids),'vertices',len(fi),'triangles',len(ring),'fixed boundary')
    return q,a
