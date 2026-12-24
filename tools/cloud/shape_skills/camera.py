"""Calibrated CPU depth/normal images and optional Cycles evidence via a fixed entry."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

if __name__ == '__main__':
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np

from geometry import CAM, HERE, LIMIT, camera_frame, canon, digest, require, save_arrays, save_json

VIEWS = {**CAM['observe'], **CAM['reserve']}
PIN = digest(canon(CAM).encode())
STEP = CAM['width']/CAM['pixels']


def rays_2d(names):
    n = CAM['pixels']
    u = (np.arange(n)-(n-1)/2)*STEP
    x,y = np.meshgrid(u,-u)
    for key in names:
        h,v,w = camera_frame(VIEWS[key])
        yield (x[...,None]*h+y[...,None]*v+CAM['distance']*w), -w


def capture(jobs):
    """One fixed script per batch. Never pass arbitrary code or a remote input."""
    serial = [{k:(str(Path(v).resolve()) if k in ('input','out','reload') else v)
               for k,v in j.items()} for j in jobs]
    with tempfile.TemporaryDirectory() as folder:
        manifest = Path(folder)/'jobs.json'
        save_json(manifest,serial)
        cmd = ['blender','-b','--factory-startup','--disable-autoexec','-t','4',
               '--python-exit-code','1','-P',str(HERE/'camera.py'),'--',str(manifest)]
        result = subprocess.run(cmd, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        if result.returncode:
            raise RuntimeError(result.stdout[-2500:])


def load_capture(path, split, source=None):
    require(split in ('observe','reserve'), 'unknown view partition')
    with np.load(path,allow_pickle=False) as f:
        require(str(f['calibration'])==PIN and list(f['names'])==list(CAM[split]),
                'different camera or partition')
        if source is not None:
            require(str(f['source'])==source, 'different candidate')
        depth,normal,conf = f['depth'],f['normal'],f['confidence']
        size=(len(CAM[split]),CAM['pixels'],CAM['pixels'])
        require(depth.shape==size and normal.shape==size+(3,) and conf.shape==size
                and np.isfinite(depth).all() and np.isfinite(normal).all()
                and np.isfinite(conf).all() and np.all((conf>=0)&(conf<=1)), 'invalid sensor image')
        require(np.all((depth==0) | (np.abs(depth-CAM['distance'])<=LIMIT['max_radius_mm']+.01)),
                'depth outside calibrated range')
        return depth.astype(float),normal.astype(float),conf.astype(float)


def scene_for(obj):
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.name = 'LIVS  |  radial surface'
    sc.unit_settings.system='METRIC'
    sc.unit_settings.scale_length=.001
    sc.unit_settings.length_unit='MILLIMETERS'
    sc.render.engine='CYCLES'
    sc.cycles.device='CPU'
    sc.cycles.samples=CAM['samples']
    sc.cycles.seed=CAM['seed']
    sc.cycles.use_adaptive_sampling=False
    sc.cycles.use_denoising=False
    sc.cycles.max_bounces=2
    sc.render.film_transparent=True
    sc.render.image_settings.file_format='PNG'
    sc.render.image_settings.color_mode='RGBA'
    sc.render.resolution_x=sc.render.resolution_y=CAM['rgb_pixels']
    sc.render.resolution_percentage=100
    sc.render.use_persistent_data=True
    sc.view_settings.view_transform='AgX'
    sc.world=bpy.data.worlds.new('Grey')
    sc.world.color=(CAM['world'],)*3
    mesh=bpy.data.meshes.new('Surface')
    mesh.from_pydata(obj.vertices.tolist(),[],obj.faces.tolist())
    require(not mesh.validate(),'invalid Blender mesh')
    mesh.update()
    mesh.polygons.foreach_set('use_smooth',np.ones(len(mesh.polygons),bool))
    body=bpy.data.objects.new('Surface',mesh)
    sc.collection.objects.link(body)
    bpy.context.view_layer.objects.active=body
    body.select_set(True)
    body['sha256']=obj.sha
    body['generation']=canon(obj.meta)
    from geometry import xy_local
    for r in obj.spec['supports']:
        idx=np.flatnonzero(xy_local(obj.rays,r)[1]<1.)
        body.vertex_groups.new(name=r['id']).add(idx.tolist(),1.,'REPLACE')
    m=bpy.data.materials.new('Matte grey')
    m.use_nodes=True
    shader=m.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value=(*([CAM['albedo']]*3),1.)
    shader.inputs['Roughness'].default_value=CAM['roughness']
    mesh.materials.append(m)
    for key,axis in VIEWS.items():
        from mathutils import Matrix
        cam=bpy.data.cameras.new(key)
        cam.type='ORTHO'
        cam.ortho_scale=CAM['width']
        cam.clip_start=1.
        cam.clip_end=500.
        c=bpy.data.objects.new(key,cam)
        sc.collection.objects.link(c)
        rot=camera_frame(axis)
        mat=Matrix(rot.T.tolist()).to_4x4()
        mat.translation=rot[2]*CAM['distance']
        c.matrix_world=mat
        c.hide_set(True)
    sc.camera=sc.objects['front']
    for i,(_,_,_,power,size) in enumerate(CAM['lights']):
        name='Softbox.'+str(i)
        lamp=bpy.data.lights.new(name,'AREA')
        lamp.energy=power*280000.
        lamp.shape='DISK'
        lamp.size=size
        light=bpy.data.objects.new(name,lamp)
        sc.collection.objects.link(light)
        light.hide_set(True)
    lighting(sc,False)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                space=area.spaces.active
                space.overlay.show_overlays=False
                space.region_3d.view_distance=190
                space.region_3d.view_rotation=sc.objects['west'].matrix_world.to_quaternion()
                space.region_3d.view_perspective='ORTHO'
    bpy.context.view_layer.update()
    return sc


def lighting(sc,flip):
    for i,(x,y,z,_,_) in enumerate(CAM['lights']):
        light=sc.objects['Softbox.'+str(i)]
        light.location=(-x if flip else x,y,z)
        light.rotation_euler=(-light.location).to_track_quat('-Z','Y').to_euler()


def inspect(sc, item):
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector
    import bpy
    bpy.context.view_layer.update()
    obj=sc.objects['Surface']
    require(not bpy.data.libraries and not bpy.utils.blend_paths(absolute=True),
            'external data')
    require(obj['sha256']==item.sha and obj['generation']==canon(item.meta)
            and abs(sc.unit_settings.scale_length-.001)<1.e-9, 'wrong source or scale')
    points=np.array([v.co[:] for v in obj.data.vertices])
    faces=np.array([f.vertices[:] for f in obj.data.polygons])
    require(np.array_equal(faces,item.faces), 'triangle order changed')
    err=np.linalg.norm(points-item.vertices,axis=1).max()
    require(err<LIMIT['reload_mm'] and np.allclose(np.array(obj.matrix_world),np.eye(4)),
            'mesh readback')
    max_px=0.
    for key,direction in VIEWS.items():
        cam=sc.objects[key]
        rot=camera_frame(direction)
        for p in points[::193]:
            uvz=world_to_camera_view(sc,cam,Vector(p))
            uv=.5+(rot@p)[:2]/CAM['width']
            max_px=max(max_px,float(np.max(abs(uv-uvz[:2])))*CAM['rgb_pixels'])
    require(max_px<LIMIT['calibration_px'],'camera disagreement')
    return {'source':item.sha, 'camera':PIN, 'position_max_mm':float(err),
            'projection_max_px':max_px, 'blender':bpy.app.version_string,
            'triangles':len(faces),'external':0}


def sensors(sc,item,folder,split):
    from mathutils.bvhtree import BVHTree
    import bpy
    obj=sc.objects['Surface']
    tree=BVHTree.FromObject(obj,bpy.context.evaluated_depsgraph_get())
    n=CAM['pixels']
    names=list(CAM[split])
    depth=np.zeros((len(names),n,n),'<f4')
    normal=np.zeros((*depth.shape,3),'<f4')
    for i,(start,direction) in enumerate(rays_2d(names)):
        ray=direction.tolist()
        ds=depth[i].reshape(-1)
        ns=normal[i].reshape(-1,3)
        for j,p in enumerate(start.reshape(-1,3).tolist()):
            _,a,index,dist=tree.ray_cast(p,ray,500.)
            if index is not None:
                ds[j]=dist
                ns[j]=a[:]
    save_arrays(folder/(split+'.npz'),depth=depth,normal=normal,
                confidence=np.ones_like(depth,np.uint8),calibration=PIN,names=names,source=item.sha)


def run(job):
    import bpy
    from geometry import Shape
    out=Path(job['out'])
    out.mkdir(exist_ok=True,parents=True)
    item=Shape.load(job['input'])
    if 'reload' in job:
        bpy.ops.wm.open_mainfile(filepath=job['reload'],use_scripts=False,load_ui=False)
        sc=bpy.context.scene
    else:
        sc=scene_for(item)
    receipt=inspect(sc,item)
    if job.get('save'):
        path=out/'original.blend'
        require(not path.exists(),'would overwrite a blend')
        require(bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)=={'FINISHED'},
                'Blender save')
    for split in job.get('sensors',[]):
        require(split in ('observe','reserve'),'invalid split')
        sensors(sc,item,out,split)
    for key in job.get('rgb',[]):
        name=key.removeprefix('flip_')
        require(name in VIEWS,'unknown RGB camera')
        lighting(sc,name!=key)
        sc.camera=sc.objects[name]
        path=out/(key+'.png')
        require(not path.exists(),'would overwrite a render')
        sc.render.filepath=str(path)
        bpy.ops.render.render(write_still=True)
    save_json(out/'inspection.json',receipt)


if __name__=='__main__':
    for job in json.loads(Path(sys.argv[sys.argv.index('--')+1]).read_text()):
        run(job)
