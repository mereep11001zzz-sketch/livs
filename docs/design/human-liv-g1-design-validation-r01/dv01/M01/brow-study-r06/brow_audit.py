"""保存済みの局所差分を元の r05 に再適用し、対応・非対象・断面と副作用を調べる。"""
from pathlib import Path
import numpy as np,bpy,sys,json,csv
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path(__file__).resolve().parents[1])]
import brow_control as bc
from brow_trial import get,verify,check_skin,CAMERA

def check_mesh(m,old_m,new_m,ids):
    mask=np.zeros(len(old_m),bool)
    mask[ids]=True
    loops=get(m.loops,'vertex_index',1,'i4')[:,0]
    starts=get(m.polygons,'loop_start',1,'i4')[:,0]
    width=np.diff(np.r_[starts,len(loops)])
    near=np.flatnonzero(np.logical_or.reduceat(mask[loops],starts))
    corners=[loops[starts[near[width[near]==k],None]+np.arange(k)] for k in (3,4)]
    t,q=corners
    tri=np.concatenate([t,q[:,[0,1,2]],q[:,[2,3,0]],q[:,[0,1,3]],q[:,[1,2,3]]])
    # 四角面は二通りの対角を試し、局所法線の反転と縮退を調べる。
    def raw(p):
        a,b,c=np.moveaxis(p[tri].astype('f8')*1000.,1,0)
        n=np.cross(b-a,c-a)
        length=np.linalg.norm(n,axis=1)
        return length,n/length[:,None]
    p,v=raw(old_m)
    d,w=raw(new_m)
    cs=(v*w).sum(axis=1)
    if (d<=1.e-10).any() or cs.min()<=0.:
        raise ValueError('Reversed or degenerate triangle')
    # 差分に触れる全三角形とその外側を含む箱で再検査する。
    # Blender の評価三角形を対象とし、頂点を共有しない面対を報告する。
    m.calc_loop_triangles()
    tris=get(m.loop_triangles,'vertices',3,'i4')
    involved=mask[tris].any(axis=1)
    lo=new_m[tris[involved]].min(axis=(0,1))-.0001
    hi=new_m[tris[involved]].max(axis=(0,1))+.0001
    test=np.ones(len(tris),bool)
    for i in range(3):
        axis=new_m[tris,i]
        test&=(axis.min(axis=1)<=hi[i])&(axis.max(axis=1)>=lo[i])
    if not np.all(test[involved]):
        raise ValueError('Missing near triangle')
    local=tris[test]
    selection,index=np.unique(local.ravel(),return_inverse=True)
    index=index.reshape(-1,3)
    tree=BVHTree.FromPolygons((new_m[selection].astype('f8')*1000.).tolist(),index.tolist(),all_triangles=True)
    pairs=np.asarray(tree.overlap(tree),np.int32)
    hits=[]
    if len(pairs):
        a,b=pairs.T
        sel=(a<b)&(involved[test][a]|involved[test][b])
        a,b=a[sel],b[sel]
        shared=np.any(index[a,:,None]==index[b,None,:],axis=(1,2))
        hits=np.stack((a[~shared],b[~shared]),axis=1).tolist()
    if hits:
        raise ValueError('Local overlap '+str(hits[:3]))
    return {'changed_incident_faces':len(near),'triangles_in_bounding_box':len(local),
        'incident_evaluated_triangles':int(involved.sum()),'non_adjacent_BVH_pairs':len(hits),
        'min_frontY_mm':float(new_m[tri,1].min())*1000.,
        'min_area_ratio':float((d/p).min()),'max_area_ratio':float((d/p).max()),
        'max_reorientation_deg':float(np.degrees(np.arccos(cs.min()))),
        'reoriented_over90':int((cs<=0).sum())}


def geometry(src,root,version,scene,original,cam):
    import portrait
    output=root/version
    head=json.loads((output/'shape.json').read_text())
    if head['base_sha256']!=bc.BASE or head['design']!=version:
        raise ValueError('Saved trial mismatch')
    frame=scene.objects['Body']
    m=frame.data
    orig=original['Standing']
    shifted=orig.copy()
    ids=np.empty(0,dtype='i4')
    result={'base':bc.BASE,'version':version}
    if version!='R05':
        with np.load(output/'patch.npz',allow_pickle=False) as d:
            ids=d['id']
            if (np.diff(ids)<=0).any() or not np.array_equal(orig[ids],d['old_m']):
                raise ValueError('IDs, version or matter mismatch')
            if not np.array_equal(orig[ids,::2],d['new_m'][:,::2]):
                raise ValueError('X,Z mismatch')
            shifted[ids]=d['new_m']
        x,y,z=orig[ids].T.astype('f8')*1000.
        width=portrait.orbital(x,z,np.sign(x))[2]
        region=(z<1702)&(np.abs(x)>12.)
        movement=np.abs(shifted[ids,1].astype('f8')-orig[ids,1])*1000.
        result['aperture']={}
        for limit in (.9,1.65,2.5,3.5):
            a=movement[region&(width<=limit)]
            result['aperture'][str(limit)]={'vertices':len(a),'maximum_mm':float(a.max(initial=0.))}
        if version!='A' and result['aperture']['1.65']['vertices']:
            raise ValueError('Protected lid moved')
    for name,key in original.items():
        patch=key.copy()
        patch[ids]=shifted[ids]
        if version!='R05' and not np.array_equal(patch,bc.patch(key,version,name)):
            raise ValueError('Replay changed '+name)
        m.shape_keys.key_blocks[name].data.foreach_set('co',patch.ravel())
    m.vertices.foreach_set('co',shifted.ravel())
    m.update()
    m.shape_keys.update_tag()
    frame.update_tag(refresh={'DATA'})
    result['poses']={}
    for t,name in ((2,'A'),(1,'Standing')):
        scene.frame_set(t)
        bpy.context.view_layer.update()
        ob=frame.evaluated_get(bpy.context.evaluated_depsgraph_get())
        check_skin(ob.data)
        p=get(ob.data.vertices,expected=head['body'][name])
        result['poses'][name]=bc.digest(p)
    if not np.array_equal(p,shifted):
        raise ValueError('Inconsistent Standing mesh')
    if len(ids):
        surface=check_mesh(ob.data,orig,shifted,ids)
        for name in ('Eye.L','Eye.R'):
            ymax=float(get(scene.objects[name].data.vertices)[:,1].max())*1000.
            surface['gap_to_changed_faces_'+name+'_Y_bound_mm']=surface['min_frontY_mm']-ymax
            if ymax>=surface['min_frontY_mm']:
                raise ValueError('Check eye actual intersections')
        result['patch']=surface
    result['stable_body_points']=len(orig)-len(ids)
    # 原画角の実際の透視光線に沿う。画像の明度・色は計算に使わない。
    w,d=cam['width_mm'],cam['d_mm']
    shift=np.array(cam['shift'])*400.
    center=np.array(cam['center_mm'])
    a0=center+np.array(cam['uvw'][2])*d
    def cast(u,v):
        offset=np.array([147.-u-shift[0],159.-v+shift[1]])*w/400.
        hit,co,_,_=ob.ray_cast(Vector(a0)*.001,Vector([offset[0],-d,offset[1]]),distance=2.10)
        if not hit or co.y<.12:
            raise ValueError('Off surface')
        return (np.array(co)*1000.).round(5)
    rows=[]
    for v in range(138,159):
        for u in range(135,160):
            x,y,z=cast(u,v)
            rows.append((u,v,x,y,z))
    with (output/'projection.csv').open('w',newline='') as stream:
        wri=csv.writer(stream,lineterminator='\n')
        wri.writerow(('u','v','X_mm','Y_mm','Z_mm'))
        wri.writerows(rows)
    for v in (149,151,153,155,157):
        y0=cast(147,v)[1]
        result['v'+str(v)]=[round(y0-cast(u,v)[1],5) for u in (135,159)]
    # 同じ ID の眼裂・眉頭等を追跡。元のランドマークの mm 丸め誤差は 0.001 まで。
    def proj(p):
        return [147.-shift[0]-400.*p[0]/w*d/(a0[1]-p[1]),
                159.+shift[1]-400.*(p[2]-center[2])/w*d/(a0[1]-p[1])]
    face=json.loads((src/'landmarks.json').read_text())['face']
    result['landmarks']={}
    for feature,anchor in face.items():
        if not feature.startswith(('outer_canthus','inner_canthus','upper_lid','lower_lid','brow_')):
            continue
        near=np.flatnonzero(np.max(abs(orig-np.array(anchor)*.001),axis=1)<.000001)
        if len(near)!=1:
            raise ValueError(feature+' anchor uncertain')
        k=int(near[0])
        prev=orig[k].astype('f8')*1000.
        new=shifted[k].astype('f8')*1000.
        result['landmarks'][feature]={
            'id':k,'delta_mm':(new-prev).round(6).tolist(),
            'projection_delta_px':(np.array(proj(new))-proj(prev)).round(6).tolist()}
    mask=np.zeros(len(orig),bool)
    mask[ids]=True
    result['unchanged_xyz_sha256']=bc.digest(orig[~mask])
    if result['unchanged_xyz_sha256']!=bc.digest(shifted[~mask]):
        raise ValueError('Unrelated change')
    (output/'check.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(version,'saved',result['v157'],flush=True)


def main(base,output,*versions):
    src=Path(base).resolve()
    root=Path(output).resolve()
    sys.path.insert(0,str(src))
    verify(src/'source.blend',bc.BASE)
    verify(src/'r05'/'cameras.json',CAMERA)
    cam=json.loads((src/'r05'/'cameras.json').read_text())['art_head']
    bpy.ops.wm.open_mainfile(filepath=str(src/'source.blend'),load_ui=False,use_scripts=False)
    s=bpy.context.scene
    m=s.objects['Body'].data
    check_skin(m)
    keys={k.name:get(k.data,expected=bc.POSE[k.name]) for k in m.shape_keys.key_blocks}
    for wrong in (keys['Standing'][:-1],keys['A'],keys['Standing'][::-1]):
        try:
            bc.patch(wrong,'A')
        except ValueError:
            continue
        raise ValueError('Negative case wrongly accepted')
    for code in versions:
        geometry(src,root,code,s,keys,cam)


if __name__=='__main__':
    main(*sys.argv[sys.argv.index('--')+1:])
