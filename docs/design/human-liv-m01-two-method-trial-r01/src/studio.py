"""Common cameras, neutral material and CPU light rig. All design coordinates in mm."""
from pathlib import Path
import json
import hashlib
import bpy
from mathutils import Matrix,Vector
import numpy as np
from bpy_extras.object_utils import world_to_camera_view

HERE=Path(__file__).resolve().parent
CONFIG=HERE.parent/'plan/capture.json'
SPEC=json.loads(CONFIG.read_text(encoding='utf8'))
CAM=SPEC['cameras']
MATERIAL='M01 | Neutral'


def digest(p):
    with Path(p).open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def save(path,data):
    with Path(path).open('x',encoding='utf8') as f:
        json.dump(data,f,indent=2,ensure_ascii=False,allow_nan=False)
        f.write('\n')


def open_model(p):
    p=p.resolve()
    bpy.context.preferences.filepaths.save_version=0
    assert bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False)=={'FINISHED'}
    assert Path(bpy.data.filepath)==p
    assert not bpy.data.libraries
    return bpy.context.scene


def material():
    m=bpy.data.materials.new(MATERIAL)
    m.use_nodes=True
    bs=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    gray=SPEC['clay_linear_gray']
    m.diffuse_color=(gray,gray,gray,1)
    bs.inputs['Base Color'].default_value=m.diffuse_color
    bs.inputs['Roughness'].default_value=SPEC['roughness']
    bs.inputs['IOR'].default_value=SPEC['ior']
    return m


def photo_object(col,name,data):
    o=bpy.data.objects.new(name,data)
    col.objects.link(o)
    o.hide_select=True
    return o


def camera(col,name,record):
    cd=bpy.data.cameras.new(name)
    obj=photo_object(col,'View.'+name,cd)
    u,v,w=np.array(record['uvw'])
    xyz=np.array(record['center_mm'])+record['d_mm']*w
    m=Matrix((u.tolist(),v.tolist(),w.tolist())).transposed().to_4x4()
    m.translation=Vector(xyz/1000.)
    obj.matrix_world=m
    cd.sensor_fit='HORIZONTAL'
    cd.sensor_width=36
    cd.type=record['projection']
    cd.clip_start=record['near_mm']/1000
    cd.clip_end=record['far_mm']/1000
    cd.ortho_scale=record['width_mm']/1000
    cd.lens=cd.sensor_width*record['d_mm']/record['width_mm']
    cd.shift_x,cd.shift_y=record['shift']
    return obj


def lamps(scene,reverse):
    for label,(loc,power,width) in SPEC['lamps_m_w_d'].items():
        obj=scene.objects['Light.'+label]
        p=Vector(loc)
        if reverse:
            p.x=-p.x
        obj.location=p
        obj.rotation_euler=(Vector((0.,0.,1.24))-p).to_track_quat('-Z','Y').to_euler()
        obj.data.energy=power
        obj.data.shape='DISK'
        obj.data.size=width
        obj.data.color=(1.,1.,1.)


def mode(s,name,n=None,samples=None):
    spec=CAM[name]
    s.camera=s.objects['View.'+name]
    s.render.resolution_x=s.render.resolution_y=n or spec['n']
    s.cycles.samples=samples or SPEC['samples']['art' if name=='art_head' else
                                           'detail' if name in ['nose_q','ear_rear_R'] else 'ortho']
    s.cycles.adaptive_min_samples=min(12,s.cycles.samples)
    bpy.context.view_layer.update()


def studio(s):
    s.unit_settings.system='METRIC'
    s.unit_settings.scale_length=1
    s.unit_settings.length_unit='MILLIMETERS'
    s['capture_sha256']=digest(CONFIG)
    s.frame_set(1)
    for obj in list(s.objects):
        if obj.type in ('LIGHT','CAMERA'):
            bpy.data.objects.remove(obj,do_unlink=True)
    co=bpy.data.collections.new('03   |   Photography')
    s.collection.children.link(co)
    for name,spec in CAM.items():
        camera(co,name,spec)
    for name in SPEC['lamps_m_w_d']:
        lamp=bpy.data.lights.new(name,'AREA')
        photo_object(co,'Light.'+name,lamp)
    lamps(s,False)
    world=bpy.data.worlds.new('Neutral studio')
    world.use_nodes=True
    s.world=world
    bg=world.node_tree.nodes.get('Background')
    gray,strength=SPEC['world']
    bg.inputs['Color'].default_value=(gray,gray,gray,1)
    bg.inputs['Strength'].default_value=strength
    r=s.render
    r.engine='CYCLES'
    r.resolution_percentage=100
    r.film_transparent=True
    r.pixel_aspect_x=r.pixel_aspect_y=1.
    r.use_border=False
    r.use_compositing=False
    r.use_sequencer=False
    r.use_stamp=False
    r.image_settings.file_format='PNG'
    r.image_settings.color_mode='RGBA'
    r.image_settings.color_depth='8'
    r.image_settings.compression=55
    s.cycles.device='CPU'
    s.cycles.use_denoising=False
    s.cycles.use_adaptive_sampling=True
    s.cycles.adaptive_threshold=.023
    s.cycles.seed=SPEC['seed']
    s.cycles.use_animated_seed=False
    s.cycles.max_bounces=3
    s.cycles.diffuse_bounces=1
    s.cycles.glossy_bounces=1
    s.cycles.transparent_max_bounces=12
    s.cycles.sample_clamp_indirect=3
    s.display_settings.display_device='sRGB'
    s.view_settings.view_transform='AgX'
    s.view_settings.look='AgX - Medium High Contrast'
    s.view_settings.exposure=-.68
    s.view_settings.gamma=1.
    mode(s,'art_head')


def project(spec,p,n=None):
    p=np.asarray(p)
    uvw=(p-spec['center_mm'])@np.array(spec['uvw']).T
    z=spec['d_mm']-uvw[...,2:]
    uv=uvw[...,:2]/spec['width_mm']
    if spec['projection']=='PERSP':
        uv*=spec['d_mm']/z
    w=n or spec['n']
    return (uv-np.array(spec['shift']))*[w,-w]+(w-1)/2


def calibrate(s):
    out={}
    for name,spec in CAM.items():
        mode(s,name)
        o=s.camera
        centre=np.array(spec['center_mm'])
        u,v,w=np.array(spec['uvw'])
        pts=[centre+spec['width_mm']*(i*u+j*v)+k*w
             for i,j,k in [(0,0,0),(.41,-.37,-33),(-.4,.31,49),(-.19,-.25,14),(.3,.35,-67)]]
        target=project(spec,np.array(pts))
        actual=np.array([list(world_to_camera_view(s,o,Vector(p*.001)))[:2] for p in pts])
        actual[:,1]=1-actual[:,1]
        err=np.linalg.norm(target-(actual*spec['n']-.5),axis=1)
        out[name]=dict(max_error_px=float(err.max()),matrix_world_m=[list(v) for v in o.matrix_world],
                       lens_mm=o.data.lens,ortho_width_mm=o.data.ortho_scale*1000,
                       clip_mm=[o.data.clip_start*1000,o.data.clip_end*1000])
    assert max(row['max_error_px'] for row in out.values())<SPEC['max_reprojection_px']
    return out
