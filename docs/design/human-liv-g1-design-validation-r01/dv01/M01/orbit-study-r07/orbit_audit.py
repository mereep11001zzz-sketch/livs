"""第6稿の眼窩下縁試案を再適用し、面、視錐内の交点、眼球間隔を別起動で検査する。"""
from pathlib import Path
import json
import sys
import bpy
from mathutils import Vector
import numpy as np

HERE=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path[:0]=[str(HERE),str(HERE.parent)]
from orbit_rays import start,POSE,BASE


def cast_art(src,scene,out):
    # 両瞳合わせの原画角。瞳の周りを 0.5 px 間隔で標本化し、体表と眼球の近い方を得る。
    cfg=json.loads((src/'r06'/'cameras.json').read_text())['art_head']
    graph=bpy.context.evaluated_depsgraph_get()
    ob=scene.objects['Body'].evaluated_get(graph)
    u,v,w=np.asarray(cfg['uvw'])
    a=np.asarray(cfg['center_mm'])+w*cfg['d_mm']
    origin=Vector(a)*.001
    shift=np.asarray(cfg['shift'])*400.
    width=cfg['width_mm']/400.
    record={}
    for name,center in [('R',106.),('L',188.)]:
        eye=scene.objects['Eye.'+name].evaluated_get(graph)
        def shot(x,y):
            vec=(x-147.+shift[0])*width*u+(159.-y+shift[1])*width*v-w*cfg['d_mm']
            direction=Vector(vec)
            hit,p,n,idx=ob.ray_cast(origin,direction,distance=2.1)
            if not hit:
                raise ValueError('Missed head')
            seen,q,_,j=eye.ray_cast(origin,direction,distance=2.1)
            mark=-1
            if seen and q.y>p.y:
                mark=eye.data.polygons[j].material_index
            return (mark,idx,p.y*1000.,n.x,n.y,n.z)
        cols=np.arange(center-34.,center+34.01,.5)
        rows=np.arange(149.,192.01,.5)
        record[name]=np.array([[shot(x,y) for x in cols] for y in rows])
    np.savez_compressed(out/'art-hit.npz',**record)
    return record


def run(src,root,code,baseline=None):
    from hashlib import sha256
    from brow_trial import check_skin,get
    from brow_control import digest
    from brow_audit import check_mesh
    from verify import polygons
    from ocular import clearance
    import orbit_control
    target=root/code
    shape=json.loads((target/'shape.json').read_text())
    assert shape['version']==code and shape['base']==BASE
    assert shape['grid_sha256']==sha256((target/'orbit-rays.npz').read_bytes()).hexdigest()
    scene=start(src)
    obj=scene.objects['Body']
    original=get(obj.data.vertices,expected=POSE['Standing'])
    info={'code':code,'base':BASE}
    if code!='R06':
        pts,changed,guards=orbit_control.patch(original,code)
        with np.load(target/'patch.npz',allow_pickle=False) as d:
            assert np.array_equal(changed,d['id']) and np.array_equal(original[changed],d['old_m'])
            assert np.array_equal(pts[changed],d['new_m'])
        assert guards==shape['guards']
        for key in obj.data.shape_keys.key_blocks:
            p=get(key.data,expected=POSE[key.name])
            assert np.array_equal(p[changed],original[changed])
            p[changed]=pts[changed]
            key.data.foreach_set('co',p.ravel())
        obj.data.vertices.foreach_set('co',pts.ravel())
        obj.data.update()
        obj.data.shape_keys.update_tag()
        obj.update_tag(refresh={'DATA'})
        for frame,label in ((2,'A'),(1,'Standing')):
            scene.frame_set(frame)
            bpy.context.view_layer.update()
            m=obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
            check_skin(m)
            get(m.vertices,expected=shape['coords'][label])
        info['local']=check_mesh(m,original,pts,changed)
    graph=bpy.context.evaluated_depsgraph_get()
    m=obj.evaluated_get(graph).data
    p=get(m.vertices,expected=shape['standing'])
    q,t=polygons(m)
    info['separation_lower_bound_mm']={}
    for k,sign in [('R',1.),('L',-1.)]:
        e=get(scene.objects['Eye.'+k].evaluated_get(graph).data.vertices)
        gap=clearance(p.astype('f8')*1000.,q,t,sign,e.astype('f8')*1000.)
        if gap<=.08:
            raise ValueError('Check socket gap')
        info['separation_lower_bound_mm'][k]=gap
    seen=cast_art(src,scene,target)
    if baseline is None:
        baseline=seen
    info['aperture']={}
    for k,area in seen.items():
        ref=baseline[k]
        bits=lambda x:digest(x[:,:,0].astype('i4'))
        changes=int(np.count_nonzero(ref[:,:,0]!=area[:,:,0]))
        if changes:
            raise ValueError('Visible eye rays changed '+k)
        info['aperture'][k]={'rays':int(area[:,:,0].size),
            'mask_sha256':bits(area),'changed_eye_body_or_material':changes,
            'globe_first':int(np.count_nonzero(area[:,:,0]>=0.)),
            'body_first':int(np.count_nonzero(area[:,:,0]<0.)),
            'body_first_polygon_changed':int(np.count_nonzero(ref[:,:,1]!=area[:,:,1])),
            'max_body_depth_change_mm':float(np.max(abs(area[:,:,2]-ref[:,:,2])))}
    (target/'audit.json').write_text(json.dumps(info,indent=2)+'\n')
    print('AUDIT',code,info,flush=True)
    return seen


def main(base,destination,*versions):
    src=Path(base).resolve()
    root=Path(destination).resolve()
    sys.path[:0]=[str(src),str(src/'brow-study-r06')]
    base=run(src,root,'R06')
    for code in versions:
        run(src,root,code,base)


if __name__=='__main__':
    main(*sys.argv[sys.argv.index('--')+1:])
