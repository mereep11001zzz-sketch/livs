"""Blender CLI adapter. Read only the sealed numeric meshes. No generator imports."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bpy
from mathutils import Matrix, Vector
import numpy as np
from common import RULES, LIMIT, load, require, save, digest, camera_frame, unit
from surfaces import Surface

CAM=RULES['camera']
GRAY=CAM['albedo']
ORIGIN=np.array(CAM['center'])
NESTED=['bone','other','muscle','fat']
COLORS=[(.91,.68,.28),(.25,.60,.63),(.72,.23,.19),(.35,.46,.8)]


def shot_table():
    result={}
    w,h=CAM['full_px']
    for key,axis in CAM['position_relative_to_target'].items():
        size=CAM['horizontal_px'] if key in ('top','sole') else CAM['full_px']
        result[key]=(axis,ORIGIN,size,CAM['height_m']*max(size)/h,False)
    for i,name in enumerate(('fork','knee','ankle')):
        x,y,z,extent=CAM['target_details'][i]
        axis=[[0,1,0],[.66,1,.05],[1,.08,.19]][i]
        result[name]=(axis,[x,y,z],CAM['details_px'],extent,False)
    result['fork_alt']=([.5,1,-.47],[0,0,1.013],CAM['details_px'],.57,True)
    result['back_alt']=([-.45,-1,.05],[0,0,1.013],CAM['details_px'],.57,True)
    result['shoulder']=([0,1,0],[.165,0,1.365],CAM['details_px'],.325,False)
    return result


def set_light(sc,alternate):
    for name,position in [('Main',CAM['alternate_key_world'] if alternate else CAM['key_world']),
                          ('Fill',CAM['fill_world'])]:
        obj=sc.objects[name]
        obj.location=Vector(position)
        obj.rotation_euler=(Vector(ORIGIN)-obj.location).to_track_quat('-Z','Y').to_euler()


def new_mesh(collection,name,v,f,color,smooth=False):
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(v.tolist(),[],f.tolist())
    require(not mesh.validate(clean_customdata=False),'invalid mesh '+name)
    mesh.update()
    obj=bpy.data.objects.new(name,mesh)
    collection.objects.link(obj)
    if smooth:
        # No change to silhouettes or normals across hard plate / proxy boundaries.
        mesh.polygons.foreach_set('use_smooth',np.ones(len(f),dtype=bool))
        mesh.set_sharp_from_angle(angle=np.deg2rad(44))
    mesh.materials.append(color)
    return obj


def build_scene(data,graph,include_layers):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    sc.unit_settings.system='METRIC'
    sc.unit_settings.scale_length=1.
    sc.render.engine='CYCLES'
    sc.cycles.device='CPU'
    sc.cycles.samples=CAM['samples']
    sc.cycles.seed=CAM['seed']
    sc.cycles.use_denoising=False
    sc.cycles.use_adaptive_sampling=False
    sc.cycles.max_bounces=1
    sc.render.film_transparent=True
    sc.render.image_settings.file_format='PNG'
    sc.render.image_settings.color_mode='RGBA'
    sc.render.resolution_percentage=100
    sc.render.use_persistent_data=True
    sc.view_settings.view_transform='AgX'
    sc.world=bpy.data.worlds.new('neutral')
    sc.world.color=(.31,)*3
    sc['revision']=graph['body_revision']
    sc['geometry_sha']=graph['geometry_sha']
    sc['contract']=digest(CAM)
    matte=bpy.data.materials.new('Low gloss grey')
    matte.use_nodes=True
    bsdf=matte.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Roughness'].default_value=CAM['roughness']
    bsdf.inputs['Base Color'].default_value=(GRAY,GRAY,GRAY,1.)
    body=new_mesh(sc.collection,'Envelope',data['exterior_v'],data['exterior_f'],matte,True)
    bpy.context.view_layer.objects.active=body
    body.select_set(True)
    if include_layers:
        materials=[]
        for name,color in zip(NESTED,COLORS):
            m=bpy.data.materials.new(name)
            m.diffuse_color=(*color,1.)
            materials.append(m)
        root=bpy.data.collections.new('Tissue partitions | hide Envelope to inspect')
        sc.collection.children.link(root)
        root.hide_render=True
        root.hide_viewport=True
        for part in data['parts']:
            group=bpy.data.collections.new(str(part))
            root.children.link(group)
            last=None
            for i,name in enumerate(NESTED):
                k=f'{part}_{i}_'
                ports={a[len(k+'port_'):]: (int(data[a][0]),data[a][1:])
                       for a in data if a.startswith(k+'port_')}
                v=data[k+'v']
                surface=Surface(v[:len(v)-len(ports)],data[k+'f'],ports,data[k+'mid'])
                obj=new_mesh(group,part+'.'+name,*surface.layer(last),materials[i])
                obj['region_id']=part+'.'+name
                obj['revision']=graph['body_revision']
                last=surface
    for key,(axis,center,size,scale,alt) in shot_table().items():
        cam=bpy.data.cameras.new(key)
        cam.type='ORTHO'
        cam.ortho_scale=scale
        cam.clip_start=.1
        cam.clip_end=20.
        c=bpy.data.objects.new(key,cam)
        sc.collection.objects.link(c)
        rot=camera_frame(axis)
        mat=Matrix(rot.T.tolist()).to_4x4()
        mat.translation=np.array(center)+rot[2]*4.
        c.matrix_world=mat
        c.hide_set(True)
    for name,energy,size in [('Main',1220.,3.2),('Fill',470.,4.5)]:
        light=bpy.data.lights.new(name,'AREA')
        light.shape='DISK'
        light.energy=energy
        light.size=size
        obj=bpy.data.objects.new(name,light)
        sc.collection.objects.link(obj)
        obj.hide_set(True)
    set_light(sc,False)
    sc.camera=sc.objects['front']
    sc.render.resolution_x,sc.render.resolution_y=CAM['full_px']
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                space=area.spaces.active
                space.overlay.show_overlays=False
                space.region_3d.view_distance=1.8
                space.region_3d.view_location=Vector(ORIGIN)
                space.region_3d.view_rotation=sc.objects['oblique'].matrix_world.to_quaternion()
                space.region_3d.view_perspective='ORTHO'
    bpy.context.view_layer.update()
    return sc


def verify(sc,data,graph,layers):
    require(sc['geometry_sha']==graph['geometry_sha'] and sc['revision']==graph['body_revision'],
            'old scene')
    require(sc['contract']==digest(CAM) and len(bpy.data.libraries)==0,'unexpected dependencies')
    errors={}
    def inspect_mesh(key,v,f):
        obj=sc.objects[key]
        me=obj.data
        require(np.array_equal(np.array(obj.matrix_world),np.eye(4)),key+' transform')
        vertices=np.empty(len(me.vertices)*3,dtype=np.float32)
        indices=np.empty(len(me.loops),dtype=np.int32)
        me.vertices.foreach_get('co',vertices)
        me.loops.foreach_get('vertex_index',indices)
        require(len(f)==len(me.polygons) and np.array_equal(indices.reshape(-1,3),f),'changed faces '+key)
        errors[key]=np.max(abs(vertices.reshape(-1,3)-v))
    inspect_mesh('Envelope',data['exterior_v'],data['exterior_f'])
    if layers:
        for part in data['parts']:
            last=None
            for i,name in enumerate(NESTED):
                k=f'{part}_{i}_'
                ports={s[len(k+'port_'):]: (int(data[s][0]),data[s][1:])
                       for s in data if s.startswith(k+'port_')}
                v=data[k+'v']
                surf=Surface(v[:len(v)-len(ports)],data[k+'f'],ports,data[k+'mid'])
                inspect_mesh(part+'.'+name,*surf.layer(last))
                last=surf
    require(max(errors.values())<=LIMIT['export_m'],'float32 position error')
    cameras={}
    for key,(axis,center,size,scale,alt) in shot_table().items():
        obj=sc.objects[key]
        rot=camera_frame(axis)
        require(obj.data.type=='ORTHO' and abs(obj.data.ortho_scale-scale)<1e-6,'field of view')
        mat=np.array(obj.matrix_world)
        require(np.max(abs(mat[:3,:3]-rot.T))<1e-6 and
                np.max(abs(mat[:3,3]-(np.array(center)+4*rot[2])))<1e-6,'camera axis')
        cameras[key]=dict(matrix_world=mat,ortho_scale_m=obj.data.ortho_scale,size_px=size,
                          alternate=alt)
    return dict(blender=bpy.app.version_string,export_max_m=max(errors.values()),
                checked_meshes=len(errors),external=len(bpy.data.libraries),cameras=cameras,
                revision=sc['revision'],geometry_sha=sc['geometry_sha'])


def render(sc,out,key,filename=None):
    spec=shot_table()[key]
    set_light(sc,spec[-1])
    sc.camera=sc.objects[key]
    sc.render.resolution_x,sc.render.resolution_y=spec[2]
    path=out/((filename or key)+'.png')
    require(not path.exists(),'not replacing render')
    sc.render.filepath=str(path)
    bpy.ops.render.render(write_still=True)


def main(folder,task):
    folder=Path(folder).resolve()
    graph=load(folder/'graph.json')
    with np.load(folder/'geometry.npz',allow_pickle=False) as a:
        data=dict(a)
    if task=='reload':
        report=verify(bpy.context.scene,data,graph,True)
        save(folder/'reload.json',report)
        return
    layers=task=='master'
    sc=build_scene(data,graph,layers)
    info=verify(sc,data,graph,layers)
    if layers:
        path=folder/'model.blend'
        require(not path.exists(),'not replacing master')
        for item in ('input.json','graph.json'):
            text=bpy.data.texts.new(item)
            text.write((folder/item).read_text())
        bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True,relative_remap=False)
    dest=folder/'renders'
    dest.mkdir(exist_ok=False)
    for key in (['shoulder'] if task=='contact' else shot_table()):
        render(sc,dest,key)
    if task=='master':
        # A deliberate local negative, on a temporary copy only. No saved mesh changes.
        body=sc.objects['Envelope']
        v=data['exterior_v'].copy()
        x,y,z=v.T
        zone=(x>0)&(z>.80)&(z<.94)&(x<.21)
        w=np.exp(-((z[zone]-.868)/.013)**2)
        v[zone,:2]=[.1,0]+(v[zone,:2]-[.1,0])*(1-.22*w[:,None])
        original=body.data
        body.data=original.copy()
        body.data.vertices.foreach_set('co',v.astype('f4').ravel())
        body.data.update()
        render(sc,dest,'fork','notch')
        body.data=original
    save(folder/'render.json',info)


if __name__=='__main__':
    main(*sys.argv[sys.argv.index('--')+1:])
