"""M01 r05 のみ対象。元ファイルを保持し、選択した頭部の差分と同条件の画像を記録する。"""
from pathlib import Path
from hashlib import sha256
import sys,json
import bpy,numpy as np
from mathutils import Matrix,Vector

sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path(__file__).resolve().parents[1])]
import brow_control as bc
CAMERA='a201b2b03abfeb01e230fc97783916bf09e2b1e432d7ad3abbd90a07833c0a11'
LAMP='b7fb4291b20d67e4bc9c48c77575db60da19f49fe61ef5c188c3d0ba129853e2'

def verify(path,expected):
    if sha256(path.read_bytes()).hexdigest()!=expected:
        raise ValueError('Unsupported fixed input '+path.name)


def get(data,field='co',dims=3,dtype='f4',expected=None):
    p=np.empty((len(data),dims),dtype)
    data.foreach_get(field,p.ravel())
    if expected and bc.digest(p)!=expected:
        raise ValueError('Incompatible '+field)
    return p


def check_skin(m):
    get(m.attributes['Clay'].data,'value',1,'f4',bc.CLAY)
    get(m.loops,'vertex_index',1,'i4',bc.FACES)
    get(m.polygons,'loop_start',1,'i4',bc.START)


def apply(s,design,out,details):
    ob=s.objects['Body']
    m=ob.data
    check_skin(m)
    original=get(m.vertices,expected=bc.POSE['Standing'])
    poses={}
    before={}
    for frame,name in ((2,'A'),(1,'Standing')):
        s.frame_set(frame)
        bpy.context.view_layer.update()
        before[name]=get(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices)
    changed=None
    for key in m.shape_keys.key_blocks:
        old=get(key.data,expected=bc.POSE[key.name])
        new=old if design=='R05' else bc.patch(old,design,key.name)
        if not np.array_equal(old[:,::2],new[:,::2]):
            raise ValueError('X or Z changed')
        ids=np.flatnonzero(old[:,1]!=new[:,1]).astype('i4')
        if changed is not None and not np.array_equal(ids,changed):
            raise ValueError('Pose mismatch')
        changed=ids
        if not np.array_equal(old[ids],original[ids]):
            raise ValueError('Pose differs on face')
        poses[key.name]=new
    for key in m.shape_keys.key_blocks:
        if len(changed):
            key.data.foreach_set('co',poses[key.name].ravel())
    new=poses['Standing']
    if len(changed):
        m.vertices.foreach_set('co',new.ravel())
        m.update()
        ob.data.shape_keys.update_tag()
        ob.update_tag(refresh={'DATA'})
        difference=(new[changed].astype('f8')-original[changed].astype('f8'))[:,1]*1000.
        details['change']={'vertices':len(changed),'min_mm':difference.min(),'max_mm':difference.max(),
            'bounds_mm':[f(original[changed],axis=0).astype(float).round(8).tolist() for f in (np.min,np.max)]}
        details['change']['bounds_mm']=(np.array(details['change']['bounds_mm'])*1000.).round(5).tolist()
        np.savez_compressed(out/'patch.npz',id=changed,old_m=original[changed],new_m=new[changed])
    details['body']={}
    for frame,name in ((2,'A'),(1,'Standing')):
        s.frame_set(frame)
        bpy.context.view_layer.update()
        body=ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
        check_skin(body.data)
        coords=get(body.data.vertices)
        expected=before[name]
        expected[changed]=poses[name][changed]
        if not np.array_equal(coords,expected):
            print(np.max(abs(coords-expected)),np.count_nonzero(np.any(coords!=expected,axis=1)),flush=True)
            raise ValueError('Evaluated geometry mismatch '+name)
        details['body'][name]=bc.digest(coords)
    return body


def profile(body,out):
    def sample(x,z):
        hit,pt,_,_=body.ray_cast(Vector((x,209.,z))*.001,Vector((0,-1,0)),distance=.09)
        return float(pt.y)*1000. if hit else np.nan
    x=np.arange(-36.,36.01,.5)
    z=np.arange(1674.,1736.01,.5)
    y=np.array([[sample(xx,zz) for xx in x] for zz in z])
    np.savez_compressed(out/'planes.npz',x=x,z=z,y=y)


VIEWS={'art':('art_head',False,False),'front':((0.,0.),False,False),
       'clay':((0.,0.),True,False),'mirror':((0.,0.),True,True),
       'under':((-43.,-18.),True,True),'cross':((35.,7.),True,False),
       'profile':((90.,0.),True,False),'eye':('eye_q',False,False),
       'sideL':((-90.,0.),True,True),'artmirror':('art_head',False,True)}


def render(s,src,views,out,details):
    import lighting,studio
    cfg=json.loads((src/'r05'/'cameras.json').read_text())
    c=bpy.data.cameras.new('M01 local')
    cam=bpy.data.objects.new('M01 local',c)
    s.collection.objects.link(cam)
    s.camera=cam
    cam.rotation_mode='QUATERNION'
    skin=s.objects['Body'].data.materials
    saved=skin[0]
    plain=studio.gray('Single tone',.44)
    details['views']={}
    for key in views:
        view,clay,reflect=VIEWS[key]
        skin[0]=plain if clay else saved
        lighting.setup(s)
        if reflect:
            for ob in s.objects:
                if ob.type=='LIGHT':
                    ob.location.x*=-1
                    ob.rotation_euler=(Vector((0,0,1.24))-ob.location).to_track_quat('-Z','Y').to_euler()
        s.cycles.samples=16
        s.cycles.adaptive_min_samples=7
        s.cycles.adaptive_threshold=.031
        s.render.film_transparent=False
        if isinstance(view,str):
            spec=cfg[view]
            s.render.resolution_x=s.render.resolution_y=624 if view=='art_head' else 512
            basis=np.array(spec['uvw'])
            M=Matrix(basis.T.tolist()).to_4x4()
            M.translation=Vector((spec['center_mm']+basis[2]*spec['d_mm'])/1000)
            c.type=spec['projection']
            c.ortho_scale=spec['width_mm']/1000.
            c.lens=36.*spec['d_mm']/spec['width_mm']
            c.shift_x,c.shift_y=spec['shift']
        else:
            s.render.resolution_x=476
            s.render.resolution_y=290
            c.type='ORTHO'
            c.ortho_scale=.117
            c.shift_x=c.shift_y=0.
            theta,pitch=np.deg2rad(view)
            axis=Vector((np.sin(theta)*np.cos(pitch),np.cos(theta)*np.cos(pitch),np.sin(pitch)))
            M=(-axis).to_track_quat('-Z','Y').to_matrix().to_4x4()
            M.translation=Vector((0.,.142,1.701))+axis*4.
        cam.matrix_world=M
        c.sensor_fit='HORIZONTAL'
        c.sensor_width=36.
        c.clip_start=.005
        c.clip_end=15.
        bpy.context.view_layer.update()
        path=out/(key+'.png')
        s.render.filepath=str(path)
        bpy.ops.render.render(write_still=True)
        details['views'][key]={'camera':view,'single_skin':clay,'reflected_lamps':reflect,
            'sha256':sha256(path.read_bytes()).hexdigest(),'type':c.type,
            'resolution':[s.render.resolution_x,s.render.resolution_y],
            'ortho_width_mm':c.ortho_scale*1000. if c.type=='ORTHO' else None,
            'lens_mm':c.lens if c.type=='PERSP' else None,
            'shift':[c.shift_x,c.shift_y],
            'matrix_world_m':[list(v) for v in cam.matrix_world]}
    skin[0]=saved


def main(base,out,design,*views):
    src=Path(base).resolve()
    target=Path(out).resolve()/design
    path=src/'source.blend'
    verify(path,bc.BASE)
    verify(src/'portrait.py','57c98ffa054c90d474c666d4199e19e8419714d123fe03fe171871c88b929d6a')
    verify(src/'r05'/'cameras.json',CAMERA)
    verify(src.parent/'shared'/'lighting.py',LAMP)
    sys.path[:0]=[str(src),str(src.parent/'shared')]
    if target.exists():
        raise FileExistsError('Select a new trial folder')
    target.mkdir(parents=True)
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    s=bpy.context.scene
    if s.get('revision')!='DV01-M01-05':
        raise ValueError('Wrong revision')
    details={'base_sha256':bc.BASE,'design':design,'blender':bpy.app.version_string,'camera_sha256':CAMERA,'lamp_sha256':LAMP}
    s.frame_set(1)
    body=apply(s,design,target,details)
    profile(body,target)
    (target/'shape.json').write_text(json.dumps(details,indent=2)+'\n')
    if views:
        render(s,src,views,target,details)
        (target/'images.json').write_text(json.dumps(details,indent=2)+'\n')


if __name__=='__main__':
    main(*sys.argv[sys.argv.index('--')+1:])
