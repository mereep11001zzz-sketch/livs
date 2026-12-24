"""Verify local changes on *evaluated* physical surfaces from the fixed Blender cameras' study.
Transfers only to an exact, ordered, signed Body. All other targets are rejected.
The recipe and source.blend remain the authority for materials and editable shape keys.
"""
import argparse
from pathlib import Path
import sys
from hashlib import sha256
import numpy as np

DV=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(DV/'shared'))
from identity import digest,readj
from cut import json_save,table


def data_hash(a,dtype):
    return sha256(np.ascontiguousarray(a,dtype=dtype)).hexdigest()


def coords(v,t):
    if v.ndim!=2 or v.shape[1:]!=(3,) or t.ndim!=2 or t.shape[1:]!=(3,):
        raise ValueError('Invalid dimensionality')
    return dict(vertices=len(v),triangles=len(t),coordinates_mm_sha256=data_hash(v,'<f8'),
                ordered_triangles_sha256=data_hash(t,'<i4'))


def load(cache,d,frame):
    rec=d['frames'][str(frame)]['Body']
    with np.load(cache/d['revision']/d['person']/'meshes'/rec['cache'],allow_pickle=False) as f:
        v,t=f['v'],f['t']
    assert np.isfinite(v).all() and t.dtype==np.int32 and v.dtype==np.float64
    c=sha256()
    c.update(np.ascontiguousarray(np.rint(v*10000),dtype='<i4'))
    c.update(np.ascontiguousarray(t,dtype='<i4'))
    assert c.hexdigest()==rec['geometry_sha256']
    return v,t


def apply(v,t,idx,delta,before,after):
    if coords(v,t)!=before:
        raise ValueError('Wrong topology, order, pose or base coordinates')
    if (idx.ndim!=1 or idx.dtype.kind not in 'iu' or len(idx)<1 or delta.shape!=(len(idx),3)
            or not np.isfinite(delta).all() or not np.all(idx[1:]>idx[:-1])
            or idx[0]<0 or idx[-1]>=len(v)):
        raise ValueError('Invalid correspondence')
    out=v.copy()
    out[idx]+=delta
    if coords(out,t)!=after:
        raise ValueError('Recomposed surface does not match the target')
    return out


def selection(pid,before,after,v):
    x,y,z=v.T
    a=np.abs(x)
    # Independent spatial guards on the pre-edit surface. Use the bounds of
    # the recorded controls and additionally verify the permitted axes.
    if (before,after,pid)==('r06','r07','F01'):
        return {'alar_return':(a>13.5)&(a<29.84)&(y>119)&(z>1528)&(z<1550)}
    if (before,after,pid)==('r06','r07','M01'):
        return {'lower_lid_to_cheek':(a>14)&(a<61)&(y>102)&(z>1655)&(z<1687)}
    if (before,after,pid)==('r05','r06','M01'):
        return {'glabella_to_orbit':(a<34)&(y>136.8)&(z>1677)&(z<1733)}
    if (before,after,pid)==('r05','r06','F01'):
        return {'upper_lateral_lid':(a>38)&(a<61)&(y>89)&(z>1571)&(z<1600)}
    if (before,after,pid)==('r04','r05','F01'):
        return {
            'occiput_neck':(a<57)&(y<-10)&(abs(z-1543)<14),
            'palpebral_support':(a>5)&(a<57)&(y>99)&(z>1552)&(z<1604),
            'free_lobule':(a>63)&(a<89)&(y>-14)&(y<26)&(z>1511)&(z<1555)}
    raise ValueError('No verified support contract for this pair')


def meta(pid,rv):
    p=DV/pid/rv
    m=readj(p/'readback.json')
    assert m['person']==pid and m['revision']==rv
    assert m['blend_sha256']==digest(p/'study.blend')
    assert m['cameras_sha256']==digest(p/'cameras.json')
    a=readj(p/'audit.json')
    b=readj(p/'source-audit.json')
    assert b['sha256']==m['source_sha256'] and a['sha256']==m['blend_sha256']
    assert a['status']==b['status']=='no_findings_in_scope'
    return m


def against(pid,before,after,cache,dest):
    dest.mkdir(exist_ok=True,parents=True)
    old,new=[meta(pid,rv) for rv in (before,after)]
    assert old['cameras_sha256']==new['cameras_sha256']
    base=dict(person=pid,base=before,target=after,unit='mm',object='Body',
              base_source_sha256=old['source_sha256'],target_source_sha256=new['source_sha256'],
              base_study_sha256=old['blend_sha256'],target_study_sha256=new['blend_sha256'],
              cameras_sha256=old['cameras_sha256'],frames={})
    empty=[]
    blocks={}
    rows=[]
    name=f'{pid}-{before}-{after}'
    patches=dest/(name+'.npz')
    for i in [1,2]:
        frame=str(i)
        objects=old['frames'][frame]
        assert set(objects)==set(new['frames'][frame])
        other={k:r['geometry_sha256'] for k,r in objects.items() if k!='Body'}
        assert other=={k:r['geometry_sha256'] for k,r in new['frames'][frame].items() if k!='Body'}
        v,t=load(cache,old,i)
        w,u=load(cache,new,i)
        rec=dict(before=coords(v,t),after=coords(w,u),matching_other_geometry_sha256=other)
        base['frames'][frame]=rec
        if len(v)!=len(w) or not np.array_equal(t,u):
            if (pid,before,after)!=('M01','r04','r05'):
                raise ValueError('Topology changed. A new mapping must be reviewed.')
            rec.update(index_transfer='refused',method='Re-extract via M01/portrait.py and compare non-local patches by location and connectivity')
            proof=readj(DV/'M01'/'inspect-change.json')
            assert proof['previous']['sha256']==old['blend_sha256']
            assert proof['current']['sha256'] in (new['source_sha256'],new['blend_sha256'])
            assert proof['match_outside']
            rec['checked_unchanged_vertices']=proof['previous']['poses'][frame]['Body']['vertex_count']
            rec['independent_correspondence_hash']=digest(DV/'M01'/'inspect-change.json')
            empty.append(frame)
            continue
        supports=selection(pid,before,after,v)
        idx=np.flatnonzero(np.any(w!=v,axis=1)).astype('<i4')
        delta=w[idx]-v[idx]
        if (before,after) in (('r05','r06'),('r06','r07')):
            locked=[0,2] if pid=='M01' else ([0] if after=='r06' else [2])
            assert np.all(delta[:,locked]==0.)
            rec['locked_axes']=['XYZ'[k] for k in locked]
        active=sum(a[idx].astype('i1') for a in supports.values())
        assert len(idx)>0 and (active==1).all()
        rec['changed_vertices']=len(idx)
        rec['unchanged_vertices']=len(v)-len(idx)
        rec['index_transfer']='exact matching signed input only'
        for part,mask in supports.items():
            take=idx[mask[idx]]
            assert len(take)>0
            d=w[take]-v[take]
            q=np.linalg.norm(d,axis=1)
            lo,hi=v[take].min(axis=0),v[take].max(axis=0)
            rows.append(dict(person=pid,base=before,target=after,frame=frame,part=part,
                             vertices=len(take),affected_faces=int(np.isin(t,take).any(axis=1).sum()),
                             min_x=lo[0],min_y=lo[1],min_z=lo[2],max_x=hi[0],max_y=hi[1],max_z=hi[2],
                             median_norm_mm=float(np.median(q)),p95_norm_mm=float(np.percentile(q,95)),
                             max_norm_mm=float(q.max()),max_vertex_id=int(take[np.argmax(q)])))
        blocks['id'+frame]=idx
        blocks['delta_mm'+frame]=delta
    if empty:
        assert len(empty)==2 and not rows and not patches.exists()
        base['transfer']='No per-index data exported for re-topologized surfaces. Use the original generating recipe.'
    else:
        assert len(rows)>0
        table(dest/(name+'.csv'),rows)
        np.savez_compressed(patches,**blocks)
        base['delta_sha256']=digest(patches)
        base['transfer']='Signed study coordinates only. Material slots, per-vertex tones and rigging are not contained in this displacement.'
        base['same_local_delta_in_two_poses']=all(np.array_equal(blocks[k+'1'],blocks[k+'2']) for k in ('id','delta_mm'))
        with np.load(patches,allow_pickle=False) as f:
            for i in (1,2):
                frame=str(i)
                rec=base['frames'][frame]
                v,t=load(cache,old,i)
                w,u=load(cache,new,i)
                idx,delta=f['id'+frame],f['delta_mm'+frame]
                def check(a,b,vertices=idx,step=delta):
                    return apply(a,b,vertices,step,rec['before'],rec['after'])
                restored=check(v,t)
                assert np.array_equal(restored,w)
                rec['max_restored_mm']=float(np.max(np.linalg.norm(restored-w,axis=1)))
                rec['rejected']=[]
                for what in ['changed_stature','changed_width','swapped_face_order','reversed_winding',
                             'wrong_pose','permuted_ids','truncated_delta','changed_delta','already_applied']:
                    a,b,j,d=v,t,idx,delta
                    if what in ('changed_stature','changed_width'):
                        a=v.copy()
                        a[:,2 if what=='changed_stature' else 0]*=1.01
                    if what=='swapped_face_order':
                        b=t.copy()
                        b[[0,1]]=t[[1,0]]
                    if what=='reversed_winding':
                        b=t.copy()
                        b[0]=b[0,::-1]
                    if what=='wrong_pose':a,b=load(cache,old,3-i)
                    if what=='permuted_ids':j=idx[::-1]
                    if what=='truncated_delta':d=delta[:-1]
                    if what=='changed_delta':d=delta.copy();d[0,0]+=.1
                    if what=='already_applied':a=w
                    try:check(a,b,j,d)
                    except ValueError:rec['rejected'].append(what)
                    else:raise AssertionError('Unsafe transfer: '+what)
    json_save(dest/(name+'.json'),base)
    print(name,base['transfer'],[(k,d.get('changed_vertices'),len(d.get('rejected',[]))) for k,d in base['frames'].items()],flush=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('cache',type=Path,help='Build root with revision/person/meshes as collected by studio.py')
    ap.add_argument('out',type=Path)
    ap.add_argument('before')
    ap.add_argument('after')
    ap.add_argument('people',nargs='+',choices=('M01','F01'))
    a=ap.parse_args()
    for who in a.people:against(who,a.before,a.after,a.cache,a.out)
