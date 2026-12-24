"""Track each origin through the same ordered edge IDs in both poses.

This is not the closest point or the next visible surface in a fixed plane.
No data are transported between individuals. Identify a plane section by its
R07 sample, then transport the very same convex combination to R08.
"""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from scipy.spatial import cKDTree
from span_sections import PLAN, SHIFT, DV, geometry, digest, meta, readj, json_save
from cut import table
from normal_field import compile_kernel, support


def unit(v):
    n=np.linalg.norm(v,axis=1)
    assert np.all(n>0)
    return v/n[:,None]


def angle(a,b):
    return np.degrees(np.arctan2(np.linalg.norm(np.cross(a,b),axis=1),(a*b).sum(axis=1)))


def measures(v,w,n0,n1):
    d=w-v
    norm=np.linalg.norm(d,axis=1)
    tilt=angle(n0,n1)
    id_=int(norm.argmax())
    turn=int(tilt.argmax())
    return dict(samples=len(v),different_xyz=int((norm!=0.).sum()),
                median_mm=np.median(norm),p95_mm=np.percentile(norm,95),max_mm=norm[id_],
                rms_mm=np.sqrt(np.mean(norm**2)),median_deg=np.median(tilt),
                p95_deg=np.percentile(tilt,95),max_deg=tilt[turn],peak_xyz_id=id_,peak_turn_id=turn)


def triangles(v,w,t):
    ratio=[]
    angles=[]
    for start in range(0,len(t),80000):
        sub=t[start:start+80000]
        def vector(mesh):
            p,q,r=mesh[sub].transpose(1,0,2)
            return np.cross(q-p,r-p)
        a=vector(v)
        b=vector(w)
        ratio.append(np.linalg.norm(b,axis=1)/np.linalg.norm(a,axis=1))
        angles.append(angle(a,b))
    ratio=np.concatenate(ratio)
    angles=np.concatenate(angles)
    assert np.isfinite(ratio).all()
    return dict(triangles=len(t),area_min=ratio.min(),area_max=ratio.max(),
                area_min_id=int(np.argmin(ratio)),area_max_id=int(np.argmax(ratio)),
                triangle_angle_max_deg=angles.max(),triangle_angle_peak_id=int(np.argmax(angles)),
                normal_change_over_90=int((angles>90).sum()),zero_area=int((ratio==0).sum()))


def transport(v,w,t,n0,n1,planes,raw):
    # One edge in the descending direction for each crossed, consistently
    # oriented triangle gives each geometric crossing exactly once.
    steps=sorted(set(tuple(a['n']) for a in planes.values()))
    for normal in steps:
        axis=np.asarray(normal)
        so=v@axis
        dz=so[t]
        low=dz.min(axis=1)
        high=dz.max(axis=1)
        del dz
        for name in sorted(raw.files):
            pl=planes[name]
            if tuple(pl['n'])!=normal:
                continue
            base=raw[name]
            mask=np.isfinite(base[:,0])
            if not mask.any():
                continue
            z=pl['center']@axis+SHIFT
            tri=t[(low<z)&(high>z)]
            app=so[tri]>z
            cross=app&~np.roll(app,-1,axis=1)
            assert np.all(cross.sum(axis=1)==1) and len(tri)==int(mask.sum())
            i,j=np.where(cross)
            a=tri[i,j]
            b=tri[i,(j+1)%3]
            weight=(z-so[a])/(so[b]-so[a])
            assert weight.min()>=0 and weight.max()<=1
            basis=np.asarray([pl['u'],pl['v'],axis])
            scale=weight[:,None]
            def mix(x):
                return x[a]+(x[b]-x[a])*scale
            p=mix(v)
            q=mix(w)
            old=unit(mix(n0))
            new=unit(mix(n1))
            fixed=pl['center']+axis*SHIFT
            local=(p-fixed)@basis.T
            error,ids=cKDTree(local[:,:2]).query(base[mask])
            assert len(np.unique(ids))==len(ids) and np.max(error)<1.e-7
            restrict=np.all(abs(local[:,:2])<=[pl['half_u'],pl['half_z']],axis=1)
            if not restrict.any():
                continue
            rows=ids[restrict[ids]]
            stats=measures(*(arr[rows] for arr in (p,q,old,new)))
            for key in ('peak_xyz_id','peak_turn_id'):
                peak=rows[stats.pop(key)]
                prefix=key.removesuffix('_id')
                stats[prefix+'_vertex_A']=int(a[peak])
                stats[prefix+'_vertex_B']=int(b[peak])
                stats[prefix+'_B_weight']=weight[peak]
                stats[prefix+'_u']=local[peak,0]
                stats[prefix+'_v']=local[peak,1]
            archive=np.full((len(base),9),np.nan)
            diff=(q-p)@basis.T
            archive[mask]=np.c_[diff,old@basis.T,new@basis.T][ids]
            yield name,archive,dict(max_transfer_residual_mm=error.max(),**stats)


def check_lengths(pid,roots,frames):
    d0,d1=[readj(p/'landmarks.json') for p in roots]
    assert d0['joints']==d1['joints'] and d0['joints_A']==d1['joints_A']
    assert all(d0['face']['pupil_screen_'+k]==d1['face']['pupil_screen_'+k] for k in ['left','right'])
    parts={}
    for f in frames:
        a,b=[readj(p/'measure/dimensions.json')['frames'][f] for p in roots]
        eq={name:a['bands'][name]==b['bands'][name] for name in a['bands']}
        assert all(eq[k] for k in ('foot_L','foot_R','ground2_L','ground2_R'))
        assert a['bands']['full']['z_mm']==b['bands']['full']['z_mm']
        def summary(y):
            return dict(area_cm2=y['area_cm2'],volume_cm3=y['signed_volume_cm3'],height_mm=y['bands']['full']['z_mm'],
                        head_height_mm=y['vertical_chin_to_vertex_mm'],head_count=y['heads'])
        parts[f]=dict(a=summary(a),b=summary(b),bands_equal=eq)
    return dict(person=pid,same_joint_markers=True,same_pupil_markers=True,
                lengths_equal=digest(roots[0]/'measure/lengths.csv')==digest(roots[1]/'measure/lengths.csv'),
                frames=parts)


def run(cache,folder,out,pid,k):
    data=readj(folder/pid/'trace-index.json')
    plan=readj(PLAN/(pid+'-plan.json'))
    assert data['plan']==digest(PLAN/(pid+'-plan.json'))
    revisions=[data['a'],data['b']]
    docs=[meta(pid,rev) for rev in revisions]
    assert docs[0]['cameras_sha256']==docs[1]['cameras_sha256']==plan['cameras_sha256']
    roots=[DV/pid/rev for rev in revisions]
    assert digest(folder/pid/revisions[0]/'sections.json')==data['inputs'][0]
    reg=check_lengths(pid,roots,docs[0]['frames'])
    reg['source']=[a['source_sha256'] for a in docs]
    reg['study']=[a['blend_sha256'] for a in docs]
    reg['revisions']=revisions
    reg['plan']=data['plan']
    reg['cameras']=docs[0]['cameras_sha256']
    table0=[]
    table1=[]
    arrays={}
    for f,step in docs[0]['frames'].items():
        assert step.keys()==docs[1]['frames'][f].keys()
        for name in sorted(step):
            v,t=geometry(cache,docs[0],int(f),name)
            w,tw=geometry(cache,docs[1],int(f),name)
            assert v.shape==w.shape and np.array_equal(t,tw)
            if name.startswith('Eye.'):
                assert np.array_equal(v,w)
            _,n0,_=support(k,v,t)
            _,n1,_=support(k,w,t)
            key=dict(person=pid,frame=f,layer=name)
            overall=measures(v,w,n0,n1)
            table0.append({**key,**overall,**triangles(v,w,t)})
            source=folder/pid/revisions[0]
            path=source/(f+'-'+name+'-vertical.npz')
            info=readj(source/'sections.json')['frames'][f][name]
            assert digest(path)==info['vertical']['sha256']
            with np.load(path,allow_pickle=False) as raw:
                for section,points,stats in transport(v,w,t,n0,n1,plan['frames'][f]['sections'],raw):
                    id_=f+'_'+name+'_'+section
                    arrays[id_]=points
                    table1.append({**key,'section':section,'trace':id_,**stats})
            print(pid,f,name,len(table1),round(overall['max_mm'],3),round(overall['max_deg'],2),flush=True)
            del v,w,t,tw,n0,n1
    folder=out/pid
    folder.mkdir(exist_ok=True,parents=True)
    table(folder/'vertices.csv',table0)
    table(folder/'crossings.csv',table1)
    path=folder/'transport.npz'
    np.savez_compressed(path,**arrays)
    with np.load(path,allow_pickle=False) as arc:
        for key,ref in arrays.items():
            assert np.array_equal(arc[key],ref,equal_nan=True)
    reg.update(ordered_triangles_unchanged=True,eyes_bit_exact=True,
               all_layers_and_frames=len(table0),local_traces=len(table1),
               transport_columns=['delta_u','delta_v','delta_n','a_nu','a_nv','a_nn','b_nu','b_nv','b_nn'],
               fields_digest=digest(path),maximum_lookup_error_mm=max(r['max_transfer_residual_mm'] for r in table1))
    json_save(folder/'verification.json',reg)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('cache',type=Path)
    cli.add_argument('cuts',type=Path)
    cli.add_argument('dest',type=Path)
    cli.add_argument('people',nargs='+',choices=['M01','F01'])
    args=cli.parse_args()
    with TemporaryDirectory() as tmp:
        kernel=compile_kernel(tmp)
        for subject in args.people:
            run(args.cache,args.cuts,args.dest,subject,kernel)
