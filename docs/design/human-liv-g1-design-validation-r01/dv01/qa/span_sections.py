"""Extra DV01 cuts in the same world coordinates across revisions, separate for all layers.

Usage: span_sections.py <build-cache> <work> M01 r07
The horizontal cache is disposable and the vertical curves can be published.
The evaluated geometry comes from a fresh process reading study.blend.
"""
import argparse
import hashlib
from pathlib import Path
import numpy as np
from layer_replay import DV,meta,readj,digest,coords
from cut import Mesh,plane,json_save

PLAN=DV/'qa/surface'
SHIFT=0.00073


def geometry(cache,d,frame,name):
    info=d['frames'][str(frame)][name]
    p=cache/d['revision']/d['person']/'meshes'/info['cache']
    with np.load(p,allow_pickle=False) as f:
        v,t=f['v'],f['t']
    assert np.isfinite(v).all() and v.dtype==np.float64 and t.dtype==np.int32
    assert len(v)==info['vertices'] and len(t)==info['triangles']
    h=hashlib.sha256()
    h.update(np.ascontiguousarray(np.rint(v*10000),dtype='<i4'))
    h.update(np.ascontiguousarray(t,dtype='<i4'))
    assert h.hexdigest()==info['geometry_sha256']
    return v,t


def unpack(archive,key):
    p=archive[key]
    assert p.shape[1:]==(2,)
    if not len(p):
        return []
    breaks=np.flatnonzero(np.isnan(p[:,0]))
    result=[]
    start=0
    for end in breaks:
        assert end-start>=3
        result.append(p[start:end])
        start=end+1
    assert start==len(p)
    return result


def pack(chains):
    if not chains:
        return np.zeros((0,2))
    return np.vstack([np.vstack([q,[np.nan,np.nan]]) for q in chains])


def slice_axis(mesh,z,center_xy=(0.,0.)):
    # A single full orthonormal basis per direction saves re-evaluating a
    # 1.6M triangle projection for each parallel plane.
    pl=plane('probe','probe','probe',(*center_xy,z))
    loops,extra=mesh.lines(pl)
    if extra!=0.:
        raise ValueError(('Plane hit a vertex. Revise both cuts explicitly.',pl,extra))
    return pack(loops)


def extract(v,t,d,frame,name):
    zmin,zmax=v[:,2].min(),v[:,2].max()
    h={}
    if not name.startswith('Eye.'):
        mesh=Mesh(v,t)
        for index in range(d['z_count']):
            z=round(d['z_start_mm']+d['z_step_mm']*index,2)
            if zmin<=z<=zmax:
                h[str(index)]=slice_axis(mesh,z)
        del mesh
    g=d['frames'][str(frame)]['sections']
    vertical={}
    normals={tuple(a['n']) for a in g.values()}
    for normal in sorted(normals):
        group=[(key,a) for key,a in g.items() if tuple(a['n'])==normal]
        ax=group[0][1]
        mat=np.array([ax['u'],ax['v'],normal])
        assert np.allclose(mat@mat.T,np.eye(3)) and np.isclose(np.linalg.det(mat),1.)
        transformed=np.ascontiguousarray(v@mat.T)
        a,b=transformed[:,2].min(),transformed[:,2].max()
        mesh=Mesh(transformed,t)
        for key,pl in group:
            assert pl['u']==ax['u'] and pl['v']==ax['v']
            x,y,z=mat@pl['center']
            z+=SHIFT
            if a<=z<=b:
                vertical[key]=slice_axis(mesh,z,(x,y))
        del mesh,transformed
    return h,vertical


def store(file,values):
    np.savez_compressed(file,**values)
    counts=dict(planes=len(values),nonempty=sum(bool(len(a)) for a in values.values()),
                loops=sum(int(np.isnan(a[:,0]).sum()) for a in values.values()))
    with np.load(file,allow_pickle=False) as raw:
        assert set(raw.files)==set(values)
        for k in values:
            recover=unpack(raw,k)
            assert np.array_equal(pack(recover),values[k],equal_nan=True)
    return dict(**counts,file=file.name,sha256=digest(file))


def write(cache,work,pid,rev):
    d=meta(pid,rev)
    ref=PLAN/(pid+'-plan.json')
    contract=readj(ref)
    assert d['cameras_sha256']==contract['cameras_sha256']
    if rev=='r07':
        assert d['blend_sha256']==contract['study_sha256']
    dest=work/pid/rev
    dest.mkdir(parents=True,exist_ok=True)
    index=dict(person=pid,revision=rev,study_sha256=d['blend_sha256'],plan_sha256=digest(ref),
               unit='mm',vertical_normal_shift_mm=SHIFT,frames={})
    for frame in (1,2):
        cases={}
        for name in sorted(d['frames'][str(frame)]):
            key=f'{frame}-{name}'
            v,t=geometry(cache,d,frame,name)
            h,obs=extract(v,t,contract,frame,name)
            record=dict(mesh=coords(v,t),
                        horizontal=store(dest/(key+'-horizontal.npz'),h),
                        vertical=store(dest/(key+'-vertical.npz'),obs))
            cases[name]=record
            print(pid,rev,key,len(h),len(obs),record['horizontal']['loops'],
                  record['vertical']['loops'],flush=True)
            del v,t,h,obs
        index['frames'][str(frame)]=cases
    json_save(dest/'sections.json',index)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('cache',type=Path)
    ap.add_argument('work',type=Path)
    ap.add_argument('person',choices=['M01','F01'])
    ap.add_argument('revision')
    opt=ap.parse_args()
    write(opt.cache,opt.work,opt.person,opt.revision)
