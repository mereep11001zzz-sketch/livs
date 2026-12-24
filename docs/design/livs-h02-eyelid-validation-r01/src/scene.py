"""Blender 4.3.2, authored for the LIVS H02 study. All geometry is newly generated."""
import sys
sys.dont_write_bytecode=True
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bpy, numpy as np, json, math, time, argparse, resource
from mathutils import Vector
from eye import *

def setup():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    sc=bpy.context.scene
    sc.name='H02 | orbit study'
    sc.unit_settings.system='METRIC'
    sc.unit_settings.scale_length=.001
    sc.render.engine='CYCLES'
    sc.cycles.device='CPU'
    sc.cycles.seed=34791
    sc.cycles.use_adaptive_sampling=False
    sc.cycles.use_denoising=False
    sc.cycles.max_bounces=3
    sc.cycles.diffuse_bounces=2
    sc.cycles.glossy_bounces=2
    sc.cycles.sample_clamp_indirect=6
    sc.view_settings.view_transform='AgX'
    sc.view_settings.look='AgX - Medium High Contrast'
    sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='PNG'
    sc.render.image_settings.color_mode='RGB'
    sc.render.fps=24
    sc.render.use_file_extension=True
    sc.world=bpy.data.worlds.new("Skylight")
    sc.world.use_nodes=True
    sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.40,.46,.58,1)
    sc.world.node_tree.nodes['Background'].inputs[1].default_value=.47
    return sc

def linked(data,name,col=None):
    o=bpy.data.objects.new(name,data)
    (col or bpy.context.scene.collection).objects.link(o)
    return o

def mesh(name,vs,fs,mat=None,col=None):
    m=bpy.data.meshes.new(name)
    m.from_pydata(vs.tolist(),[],fs if isinstance(fs,list) else fs.tolist())
    m.update()
    m.polygons.foreach_set("use_smooth",np.ones(len(m.polygons),dtype=bool))
    if mat:
        m.materials.append(mat)
    return linked(m,name,col)

def material(name,col,rough=.59,spec=.30):
    mat=bpy.data.materials.new(name)
    mat.use_nodes=True
    mat.diffuse_color=(*col,1.)
    group=mat.node_tree
    p=group.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=(*col,1.)
    p.inputs['Roughness'].default_value=rough
    p.inputs['Specular IOR Level'].default_value=spec
    return mat

def sphere(e,mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=144,ring_count=96,radius=e['r'],location=e['center'])
    o=bpy.context.object
    o.name='Globe.'+e['side']
    o.data.materials.append(mat)
    o.data.polygons.foreach_set('use_smooth',np.ones(len(o.data.polygons),dtype=bool))
    return o

LIGHTS=[
    ('Key', (115,-150,128), 86, 735000, (1,.89,.79)),
    ('Bounce',(-148,-115,24),115,295000,(.82,.88,1)),
    ('Crown', (-68,45,135),74,530000,(1,.77,.57)),
    ('Catch', (42,-190,55), 24,75000,(1,.96,.93))
]
def aim(o,pt):
    o.rotation_euler=(Vector(pt)-o.location).to_track_quat('-Z','Y').to_euler()

def lighting(lights=LIGHTS):
    for name,loc,size,power,col in lights:
        d=bpy.data.lights.new(name,'AREA')
        d.shape='DISK'
        d.size=size
        d.energy=power
        d.color=col
        o=linked(d,name)
        o.location=loc
        aim(o,(0,-14,0))

SHOTS={
 'front': (0,0,128,(0,-16,0)),
 'oblique': (37,6,124,(0,-15,0)),
 'reverse': (-37,6,124,(0,-15,0)),
 'profile': (90,0,78,(31,-11,0)),
 'other': (-90,0,78,(-31,-11,0)),
 'up': (0,32,128,(0,-14,0)),
 'down': (0,-32,128,(0,-14,0)),
 'back': (180,0,162,(0,-12,0)),
 'detail': (0,0,56,(31,-15,1)),
 'slope': (47,-14,61,(31,-14,1)),
 'near': (0,0,113,(0,-18,2))
}

def shot(sc,name):
    yaw,pitch,scale,pt=SHOTS[name]
    d=bpy.data.cameras.new('H02.'+name)
    d.type='ORTHO'
    d.ortho_scale=scale
    d.clip_end=1600
    o=linked(d,'H02.'+name)
    phi,theta=np.deg2rad([yaw,pitch])
    o.location=Vector(pt)+Vector((np.sin(phi)*np.cos(theta),-np.cos(phi)*np.cos(theta),np.sin(theta)))*540
    aim(o,pt)
    sc.camera=o
    return o

def capture(sc,path,name,res,samples):
    sc.render.resolution_x,sc.render.resolution_y=res
    sc.cycles.samples=samples
    sc.camera=bpy.data.objects.get('H02.'+name) or shot(sc,name)
    sc.render.filepath=str(path)
    t=time.monotonic()
    bpy.ops.render.render(write_still=True)
    print('EXPOSE',path.name,sc.frame_current,*res,samples,'%.3fs'%(time.monotonic()-t),flush=True)

def main():
    pa=argparse.ArgumentParser()
    pa.add_argument('out',type=Path)
    pa.add_argument('--people',nargs='+',default=SUBJECTS)
    pa.add_argument('--shots',nargs='+',default=['front','oblique','detail'])
    pa.add_argument('--recipes',nargs='+',default=['base'])
    pa.add_argument('--res',nargs=2,type=int,default=[840,400])
    pa.add_argument('--samples',type=int,default=12)
    pa.add_argument('--blink',type=float,default=0.)
    pa.add_argument('--save',action='store_true')
    pa.add_argument('--look',action='store_true')
    a=pa.parse_args(sys.argv[sys.argv.index('--')+1:])
    out=a.out.resolve()
    out.mkdir(exist_ok=True,parents=True)
    for person in a.people:
        for rec in a.recipes:
            sc=setup()
            v,ids,eyes=pair(person,rec,blink=a.blink)
            if a.look:
                from look import dress
                actors=dress(v,ids,eyes,mesh,material)
            else:
                skin=mesh('H02.Surface',v,chart_faces(ids),material('Clay',(.36,.33,.31)))
                iris=material('Pearl',(.47,.45,.42),.22)
                for e in eyes.values(): sphere(e,iris)
            lighting()
            key=person+'-'+rec
            shot(sc,'front')
            for cam in a.shots:
                name=key+'-'+cam
                capture(sc,out/(name+'.png'),cam,a.res,a.samples)
            if a.save:
                sc.camera=bpy.data.objects['H02.front']
                sc.render.filepath='//render/'
                bpy.ops.wm.save_as_mainfile(filepath=str(out/(key+'.blend')),compress=True)
    print('PEAK_RSS_KiB',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)

if __name__=='__main__':
    main()
