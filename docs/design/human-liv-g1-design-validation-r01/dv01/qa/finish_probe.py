"""Isolated material experiment on the saved study. No saved .blend or production textures."""
from pathlib import Path
import sys,argparse,hashlib
import numpy as np
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'shared'))
from studio import open_file,readj,writej,objhash,switchview
from uniform import lighting

PALETTE={
    'M01':{'skin':(.49,.197,.105),'brow':(.054,.029,.019),'rim':(.063,.032,.019),
           'lip':(.365,.109,.072),'Iris':(.139,.058,.024)},
    'F01':{'skin':(.586,.246,.136),'brow':(.058,.031,.022),'rim':(.049,.024,.016),
           'lip':(.438,.128,.102),'Iris':(.158,.064,.024)}
}
EYES={'Sclera':(.58,.528,.46),'Pupil':(.012,.007,.004),'Limbus':(.044,.018,.011)}
CAMERAS=('art_head','head_q35','head_q-35')


def shape(scene):
    graph=bpy.context.evaluated_depsgraph_get()
    result={}
    for name in ('Body','Eye.R','Eye.L'):
        ob=scene.objects[name].evaluated_get(graph)
        mesh=ob.data
        f=hashlib.sha256()
        for seq,n,k,dt in [(mesh.vertices,3,'co','<f4'),(mesh.loops,1,'vertex_index','<i4'),
                              (mesh.polygons,1,'loop_start','<i4'),(mesh.polygons,1,'material_index','<i4')]:
            v=np.empty(len(seq)*n,dtype=dt)
            seq.foreach_get(k,v)
            f.update(v)
        result[name]=f.hexdigest()
    return result


def neutral(rgb):
    y=np.asarray(rgb)@np.array([.2126,.7152,.0722])
    return np.stack([y,y,y],axis=-1)


def apply(scene,pid,mode):
    mesh=scene.objects['Body'].data
    slot='Clay' if pid=='M01' else 'NeutralTone'
    tone=np.empty(len(mesh.vertices),'f4')
    mesh.attributes[slot].data.foreach_get('value',tone)
    co=np.empty(3*len(tone),'f4')
    mesh.vertices.foreach_get('co',co)
    z=co.reshape(-1,3)[:,2]*1000.
    label='TemporaryFinish'
    palette={**PALETTE[pid],**EYES}
    skin=np.array(palette['skin'])
    col=np.tile(skin,(len(tone),1))
    # Three disjoint anatomical bands use only pre-existing tonal variation.
    # No feature painting, lash fields, temporal texture or shadow image.
    oral= (z>(1584 if pid=='M01' else 1475))&(z<(1633 if pid=='M01' else 1530))
    other=~oral
    arch=z>(1698 if pid=='M01' else 1590)
    def blend(mask,level,key):
        w=np.clip((.44-tone[mask])/(.44-level),0.,1.)[:,None]
        col[mask]=skin*(1.-w)+np.array(palette[key])*w
    blend(oral,.287 if pid=='M01' else .259,'lip')
    if pid=='F01':
        dark=oral&(tone<.259)
        f=np.clip((.259-tone[dark])/(.259-.029),0.,1.)[:,None]
        col[dark]=col[dark]*(1.-f)+np.array(palette['rim'])*f
    blend(other&arch,.072 if pid=='M01' else .057,'brow')
    blend(other&~arch,.072 if pid=='M01' else .029,'rim')
    if mode=='tonal':
        col=neutral(col)
    a=mesh.attributes.get(label) or mesh.attributes.new(label,'FLOAT_COLOR','POINT')
    ab=np.ascontiguousarray(np.c_[col,np.ones(len(tone))],dtype='<f4')
    a.data.foreach_set('color',ab.ravel())
    mesh.update()
    names={'Clay':'skin','Arch':'brow','Margin':'rim','Vermilion':'lip',
           **{k:k for k in ('Sclera','Pupil','Limbus','Iris')}}
    desc={}
    for m in set(mesh.materials)|set(scene.objects['Eye.R'].data.materials)|set(scene.objects['Eye.L'].data.materials):
        graph=m.node_tree
        bs=next(n for n in graph.nodes if n.type=='BSDF_PRINCIPLED')
        port=bs.inputs['Base Color']
        if m.name in ('Neutral clay','Neutral edge'):
            attr=next(n for n in graph.nodes if n.type=='ATTRIBUTE')
            attr.attribute_name=label
            for link in list(port.links):
                graph.links.remove(link)
            graph.links.new(attr.outputs['Color'],port)
            desc[m.name]=dict(attribute=label,rgba_sha256=hashlib.sha256(ab).hexdigest())
        else:
            rgb=np.asarray(palette[names[m.name]])
            if mode=='tonal':
                rgb=neutral(rgb)
            port.default_value=(*rgb,1.)
            desc[m.name]=dict(color=list(port.default_value))
    return desc


def run(study,folder,views,n,samples):
    meta=readj(study/'readback.json')
    pid=meta['person']
    cam=readj(study/'cameras.json')
    s=open_file(study/'study.blend')
    assert objhash(study/'study.blend')==meta['blend_sha256']
    assert objhash(study/'cameras.json')==meta['cameras_sha256']
    s.frame_set(1)
    s.cycles.samples=samples
    s.cycles.adaptive_min_samples=min(samples,12)
    s.render.use_persistent_data=True
    lamps=lighting(s,False)
    bpy.context.view_layer.update()
    key=shape(s)
    info=dict(person=pid,revision=meta['revision'],blender=bpy.app.version_string,
              study_sha256=meta['blend_sha256'],cameras_sha256=meta['cameras_sha256'],n=n,samples=samples,
              seed=s.cycles.seed,exposure=s.view_settings.exposure,lights=lamps,
              color_transform=s.view_settings.view_transform,look=s.view_settings.look,
              palette_linear={**PALETTE[pid],**EYES},geometry_material_indices_sha256=key,
              experiment='original, tonal mapped to scene-linear luminance, warm stylized preview. A lighting and contrast test only.',
              modes={})
    folder.mkdir(exist_ok=True,parents=True)
    for mode in ('original','tonal','warm'):
        sq=info['modes'][mode]=dict(materials=apply(s,pid,mode) if mode!='original' else {},views={})
        bpy.context.view_layer.update()
        assert key==shape(s)
        for view in views:
            assert view in CAMERAS
            switchview(s,s.objects['DV.'+view],view,cam[view],n)
            bpy.context.view_layer.update()
            path=folder/(mode+'-'+view+'.png')
            s.render.filepath=str(path.resolve())
            bpy.ops.render.render(write_still=True)
            sq['views'][view]=dict(file=path.name,sha256=objhash(path))
            print('FINISH',pid,mode,view,flush=True)
        assert key==shape(s)
    assert objhash(study/'study.blend')==meta['blend_sha256']
    writej(folder/'finish.json',info)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('study',type=Path)
    cli.add_argument('out',type=Path)
    cli.add_argument('--n',type=int,default=704)
    cli.add_argument('--samples',type=int,default=24)
    cli.add_argument('--views',nargs='+',default=CAMERAS)
    a=cli.parse_args(sys.argv[sys.argv.index('--')+1:])
    run(a.study,a.out,a.views,a.n,a.samples)
