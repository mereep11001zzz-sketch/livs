"""Cut the two F01 pairs at each other's original X, without remapping any point."""
import argparse
from pathlib import Path
import numpy as np
from layer_replay import DV, meta, load, readj, digest
from cut import Plane, Mesh, json_save, table, bounds


def at(loops,col,z):
    # Half-open line intersection in local coordinates. From the facial front (+Y).
    front=[]
    for loop in loops:
        a=loop.astype(float)
        b=np.roll(a,-1,axis=0)
        flags=(a[:,col]>z)!=(b[:,col]>z)
        a,b=a[flags],b[flags]
        t=(z-a[:,col])/(b[:,col]-a[:,col])
        front.extend(a[:,1-col]+t*(b[:,1-col]-a[:,1-col]))
    assert front
    return float(max(front))


def extract(work,out):
    revisions=('r06','r07')
    target='F01'
    codes=['S_ala_R','S_ala_L']
    grids=['H07','H08']
    info={}
    ref={}
    strips={}
    for rv in revisions:
        rec=meta(target,rv)
        info[rv]=rec
        b=DV/target/rv/'measure/sections-1'
        index=readj(b.with_suffix('.json'))
        assert index['body_geometry_sha256']==rec['frames']['1']['Body']['geometry_sha256']
        ref[rv]={p['id']:p for p in index['planes'] if p['id'] in codes+grids}
        with np.load(b.with_suffix('.npz'),allow_pickle=False) as z:
            strips[rv]={k:[z[k+'__'+str(j)] for j in range(ref[rv][k]['loops'])] for k in codes+grids}
    for h in grids:
        assert all(ref['r06'][h][k]==ref['r07'][h][k] for k in ('center','u','v','normal'))
    fixed={}
    records=[]
    figures=[]
    for rv in revisions:
        mesh=Mesh(*load(work,info[rv],1))
        for use in revisions:
            for k in codes:
                proto=ref[use][k]
                basis=np.array([proto[w] for w in ('u','v','normal')],float)
                assert proto['perturbation_mm']==0 and np.array_equal(basis,np.eye(3)[[1,2,0]])
                center=np.array(proto['center'])
                pl=Plane(k,proto['title'],proto['region'],center,basis,proto['definition'],center,True)
                arr,off=mesh.lines(pl)
                assert len(arr)>0 and off==0
                x=center[0]
                if rv==use:
                    # The source plane must be reproducible at the registered centre itself.
                    assert len(arr)==len(strips[rv][k])
                    for loop,prior in zip(arr,strips[rv][k],strict=True):
                        assert np.array_equal(loop.astype('<f4'),prior)
                else:
                    labels=[]
                    for j,loop in enumerate(arr):
                        key=f'{rv}_at_{use}_{k}_{j}'
                        fixed[key]=loop.astype('<f4')
                        labels.append(dict(key=key,perimeter=bounds(loop)[2],n=len(loop)))
                    figures.append(dict(model=rv,fixed_by=use,id=k,center=center.tolist(),curves=labels))
                for h in grids:
                    z=ref[rv][h]['center'][2]
                    # YZ versus XY independently intersected with the plane through X and Z.
                    y=at(arr,1,z)
                    cross=at(strips[rv][h],0,x)
                    assert abs(y-cross)<.0003,(rv,use,k,h,y,cross)
                    records.append(dict(person=target,pose=1,shape=rv,plane_from=use,side=k[-1],plane=k,
                                        cross=h,x_mm=x,z_mm=z,y_mm=y,through_xy_mm=cross,difference_mm=y-cross))
        del mesh
    result=[]
    for k in codes:
        for h in grids:
            def get(shape,plane):
                return next(q for q in records if q['plane']==k and q['cross']==h
                            and q['shape']==shape and q['plane_from']==plane)
            a,b=get('r06','r06'),get('r07','r07')
            result.append(dict(plane=k,height=h,x06_mm=a['x_mm'],x07_mm=b['x_mm'],z_mm=a['z_mm'],
                               tracked_dy_mm=b['y_mm']-a['y_mm'],
                               at_x06_dy_mm=get('r07','r06')['y_mm']-a['y_mm'],
                               at_x07_dy_mm=b['y_mm']-get('r06','r07')['y_mm']))
    audit=DV/'qa/section-delta-r06-r07.json'
    witness=readj(audit)
    assert tuple(witness['order'])==revisions
    checks=next(s['sagittal_crossings'] for s in witness['studies']
                if s['person']==target and s['frame']==1)
    assert len(checks)==4 and len(records)==16
    for q in records:
        a=next(row for row in checks if row['moving_section']==q['plane'] and row['plane']==q['cross'])
        r,c=[revisions.index(q[key]) for key in ('shape','plane_from')]
        assert a['x_mm'][c]==q['x_mm'] and a['z_mm']==q['z_mm']
        q['independent_y_mm']=a['y_mm_by_revision_then_x'][r][c]
        q['independent_error_mm']=abs(q['independent_y_mm']-q['y_mm'])
        assert q['independent_error_mm']<.0003
    out.mkdir(parents=True,exist_ok=True)
    table(out/'checks.csv',records)
    table(out/'differences.csv',result)
    np.savez_compressed(out/'curves.npz',**fixed)
    report=dict(person=target,frame=1,unit='mm',revisions=list(revisions),
                hashes={r:info[r]['blend_sha256'] for r in revisions},
                curves_sha256=digest(out/'curves.npz'),figures=figures,
                original_planes_repeat_exactly=4,intersections=len(records),
                independent_table_sha256=digest(audit),
                max_error_vs_independent_mm=max(row['independent_error_mm'] for row in records),
                max_abs_cross_plane_error_mm=max(abs(row['difference_mm']) for row in records),
                scope='Measured front Y only. A moving landmark and a fixed spatial section answer different questions.')
    json_save(out/'meta.json',report)
    for row in result:print(row)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('work',type=Path)
    p.add_argument('dest',type=Path)
    args=p.parse_args()
    extract(args.work,args.dest)
