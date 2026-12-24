"""F01 DV01-08 | Integrate broad anatomical supports on a freshly generated F01.

No imported body, stored geometry, hand selection or other character enters
the build. Array digests pin the approved input and the inspected trial.
Supports are evaluated on the original shell and evaluated pose weights,
then transported to the A pose. All changes are local to existing vertex IDs.
"""
from pathlib import Path
import hashlib
import json
import numpy as np
import planes,limbs
from control8 import KEYS,validate
from outer_lid import digest

ROOT=Path(__file__).resolve().parent
ANCHORS=json.loads((ROOT/'anchors8.json').read_text())
BEFORE=ANCHORS['DV01-07']
AFTER=dict(BEFORE,**ANCHORS['DV01-08'])
OBJECTS=('Body','Bra','Briefs')
LAYERS={'H':'fd1','T/U/L':'bbskin','C':'bb'}
NATIVE='5bdfa4e31fb8d70f04607d3af65618dbe38f4b2c'
SOURCE='880ce86f0bad8ce0fd7167dd1d68c35c99b9e06169dba9ef4d2fb7a85a6f635b'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check(name,array,anchors):
    if digest(array)!=anchors[name]:
        raise ValueError(f'Unexpected DV01 F01 array or ordering: {name}')


def change(name,p,t,pose,transport,coefficients=None):
    validate(coefficients)
    q=p.copy()
    b=pose.copy()
    if name=='Body':
        i,d=planes.apply(p,coefficients)
        q[i]+=d
        b[i]+=d
    j,d,e=limbs.apply(p,pose,t,name,transport[name],
                      transport.get(name+'_binding'),coefficients)
    if name=='Body' and np.intersect1d(i,j,assume_unique=True).size:
        raise ValueError('Unexpected overlap between head and shoulder supports')
    q[j]+=d
    b[j]+=e
    return q,b


def normals(p,t):
    v0,v1,v2=p[t].transpose(1,0,2)
    raw=np.cross(v1-v0,v2-v0)
    mag=np.linalg.norm(raw,axis=1)
    return raw/mag[:,None],mag


def boundary(p,q,t,fi,ring):
    # Ring vertices are fixed. All triangles meeting a ring vertex are
    # retained, so neighbouring fixed triangles also enter the report.
    touch=np.zeros(len(p),bool)
    touch[ring]=True
    ti=t[touch[t].any(axis=1)]
    a,_=normals(p,ti)
    b,_=normals(q,ti)
    turn=np.rad2deg(np.arccos(np.clip((a*b).sum(axis=1),-1.,1.)))
    h=t[fi]
    a,m=normals(p,h)
    b,n=normals(q,h)
    dot=(a*b).sum(axis=1)
    ratio=n/m
    if not np.all(dot>0.) or not np.isfinite(ratio).all():
        raise ArithmeticError('Face reversal or degenerate face')
    return dict(minimum_normal_dot=float(dot.min()),
                area_ratio_min_max=[float(ratio.min()),float(ratio.max())],
                ring_neighbours=len(ti),
                ring_angle_change_deg_p50_p95_max=np.percentile(turn,[50,95,100]).tolist())


def restore(name,suffix,q,records):
    tag=name+suffix
    p=q.copy()
    p[records[name+'_ids']]-=records[tag+'_delta']
    # Correct only individual IEEE-754 subtraction round-off if needed.
    p[records[tag+'_round_ids']]=records[tag+'_round_values']
    check(tag,p,BEFORE)
    return p


def record(name,p,t,a,q,b,records):
    check(name,p,BEFORE)
    check(name+'_T',t,BEFORE)
    check(name+'_A',a,BEFORE)
    changed=np.any(p!=q,axis=1)|np.any(a!=b,axis=1)
    ids=np.flatnonzero(changed)
    fi=np.flatnonzero(changed[t].any(axis=1))
    ring=np.unique(t[fi])
    ring=ring[~changed[ring]]
    records[name+'_ids']=ids.astype('i4')
    records[name+'_faces']=fi.astype('i4')
    records[name+'_ring']=ring.astype('i4')
    results=dict(vertices=len(p),indices=len(ids),fixed_vertices=len(p)-len(ids),
                 touching_triangles=len(fi),ring_vertices=len(ring))
    for suffix,before,after in (('',p,q),('_A',a,b)):
        tag=name+suffix
        check(tag,after,AFTER)
        delta=after[ids]-before[ids]
        correct=ids[((after[ids]-delta)!=before[ids]).any(axis=1)]
        records[tag+'_delta']=delta
        records[tag+'_round_ids']=correct.astype('i4')
        records[tag+'_round_values']=before[correct]
        if not (np.array_equal(before[ids]+delta,after[ids])
                and np.array_equal(before[~changed],after[~changed])
                and np.array_equal(before,restore(name,suffix,after,records))):
            raise ValueError('Delta cannot reproduce exact input and output')
        stat=boundary(before,after,t,fi,ring)
        stat.update(round_rows=len(correct),unchanged_ring=True,
                    delta_sha256=digest(delta),
                    delta_mm_max=float(np.linalg.norm(delta,axis=1).max()))
        results['standing' if not suffix else 'A']=stat
    return results


def integrate(out,p,t,pose,clothes,transport):
    data={}
    stats={}
    q,b=change('Body',p,t,pose,transport)
    stats['Body']=record('Body',p,t,pose,q,b,data)
    final={}
    for name,(v,f,m,a,tone) in clothes.items():
        v1,a1=change(name,v,f,a,transport)
        stats[name]=record(name,v,f,a,v1,a1,data)
        final[name]=(v1,f,m,a1,tone)
    archive=out/'support-layer.npz'
    np.savez_compressed(archive,**data)
    code={key:sha(ROOT/key) for key in ('control8.py','planes.py','limbs.py',
          'garments.py','integration.py','anchors8.json')}
    info=dict(person='F01',version='DV01-08',source_version='DV01-07',
              reference_commit=NATIVE,reference_blend_sha256=SOURCE,
              inspected_trials=LAYERS,mesh_order_preserved=True,
              poses=['Standing','A'],index_origin=0,unit='mm',
              coefficient={k:1. for k in KEYS},
              code_sha256=code,layer_file_sha256=sha(archive),objects=stats)
    (out/'support-layer.json').write_text(json.dumps(info,indent=2)+'\n')
    return q,b,final


def check_archive(path):
    with np.load(path,allow_pickle=False) as f:
        if set(f)!=set(AFTER):
            raise ValueError('Unexpected surface file entries')
        for tag,array in f.items():
            check(tag,array,AFTER)
    print('All native arrays match the inspected trial, including both eyes, materials and pose')
