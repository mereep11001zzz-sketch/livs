"""Validate a saved local sculpt from its *exact* millimetre source."""
from pathlib import Path
import argparse,hashlib,json,csv
import numpy as np
from scipy.spatial import cKDTree
from PIL import Image
from fold import edit,SOURCE,CAMERA


def digest(a):
    return hashlib.sha256(np.ascontiguousarray(a)).hexdigest()


def sha(f):
    with f.open('rb') as s:
        return hashlib.file_digest(s,'sha256').hexdigest()


def pixels(f):
    return np.asarray(Image.open(f).convert('L')).astype(float)


def require_base(p,t):
    if (digest(p)!='89e2d7e996e38fc1618f921963aaf803c31af1c520c40ec6d60cd561b40cd607' or
        digest(t)!='71898fbb80e10aa2af90d7413cda94890f790640d2fde1286f12565182b3f23f'):
        raise ValueError('local layer does not match DV01-06')


def void(p):
    a=np.abs(p[:,0])-9.68
    depth=p[:,1]-16.82-124.31
    height=p[:,2]-1532.82-.197*a+.025*a*a
    u=.531*depth+.847*height
    v=-.847*depth+.531*height
    return (np.sqrt((a/4.21)**2+(u/2.36)**2+(v/5.79)**2)-1)*2.68


def project(p,cam):
    delta=p-np.array(cam['center_mm'])
    u,v,w=np.asarray(cam['uvw'])
    factor=400./cam['width_mm']*cam['d_mm']/(cam['d_mm']-w@delta)
    return [174.5+float(u@delta)*factor,161.-float(v@delta)*factor]


def width(path):
    d=np.load(path/'depth.npz',allow_pickle=False)
    u,v=d['u'],d['v']
    t=np.abs(np.degrees(d['tangent']))
    rows=[]
    for y in np.arange(205.,212.01,.5):
        j=abs(v-y).argmin()
        for side,og,sgn in [('left',158.,-1),('right',191.,1)]:
            choose=np.flatnonzero(((u-og)*sgn>=0)&((u-og)*sgn<=16))
            if sgn<0:choose=choose[::-1]
            a=t[j,choose]
            peak=int(np.argmax(a))
            k=choose[peak]
            pts=choose[peak:]
            x=u[pts]
            slope=t[j,pts]
            bottom=int(slope.argmin())
            half=(slope[0]+slope[bottom])*.5
            def cross(level):
                hits=np.flatnonzero(slope<=level)
                if not len(hits) or hits[0]==0:return np.nan
                h=int(hits[0])
                return np.interp(level,slope[h-1:h+1][::-1],x[h-1:h+1][::-1])
            end30=cross(30.)
            endhalf=cross(half)
            rows.append([path.name,y,side,x[0],slope[0],x[bottom],slope[bottom],end30,abs(end30-x[0]),endhalf,abs(endhalf-x[0])])
    return rows


def main(cfg):
    folder=Path(__file__).resolve().parent
    design=cfg.f01.parents[2]
    register=design/'human-liv-baseline-r03/approved-F01-face-crop.png'
    adopted=design/'human-liv-adult-reference-r02/original-concept.png'
    rev05=cfg.f01/'r05'
    rev06=cfg.f01/'r06'
    refs=[register,adopted,rev05/'renders/1-art_head.png',rev06/'renders/1-art_head.png',cfg.f01/'source.blend',rev06/'landmarks.json',rev06/'cameras.json']
    out=dict(schema=1,frame=1,base_rev='DV01-06',base_git='442fc1b0aee7c2295f0d8d1ac87682349a536a7a',
             rule_git='c1b1441af01cd99132f0c20ef6b378e98c1b6209',inputs={str(r.relative_to(design)):sha(r) for r in refs},unit='mm')
    assert sha(refs[4])==SOURCE and sha(refs[6])==sha(rev05/'cameras.json')==CAMERA
    assert sha(register)=='da571c5d3f246020a02de73895dfc4aed28a6994163293010db9095416f8d440'
    assert sha(adopted)=='05b9cbf0f7fe3800391164b5f7e7bda09ecb2ceabfada7e6269815d40debeed6'
    ref5,ref6=map(pixels,refs[2:4])
    image_slice=np.s_[600:635,390:610]
    baseline=np.abs(ref5-ref6)[image_slice]
    out['past_check']=dict(window='x390..609 y600..634 inclusive',pixels=baseline.size,max_abs_luma=float(baseline.max()),mean_abs_luma=float(baseline.mean()))
    arrays=[np.asarray(Image.open(r).convert('RGBA'),np.int16)[image_slice] for r in refs[2:4]]
    out['past_check']['max_abs_rgba']=int(np.abs(arrays[0]-arrays[1]).max())
    cam=json.loads(refs[6].read_text())['art_head']
    marks=json.loads(refs[5].read_text())['face']
    data=np.load(cfg.native,allow_pickle=False)
    p,t=data['Body'],data['Body_T']
    require_base(p,t)
    out['body_sha256']=digest(p)
    out['faces_sha256']=digest(t)
    if cfg.prior:
        # Previous revision only used to check the original discrepancy,
        # never as an input to the control field or reconstruction.
        prior=np.load(cfg.prior,allow_pickle=False)
        z=prior['Body']
        assert digest(prior['Body_T'])==digest(t)
        region=np.flatnonzero((abs(p[:,0])<45)&(p[:,1]>80)&(p[:,2]>1515)&(p[:,2]<1563))
        out['past_check']['local_vertices']=len(region)
        out['past_check']['max_abs_position_delta']=float(np.max(np.abs(z[region]-p[region])))
        assert np.array_equal(z[region],p[region])
    negatives=[]
    for label,pp,tt in [('scale_x',p*[1.01,1.,1.],t),('scale_z',p*[1.,1.,1.01],t),('index_rev',p[::-1],t),('face_cut',p,t[:-1])]:
        try:require_base(pp,tt)
        except ValueError:negatives.append(label)
        else:raise RuntimeError('unsupported source accepted')
    out['rejected']=negatives
    head=np.flatnonzero(p[:,2]>1460)
    tree=cKDTree(p[head])
    indices={}
    for key,point in marks.items():
        if key.startswith('pupil'):
            # Globe front pole of the selected eye, not a Body vertex.
            mesh=data['Eye.R' if key.endswith('left') else 'Eye.L']
            assert np.array_equal(mesh[0].round(5),point)
        else:
            dist,h=tree.query(point)
            assert dist<.00001, (key,dist)
            indices[key]=int(head[h])
    out['unchanged_eye_sha256']={key:digest(data[key]) for key in ['Eye.R','Eye.L']}
    base=np.load(folder/'base/depth.npz',allow_pickle=False)
    V,U=np.meshgrid(base['v'],base['u'],indexing='ij')
    roi=(U>=159)&(U<=190)&(V>=210)&(V<=216)
    out['region']='U159..190 V210..216; registered first-hit rays, not a segmented nostril mask'
    out['samples']=int(roi.sum())
    out['trials']={}
    from profile import generate
    v=(p*.001).astype(np.float32).astype(np.float64)*1000.
    assert digest(v)=='e8b01a2f3df7f8cdcd6c7a63765e23c2445932af702258a24b053f710e72d3d9'
    assert digest(t.astype(np.int32))=='ebccaf1cb927e91ae72dda80d6d91b5acf8b78a3bca3b9b31c4b668a32a6a603'
    out['native_matches_readback_f32']=True
    sample_u=base['u'][::5]
    sample_v=base['v'][::4]
    assert np.array_equal(base['position'][::4,::5,:],generate(v,t,cam,sample_u,sample_v))
    out['depth_replay_points']=int(len(sample_v)*len(sample_u))
    widths=width(folder/'base')
    stage=void(p)
    for name in 'ABCD':
        loc=folder/name
        widths+=width(loc)
        layer=np.load(loc/'delta.npz',allow_pickle=False)
        indices2,d=edit(p,name)
        i=layer['ids']
        assert np.array_equal(indices2,i)
        assert np.array_equal(d,layer['delta'])
        assert np.array_equal(p[i],layer['base'])
        q=p.copy()
        q[i]+=d
        fixed=np.ones(len(p),bool)
        fixed[i]=False
        assert np.array_equal(p[fixed],q[fixed]) and np.array_equal(p[:,2],q[:,2])
        faces=np.flatnonzero(~fixed[t].all(axis=1))
        ring=np.unique(t[faces])
        assert np.array_equal(layer['face_ids'],faces)
        assert np.array_equal(layer['ring_fixed'],ring[fixed[ring]])
        moved={key:dict(id=h,old_mm=p[h].tolist(),new_mm=q[h].tolist(),old_uv=project(p[h],cam),new_uv=project(q[h],cam))
               for key,h in indices.items() if not fixed[h]}
        assert set(moved)=={'nose_wing_screen_left','nose_wing_screen_right'}
        assert stage[i].min()>1.
        distances=np.linalg.norm(d,axis=1)
        prof=np.load(loc/'depth.npz',allow_pickle=False)
        err=np.linalg.norm(prof['position']-base['position'],axis=2)
        rounded=(q*.001).astype(np.float32)
        a=(p*.001).astype(np.float32)
        meshmove=int(np.any(a!=rounded,axis=1).sum())
        close=distances[stage[i]<=1.5]
        metrics=dict(landmarks_fixed=len(marks)-len(moved),landmarks_moved=moved,outer_boundary_fixed=len(layer['ring_fixed']),
                     body_fixed=int(fixed.sum()),moved_mesh=meshmove,body_sha256_mm=digest(q),body_sha256_m32=digest(rounded),
                     min_void_field_selected=float(stage[i].min()),void_field_le1_fixed=int((stage<=1).sum()),
                     near_void_field_le1_5=len(close),near_void_field_le1_5_max_mm=float(close.max(initial=0.)),
                     max_hit_change_roi_mm=float(err[roi].max()),rms_change_mm=float(np.sqrt(np.mean(distances**2))),
                     changes_outside_window=int(np.sum((np.abs(p[i,0])>=30)|(np.abs(p[i,0])<=13.5)|(p[i,1]<=119)|(p[i,2]<=1527)|(p[i,2]>=1552))))
        if name=='D':
            sample=generate(rounded.astype(np.float64)*1000.,t,cam,sample_u,sample_v)
            assert np.array_equal(prof['position'][::4,::5,:],sample)
            assert err[roi].max()==0.
            assert metrics['changes_outside_window']==0
            final=loc/'s-art_head.png'
            if final.exists():
                db=np.abs(pixels(final)-ref6)
                metrics['full_sha256']=sha(final)
                metrics['max_abs_luma']=float(db[image_slice].max())
                metrics['mean_abs_luma']=float(db[image_slice].mean())
                metrics['pct95_abs_luma']=float(np.percentile(db[image_slice],95))
        out['trials'][name]=metrics
    views=['s-alar','cm-front','cm-oblique','s-high','s-side','cm-alar','s-art_head']
    out['matched_renders']={}
    for view in views:
        original=refs[3] if view=='s-art_head' else folder/'base'/(view+'.png')
        after=folder/'D'/(view+'.png')
        if not (original.exists() and after.exists()):continue
        a=np.asarray(Image.open(original).convert('RGBA'),np.int16)
        b=np.asarray(Image.open(after).convert('RGBA'),np.int16)
        err=np.abs(a-b)
        out['matched_renders'][view]=dict(base=sha(original),trial=sha(after),
                 width=int(a.shape[1]),height=int(a.shape[0]),changed_alpha=int(np.count_nonzero(err[:,:,3])),
                 alpha_max=int(err[:,:,3].max()),abs_channel0_p995=float(np.percentile(err[:,:,0],99.5)))
    (folder/'validation.json').write_text(json.dumps(out,indent=2)+'\n')
    with (folder/'widths.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['case','V','screen','max_abs_slope_U','max_abs_slope_deg','outer_min_U','outer_min_deg','first30_U','fall_to30_px','half_U','fall_to_half_px'])
        for row in widths:w.writerow([f'{x:.5f}' if isinstance(x,float) else x for x in row])
    print(json.dumps(out['past_check'],indent=2))
    print(json.dumps(out['trials']['D'],indent=2))


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('f01',type=Path)
    ap.add_argument('native',type=Path)
    ap.add_argument('--prior',type=Path)
    main(ap.parse_args())
