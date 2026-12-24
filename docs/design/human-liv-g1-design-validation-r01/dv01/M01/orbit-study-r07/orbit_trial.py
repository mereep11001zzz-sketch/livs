"""眼窩下縁〜頬の局所検証。承認された第6稿を読むだけで全身原本は保存しない。"""
from hashlib import sha256
from pathlib import Path
import json
import sys
import bpy
import numpy as np
from mathutils import Matrix,Vector

HERE=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path[:0]=[str(HERE),str(HERE.parent)]
from orbit_rays import start,sample,POSE,VERSION,BASE


def snap(s,src,views,out,meta):
    from brow_trial import render,CAMERA,LAMP,verify
    from brow_archive import split,pixels
    import lighting,studio
    verify(src/'r06'/'cameras.json',CAMERA)
    verify(src/'r05'/'cameras.json',CAMERA)
    verify(src.parent/'shared'/'lighting.py',LAMP)
    meta['lamp_sha256']=LAMP
    meta['camera_sha256']=CAMERA
    render(s,src,[v for v in views if v in ('art','eye')],out,meta)
    skin=s.objects['Body'].data.materials
    before=skin[0]
    skin[0]=studio.gray('Body single',.44)
    cam=s.camera
    c=cam.data
    for v in views:
        if v in ('art','eye'):
            continue
        yaw,pitch,mirror,side={
            'front':(0.,0.,False,1.),
            'mirror':(0.,0.,True,1.),
            'cross':(35.,7.,False,1.),
            'up':(25.,-18.,True,1.),
            'side':(68.,0.,False,1.),
            'left':(-35.,-4.,False,-1.),
        }[v]
        lighting.setup(s)
        if mirror:
            for ob in s.objects:
                if ob.type=='LIGHT':
                    ob.location.x*=-1
                    ob.rotation_euler=(Vector((0,0,1.24))-ob.location).to_track_quat('-Z','Y').to_euler()
        s.cycles.samples=18
        s.cycles.adaptive_min_samples=8
        s.cycles.adaptive_threshold=.025
        s.render.film_transparent=False
        s.render.resolution_x=492
        s.render.resolution_y=304
        c.type='ORTHO'
        c.ortho_scale=.096
        c.shift_x=c.shift_y=0.
        a,b=np.radians([yaw,pitch])
        direction=Vector((np.sin(a)*np.cos(b),np.cos(a)*np.cos(b),np.sin(b)))
        M=(-direction).to_track_quat('-Z','Y').to_matrix().to_4x4()
        M.translation=Vector((.033*side,.135,1.679))+direction*4.
        cam.matrix_world=M
        c.sensor_fit='HORIZONTAL'
        c.sensor_width=36.
        c.clip_start=.005
        c.clip_end=15.
        bpy.context.view_layer.update()
        file=out/(v+'.png')
        s.render.filepath=str(file)
        bpy.ops.render.render(write_still=True)
        meta['views'][v]={'yaw':yaw,'pitch':pitch,'single_skin':True,'reflected_lamps':mirror,
                            'type':c.type,'resolution':[s.render.resolution_x,s.render.resolution_y],
                            'ortho_width_mm':c.ortho_scale*1000.,'matrix_world_m':[list(v) for v in cam.matrix_world]}
    skin[0]=before
    for key,item in meta['views'].items():
        p=out/(key+'.png')
        raw=p.read_bytes()
        clean=raw[:8]+b''.join(block for kind,block in split(raw) if kind not in (b'tEXt',b'zTXt',b'iTXt'))
        if pixels(clean)!=pixels(raw):
            raise ValueError('Image data changed')
        p.write_bytes(clean)
        item['sha256']=sha256(clean).hexdigest()
        item['idat_sha256']=pixels(clean)
    (out/'images.json').write_text(json.dumps(meta,indent=2)+'\n')


def apply(s,src,original,out,code,meta):
    from orbit_control import patch
    from brow_trial import get,check_skin
    from brow_control import digest
    import bpy
    new,ids,guards=patch(original,code)
    with np.load(src/'brow-r06.npz',allow_pickle=False) as p:
        if np.intersect1d(ids,p['id']).size:
            raise ValueError('Brow changed')
    changed=original[ids].astype('f8')*1000.
    for tag,p in json.loads((src/'landmarks.json').read_text())['face'].items():
        if p is not None and np.any(np.linalg.norm(changed-np.array(p),axis=1)<.002):
            raise ValueError('Anchor moved '+tag)
    if not np.array_equal(new[:,::2],original[:,::2]):
        raise ValueError('X or Z changed')
    body=s.objects['Body']
    m=body.data
    delta=(new[ids,1].astype('f8')-original[ids,1])*1000.
    meta['guards']=guards
    meta['change']={'vertices':len(ids),'min_mm':delta.min(),'max_mm':delta.max(),
        'bounds_mm':[f(changed,axis=0).round(6).tolist() for f in (np.min,np.max)]}
    np.savez_compressed(out/'patch.npz',id=ids,old_m=original[ids],new_m=new[ids])
    previous={}
    for frame,name in ((2,'A'),(1,'Standing')):
        s.frame_set(frame)
        bpy.context.view_layer.update()
        previous[name]=get(body.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices)
    for key in m.shape_keys.key_blocks:
        pts=get(key.data,expected=POSE[key.name])
        if not np.array_equal(pts[ids],original[ids]):
            raise ValueError('Pose mismatch')
        pts[ids]=new[ids]
        key.data.foreach_set('co',pts.ravel())
    m.vertices.foreach_set('co',new.ravel())
    m.update()
    m.shape_keys.update_tag()
    body.update_tag(refresh={'DATA'})
    meta['coords']={}
    for frame,name in ((2,'A'),(1,'Standing')):
        s.frame_set(frame)
        bpy.context.view_layer.update()
        m=body.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
        check_skin(m)
        p=get(m.vertices)
        aim=previous[name]
        aim[ids]=new[ids]
        if not np.array_equal(aim,p):
            raise ValueError('Evaluated mismatch')
        meta['coords'][name]=digest(p)


def main(base,destination,code,*views):
    src=Path(base).resolve()
    out=Path(destination).resolve()/code
    s=start(src)
    from brow_trial import get,check_skin
    from brow_control import digest
    body=s.objects['Body']
    check_skin(body.data)
    pts=get(body.data.vertices,expected=POSE['Standing'])
    meta={'version':code,'base':BASE,'blender':bpy.app.version_string}
    if code!='R06':
        out.mkdir(parents=True,exist_ok=False)
        apply(s,src,pts,out,code,meta)
        sample(s,out)
    else:
        out.mkdir(parents=True,exist_ok=True)
        if not (out/'orbit-rays.npz').exists():
            sample(s,out)
    s.frame_set(1)
    bpy.context.view_layer.update()
    m=body.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    check_skin(m)
    meta['standing']=digest(get(m.vertices))
    meta['grid_sha256']=sha256((out/'orbit-rays.npz').read_bytes()).hexdigest()
    (out/'shape.json').write_text(json.dumps(meta,indent=2)+'\n')
    if views:
        snap(s,src,views,out,meta)


if __name__=='__main__':
    main(*sys.argv[sys.argv.index('--')+1:])
