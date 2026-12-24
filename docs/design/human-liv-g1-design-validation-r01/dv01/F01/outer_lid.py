"""F01 DV01-06 | Eye-specific displacement field in the current generated mesh.

This layer only fits the two exact DV01-05 pre-edit shapes. Do not remap
vertex numbers by proximity or apply it to a differently sized subject.
The saved sparse array is a reproducibility record, never a modeling input.
"""
import hashlib
import json
from pathlib import Path

import numpy as np

from field import g,gate
from portrait import eye_uv,aperture,HEAD_ADVANCE,plane,lens,RY,RZ
from supports import globe


BASE_COMMIT='98349a1a16042ed172a0ca4c9a11f46871588a98'
SOURCE_SHA256='aa6bf3b298eee6bb15338a3697643ee256fc9a269082730b499a3f59bab2bd74'
GUIDE_COMMIT='c1b1441af01cd99132f0c20ef6b378e98c1b6209'
PRE_EDIT={
    'Body':'5a38a70a51dc591588ebcc54f5964d8f0ef47a0d59f73c0980299bdc29354161',
    'Body_A':'810ec6a0ebb2f5f85dcc1cfad807b1e77e1f2069ed95425e9264241727fcf09c',
    'Body_T':'71898fbb80e10aa2af90d7413cda94890f790640d2fde1286f12565182b3f23f'}
TRIAL_D='027994efbc4eeff044a0f44d7f20b14c125c936ace68447bc0f2ec0b02dc1b48'


def digest(a):
    return hashlib.sha256(np.ascontiguousarray(a)).hexdigest()


def validate(key,values):
    if digest(values)!=PRE_EDIT[key]:
        raise ValueError('Unsupported F01 pre-edit surface or ordering: '+key)


def follow(u,v,w,d,dv):
    # Keep elliptical depth on the inner wall. Blend back to the cheek and
    # temple where the external tissue is no longer in globe contact.
    w2=np.sqrt(np.maximum(0.,w*w+(RY/RZ)**2*(v*v-(v+dv)**2)))
    return (w2-np.abs(w)+plane(u,v+dv)-plane(u,v)+lens(u,v+dv)-lens(u,v))*gate(d,9.68,2.78)


def upper_arc(p):
    # C. Close the upper arc proportionally to its remaining height.
    x,y,z=p.T
    ids=np.flatnonzero((np.abs(x)>38.)&(np.abs(x)<61.)&(y>89.)&(z>1571.)&(z<1600.))
    x,y,z=p[ids].T
    y-=HEAD_ADVANCE
    u,v=eye_uv(x,z)
    h,l,r=aperture(u,np.sign(x))
    a=v-h
    d=y-globe(u,v)
    w=y-plane(u,v)-lens(u,v)
    tip=.77+.95*(x<0)
    turn=(.447+.098*(x<0))*np.maximum(h-tip,0.)*gate(r,.602,.996)
    window=gate(y,74.,84.)*gate(v-l,0.,2.45)*gate(a,10.,4.)*gate(a,-4.1,-.3)
    dv=-turn*window*g((a-.22)/6.14)*gate(w,.03,4.88)
    dy=follow(u,v,w,d,dv)
    delta=np.column_stack((np.zeros_like(x),dy,dv))
    keep=np.linalg.norm(delta,axis=1)>1.e-5
    return ids[keep],delta[keep]


def outside(p,ids,delta):
    # D. Ease a slight inflection of the lateral tarsal face without moving
    # the contact wall, canthi, eye centres, brow or outer tip sideways.
    x,y,z=p[ids].T
    y-=HEAD_ADVANCE
    u,v=eye_uv(x,z)
    d=y-globe(u,v)
    w=y-plane(u,v)-lens(u,v)
    r=aperture(u,np.sign(x))[2]
    ctrl=.108*g((r-.896)/.046)*gate(d,1.40,4.45)*gate(r,.773,.814)*gate(r,.987,.942)
    k=ctrl>0.
    dv=delta[:,2]*(1.-ctrl)
    dy=follow(u,v,w,d,dv)
    with_support=delta.copy()
    with_support[k,1]=dy[k]
    with_support[k,2]=dv[k]
    return with_support


def compose(out,p,t,pose):
    for name,array in [('Body',p),('Body_A',pose),('Body_T',t)]:
        validate(name,array)
    ids,c=upper_arc(p)
    delta=outside(p,ids,c)
    if digest(delta)!=TRIAL_D or np.any(delta[:,0]!=0.):
        raise ValueError('Local surface differs from the DV01-05 D comparison')
    fixed=np.ones(len(p),bool)
    fixed[ids]=False
    faces=np.flatnonzero(~fixed[t].all(axis=1))
    boundary=np.unique(t[faces])
    boundary=boundary[fixed[boundary]]
    q=p.copy()
    a=pose.copy()
    q[ids]+=delta
    a[ids]+=delta
    if not (np.array_equal(q[fixed],p[fixed]) and np.array_equal(a[fixed],pose[fixed])):
        raise ValueError('An unrelated region changed')
    archive=out/'lid-layer.npz'
    np.savez_compressed(archive,ids=ids,base=p[ids],delta=delta,face_ids=faces,ring_fixed=boundary)
    info=dict(person='F01',version='DV01-06',source_version='DV01-05',poses=['Standing','A'],
              source_commit=BASE_COMMIT,source_blend_sha256=SOURCE_SHA256,workflow_commit=GUIDE_COMMIT,
              unit='mm',mesh='Body',index_origin=0,candidate='D',pre_edit_arrays_sha256=PRE_EDIT,
              layer_code_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              layer_file_sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),
              upper_arc_C_sha256=digest(c),displacement_D_sha256=digest(delta),
              post_edit_arrays_sha256={'Body':digest(q),'Body_A':digest(a)},
              poses_fixed_region_identical=True,indices=len(ids),touching_triangles=len(faces),
              boundary_vertices=len(boundary),outer_control_count=int(np.count_nonzero((c!=delta).any(axis=1))),
              max_outer_relaxation_mm=float(np.max(delta[:,2]-c[:,2])),
              minimum_displacement_mm=delta.min(axis=0).tolist(),maximum_displacement_mm=delta.max(axis=0).tolist())
    (out/'lid-layer.json').write_text(json.dumps(info,indent=2)+'\n')
    print('Lateral lid layer D',len(ids),'vertices',len(faces),'triangles',len(boundary),'fixed boundary')
    return q,a
