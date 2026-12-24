"""Factorial diagnostic on immutable neutral R09 study meshes.

The stored original condition is read, never regenerated. Only one lamp (Key or Fill)
and Specular IOR Level on the existing two eyes are allowed to vary.
"""
import argparse,sys
from pathlib import Path
import numpy as np

import bpy
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).parent.resolve()))
from finish_probe import shape, CAMERAS, readj, writej, open_file, objhash, switchview, lighting
from optic import project

SLOTS=('Pupil','Iris','Limbus','Sclera')
N=704


def cast_layers(scene,spec):
    dep=bpy.context.evaluated_depsgraph_get()
    objects={}
    for name in ('Eye.R','Eye.L','Body'):
        obj=scene.objects[name].evaluated_get(dep)
        assert max(abs(x-1) for x in obj.matrix_world.to_scale())<1.e-6
        objects[name]=(obj,obj.matrix_world.inverted())
    layers=np.zeros((N,N),np.uint8)
    err=0.
    modes=spec['projection']
    u,v,w=map(Vector,spec['uvw'])
    orig=(Vector(spec['center_mm'])+w*spec['d_mm'])*.001
    step=spec['width_mm']*.001/N
    start=orig+u*(step*(N*spec['shift'][0]-(N-1)/2))+v*(step*(N*spec['shift'][1]+(N-1)/2))
    for sign,side in enumerate(('R','L')):
        obj,inverse=objects['Eye.'+side]
        vtx=np.array([tuple(obj.matrix_world@q.co) for q in obj.data.vertices])*1000
        box=project(spec,vtx,N)
        lower=np.floor(box.min(0)).astype(int)-2
        upper=np.ceil(box.max(0)).astype(int)+2
        assert (lower>0).all() and (upper<N).all()
        for y in range(lower[1],upper[1]+1):
            origin=start-y*step*v
            for x in range(lower[0],upper[0]+1):
                a=origin+x*step*u
                if modes=='PERSP':
                    d=(a-orig-w*(spec['d_mm']*.001)).normalized()
                    a=orig
                else:
                    assert modes=='ORTHO'
                    d=-w
                p=inverse@a
                hit,q,_,idx=obj.ray_cast(p,inverse.to_3x3()@d,distance=4.)
                if not hit:
                    continue
                distance=(p-q).length
                body,inv=objects['Body']
                near,_,_,_=body.ray_cast(inv@a,inv.to_3x3()@d,distance=distance)
                if near:
                    continue
                # The eye ellipsoids need not have identical material-slot order.
                slot=obj.data.materials[obj.data.polygons[idx].material_index].name
                code=1+SLOTS.index(slot)+sign*len(SLOTS)
                assert layers[y,x]==0
                layers[y,x]=code
                xy=project(spec,np.array(obj.matrix_world@q)*1000,N)
                err=max(err,float(np.linalg.norm(xy-[x,y])))
    assert err<.03
    return layers,dict(round_trip_max_px=err,visible_pixels=[int((layers==i+1).sum()) for i in range(8)])


def run(study,out,*,rays_only=False,fill_control=None):
    light='Fill' if fill_control else 'Key'
    meta=readj(study/'readback.json')
    pid=meta['person']
    source=study/'study.blend'
    assert meta['revision']=='r09' and objhash(source)==meta['blend_sha256']
    assert objhash(study/'cameras.json')==meta['cameras_sha256']
    cams=readj(study/'cameras.json')
    gray=readj(study/'finish/finish.json')
    assert gray['study_sha256']==meta['blend_sha256'] and gray['n']==N
    out.mkdir(exist_ok=True,parents=True)
    s=open_file(source)
    s.frame_set(1)
    s.render.use_persistent_data=True
    s.cycles.samples=gray['samples']
    s.cycles.adaptive_min_samples=12
    bpy.context.view_layer.update()
    assert s.view_settings.exposure==gray['exposure'] and s.cycles.seed==gray['seed']==421
    assert s.view_settings.view_transform==gray['color_transform'] and s.view_settings.look==gray['look']
    assert s.cycles.samples==24 and gray['blender']==bpy.app.version_string
    identity=shape(s)
    assert identity==gray['geometry_material_indices_sha256']
    lamps=lighting(s,False)
    assert lamps==gray['lights']
    info={k:gray[k] for k in ('person','revision','study_sha256','blender','cameras_sha256','n',
        'samples','seed','exposure','lights','color_transform','look','geometry_material_indices_sha256')}
    info.update(mask_order=['Eye.'+side+'/'+slot for side in 'RL' for slot in SLOTS],
                compare='specular level by '+light.lower()+' light X only',modes={},masks={},
                base_sha256=objhash(study/'finish/finish.json'))
    mesh=set(s.objects['Eye.R'].data.materials)|set(s.objects['Eye.L'].data.materials)
    assert {m.name for m in mesh}==set(SLOTS)
    assert not (mesh & set(s.objects['Body'].data.materials))
    sockets={}
    for m in mesh:
        shader=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        socket=shader.inputs['Specular IOR Level']
        assert not socket.is_linked
        sockets[m.name]=(socket,float(socket.default_value))
    if fill_control:
        # Re-use the baseline pair, but independently project the same visible samples.
        prior=readj(fill_control/'report.json')
        assert prior['geometry_material_indices_sha256']==identity and prior['lights']==lamps
        assert prior['study_sha256']==meta['blend_sha256'] and prior['cameras_sha256']==meta['cameras_sha256']
    maps={}
    for key in CAMERAS:
        switchview(s,s.objects['DV.'+key],key,cams[key],N)
        bpy.context.view_layer.update()
        maps[key],info['masks'][key]=cast_layers(s,cams[key])
        print('RAYS',pid,key,info['masks'][key],flush=True)
    np.savez_compressed(out/'pixels.npz',**maps)
    info['pixels_sha256']=objhash(out/'pixels.npz')
    if fill_control:
        assert prior['masks']==info['masks'] and prior['pixels_sha256']==info['pixels_sha256']
    if rays_only:
        return
    for mode,flip,on in [('base',False,True),('matte',False,False),('swap',True,True),('both',True,False)]:
        actual=lighting(s,False)
        if flip:
            obj=s.objects['DV.'+light]
            point=obj.location.copy()
            point.x*=-1.
            obj.location=point
            obj.rotation_euler=(Vector((0.,0.,1.24))-point).to_track_quat('-Z','Y').to_euler()
            actual[light]['position_m']=list(point)
        for port,value in sockets.values():
            port.default_value=value if on else 0.
        bpy.context.view_layer.update()
        assert shape(s)==identity
        result=info['modes'][mode]=dict(lights=actual,views={},
            specular={k:float(sockets[k][0].default_value) for k in sorted(sockets)})
        for key in CAMERAS:
            if mode=='base':
                recorded=gray['modes']['original']['views'][key]
                im=study/'finish'/recorded['file']
                assert objhash(im)==recorded['sha256']
            elif fill_control and mode=='matte':
                recorded=prior['modes'][mode]['views'][key]
                im=fill_control/recorded['file']
                assert objhash(im)==recorded['sha256']
                assert prior['modes'][mode]['specular']==result['specular']
            else:
                switchview(s,s.objects['DV.'+key],key,cams[key],N)
                bpy.context.view_layer.update()
                im=out/(mode+'-'+key+'.png')
                s.render.filepath=str(im.resolve())
                bpy.ops.render.render(write_still=True)
            result['views'][key]=dict(file=im.name,sha256=objhash(im),source='finish' if mode=='base' else 'prior' if fill_control and mode=='matte' else 'temporary')
            print('PHOTO',pid,mode,key,flush=True)
        writej(out/'report.json',info)
    for port,value in sockets.values():
        port.default_value=value
    assert lighting(s,False)==gray['lights'] and shape(s)==identity and objhash(source)==meta['blend_sha256']


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('study',type=Path)
    cli.add_argument('out',type=Path)
    cli.add_argument('--rays-only',action='store_true')
    cli.add_argument('--fill-control',type=Path,help='Completed key-light experiment on this person')
    a=cli.parse_args(sys.argv[sys.argv.index('--')+1:])
    run(a.study.resolve(),a.out.resolve(),rays_only=a.rays_only,fill_control=a.fill_control)
