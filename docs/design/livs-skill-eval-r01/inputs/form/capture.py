"""Shared measurement entry point. No fitting or mesh-generation method is supplied."""
from pathlib import Path as P
import sys
import json
import hashlib
import bpy
from mathutils import Matrix,Vector
from bpy_extras.object_utils import world_to_camera_view

SETTINGS=json.loads(P(__file__).with_name('cameras.json').read_text())

def collect():
    scene=bpy.context.scene
    mesh_points=[]
    triangles=[]
    sources=[]
    graph=bpy.context.evaluated_depsgraph_get()
    assert abs(scene.unit_settings.scale_length-1)<1e-8, 'One Blender unit must equal 1 m.'
    for original in sorted(scene.objects,key=lambda x:x.name):
        if original.type!='MESH' or original.hide_render:
            continue
        ob=original.evaluated_get(graph)
        evaluated=ob.to_mesh()
        evaluated.calc_loop_triangles()
        offset=len(mesh_points)
        mesh_points.extend([tuple(round(float(x)*1000,6) for x in (ob.matrix_world@v.co)) for v in evaluated.vertices])
        triangles.extend(tuple(int(j)+offset for j in f.vertices) for f in evaluated.loop_triangles)
        sources.append((original.name,len(evaluated.vertices),len(evaluated.loop_triangles)))
        ob.to_mesh_clear()
    assert 4<=len(mesh_points)<=175000 and 4<=len(triangles)<=350000, 'Mesh size outside the assignment'
    return mesh_points,triangles,sources

def canonical(points,triangles):
    return json.dumps({'mm':points,'triangles':triangles},separators=(',',':'),allow_nan=False).encode()+b'\n'

def orient(position,center):
    w=Vector(position).normalized()
    u=Vector((0,0,1)).cross(w).normalized()
    v=w.cross(u)
    axes=Matrix((u,v,w))
    m=axes.transposed().to_4x4()
    m.translation=center
    return m,(u,v,w)

def scene_setup(ob,cfg):
    scene=bpy.context.scene
    scene.unit_settings.system='METRIC'
    scene.unit_settings.length_unit='MILLIMETERS'
    scene.render.engine='CYCLES'
    scene.cycles.device='CPU'
    scene.cycles.samples=cfg['samples']
    scene.cycles.seed=cfg['seed']
    scene.cycles.use_adaptive_sampling=False
    scene.cycles.use_denoising=False
    scene.cycles.max_bounces=3
    scene.cycles.diffuse_bounces=2
    scene.render.resolution_x=scene.render.resolution_y=cfg['resolution']
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGBA'
    scene.render.image_settings.color_depth='8'
    scene.render.film_transparent=True
    scene.render.use_stamp=False
    scene.view_settings.view_transform='Standard'
    world=bpy.data.worlds.new('Cool studio')
    world.use_nodes=True
    world.node_tree.nodes['Background'].inputs['Strength'].default_value=0.21
    world.node_tree.nodes['Background'].inputs['Color'].default_value=(.54,.62,.75,1)
    scene.world=world
    mat=bpy.data.materials.new('Uniform matte clay')
    mat.use_nodes=True
    shader=mat.node_tree.nodes['Principled BSDF']
    shader.inputs['Base Color'].default_value=(.37,.44,.51,1)
    shader.inputs['Roughness'].default_value=.62
    ob.data.materials.clear()
    ob.data.materials.append(mat)
    for f in ob.data.polygons:
        f.use_smooth=True
    c=Vector(cfg['center_mm'])*.001
    for k,(pos,power,width) in enumerate(cfg['light_position_mm_and_power_W']):
        light=bpy.data.lights.new(f'Studio {k+1}','AREA')
        light.energy=power
        light.shape='DISK'
        light.size=width*.001
        obj=bpy.data.objects.new(light.name,light)
        scene.collection.objects.link(obj)
        p=Vector(pos)*.001
        obj.matrix_world=orient(p-c,p)[0]
    camera=bpy.data.cameras.new('Orthographic measurement')
    camera.type='ORTHO'
    camera.ortho_scale=.001*cfg['orthographic_width_mm']
    camera.clip_start=.001
    camera.clip_end=2
    camera_obj=bpy.data.objects.new(camera.name,camera)
    scene.collection.objects.link(camera_obj)
    scene.camera=camera_obj
    position_camera(scene,cfg,[0,1,0])
    return scene

def position_camera(scene,cfg,w):
    c=Vector(cfg['center_mm'])*.001
    pos=c+Vector(w).normalized()*cfg['distance_mm']*.001
    matrix,axes=orient(w,pos)
    scene.camera.matrix_world=matrix
    bpy.context.view_layer.update()
    return axes

def projection_error(scene,cfg,axes,p):
    ndc=world_to_camera_view(scene,scene.camera,p)
    v=p-Vector(cfg['center_mm'])*.001
    return cfg['resolution']*max(abs(ndc[i]-(.5+v.dot(axes[i])*1000/cfg['orthographic_width_mm'])) for i in (0,1))

def render(points,triangles,cfg,directory):
    directory=P(directory)
    directory.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    data=bpy.data.meshes.new('Reopened geometry')
    data.from_pydata([tuple(x*.001 for x in p) for p in points],[],triangles)
    data.update()
    obj=bpy.data.objects.new('Clay',data)
    bpy.context.scene.collection.objects.link(obj)
    scene=scene_setup(obj,cfg)
    result={}
    for name,w in cfg['views'].items():
        axes=position_camera(scene,cfg,w)
        error=max(projection_error(scene,cfg,axes,v.co) for v in list(data.vertices)[::29])
        assert error<0.002, error
        scene.render.filepath=str((directory/(name+'.png')).resolve())
        bpy.ops.render.render(write_still=True)
        result[name]={'projection_error_px':round(error,7),'u_v_w':[list(x)for x in axes],
                      'sha256':hashlib.sha256(P(scene.render.filepath).read_bytes()).hexdigest()}
        print('VIEW',name,'projection error px',round(error,7),result[name]['sha256'],flush=True)
    (directory/'projections.json').write_text(json.dumps(result,indent=2)+'\n')

if __name__=='__main__':
    directory=P(sys.argv[sys.argv.index('--')+1]).resolve()
    directory.mkdir(parents=True,exist_ok=False)
    points,tris,objects=collect()
    (directory/'mesh.json').write_bytes(canonical(points,tris))
    print('CAPTURE',objects,flush=True)
    render(points,tris,SETTINGS,directory)
