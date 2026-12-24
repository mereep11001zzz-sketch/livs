"""Blender 4.3.2 in factory headless mode. Construction never opens any .blend."""
import sys
from pathlib import Path
import json
import numpy as np
import bpy
import mathutils

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from studio import digest, CONFIG, SPEC, studio, material

LOCAL_ORIGIN=np.array([0.,0.,1691.])


def obj(name,col,v,f,mat=None):
    m=bpy.data.meshes.new(name)
    m.from_pydata(((v-LOCAL_ORIGIN)/1000.).tolist(),[],f.tolist(),shade_flat=False)
    assert not m.validate(verbose=True)
    m.update()
    o=bpy.data.objects.new(name,m)
    o.location=LOCAL_ORIGIN*.001
    col.objects.link(o)
    if mat:
        m.materials.append(mat)
    return o


def live_surface(o,ctrl,indices,weights):
    """Sample tensor-patch coefficients on a read-only tessellation.

    The point positions come from the editable section net through Object Info.
    Reordering the control topology invalidates the sample table.
    """
    tree=bpy.data.node_groups.new('A  •  Cubic spans from control rails','GeometryNodeTree')
    tree.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
    tree.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    connect=tree.links.new
    def node(kind,x,y):
        n=tree.nodes.new(kind)
        n.location=(x,y)
        return n
    source=node('NodeGroupInput',-1300,400)
    sink=node('NodeGroupOutput',1510,400)
    info=node('GeometryNodeObjectInfo',-1300,110)
    info.inputs['Object'].default_value=ctrl
    info.transform_space='ORIGINAL'
    position=node('GeometryNodeInputPosition',-1300,-100)
    def attribute(name,j,kind,x,y,values):
        a=o.data.attributes.new(name,kind,'POINT')
        a.data.foreach_set('value',np.ascontiguousarray(values[:,j]))
        n=node('GeometryNodeInputNamedAttribute',x,y)
        n.data_type=kind
        n.inputs['Name'].default_value=name
        return n.outputs['Attribute']
    terms=[]
    for j in range(indices.shape[1]):
        y=-j*370
        index=attribute('id%02d'%j,j,'INT',-1020,y-130,indices)
        w=attribute('c%02d'%j,j,'FLOAT',-760,y-210,weights)
        sample=node('GeometryNodeSampleIndex',-760,y)
        sample.data_type='FLOAT_VECTOR'
        sample.domain='POINT'
        connect(info.outputs['Geometry'],sample.inputs['Geometry'])
        connect(position.outputs['Position'],sample.inputs['Value'])
        connect(index,sample.inputs['Index'])
        scale=node('ShaderNodeVectorMath',-490,y)
        scale.operation='SCALE'
        connect(sample.outputs['Value'],scale.inputs[0])
        connect(w,scale.inputs['Scale'])
        terms.append((y,scale.outputs[0]))
    x=-220
    while len(terms)>1:
        nexts=[]
        for j in range(0,len(terms),2):
            if j+1==len(terms):
                nexts.append(terms[j])
                break
            y=(terms[j][0]+terms[j+1][0])/2
            add=node('ShaderNodeVectorMath',x,y)
            add.operation='ADD'
            connect(terms[j][1],add.inputs[0])
            connect(terms[j+1][1],add.inputs[1])
            nexts.append((y,add.outputs[0]))
        terms=nexts
        x+=230
    setting=node('GeometryNodeSetPosition',1220,400)
    connect(source.outputs['Geometry'],setting.inputs['Geometry'])
    connect(terms[0][1],setting.inputs['Position'])
    connect(setting.outputs[0],sink.inputs['Geometry'])
    mod=o.modifiers.new('A | Cubic patch evaluation','NODES')
    mod.node_group=tree


def construct(src,out):
    if out.exists():
        raise FileExistsError(out)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    assert not bpy.data.objects and not bpy.data.meshes and not bpy.data.libraries
    with np.load(src,allow_pickle=False) as data:
        meta=json.loads(str(data['meta']))
        k=meta['method']
        assert k in ('A','B')
        scene.name='M01   /   '+k+'   /   '+meta['stage']
        for key in ('method','stage','authoring_sha256','net_sha256','control_sha256'):
            scene[key]=meta[key]
        scene['basis']='M01 only | design comparison | not adopted'
        scene['space']='mm | anatomical right +X, anterior +Y, superior +Z'
        studio(scene)
        co=bpy.data.collections.new('01   |   M01')
        scene.collection.children.link(co)
        m=material()
        v=data['controls']
        assert len(v)<=SPEC['max_primary']
        if k=='A':
            guide=bpy.data.collections.new('02   |   Editable section net')
            scene.collection.children.link(guide)
            edit=obj('A.Rails',guide,v,data['faces'])
            edit.display_type='WIRE'
            edit.show_in_front=True
            edit.hide_render=True
            edit.hide_set(True)
            skin=obj('Skin',co,data['surface'],data['spans'],m)
            skin.hide_select=True
            live_surface(skin,edit,data['indices'],data['factors'])
        else:
            edit=skin=obj('Skin',co,v,data['faces'],m)
            sub=skin.modifiers.new('B | Sculpt cage to limit surface','SUBSURF')
            sub.subdivision_type='CATMULL_CLARK'
            sub.levels=sub.render_levels=2
            sub.quality=5
            sub.use_limit_surface=True
            sub.show_only_control_edges=True
        for group,idx in meta['parts'].items():
            edit.vertex_groups.new(name=group).add(idx,1.,'REPLACE')
        for group,idx in meta['rings'].items():
            edit.vertex_groups.new(name='Ring.'+group).add(idx,1.,'REPLACE')
        edit['instruction']='Edit points only. Keep vertex order and connectivity.'
        if 'before' in data:
            # The unmodified net is the basis. Reversal needs only this one slider.
            basis=edit.shape_key_add(name='Initial',from_mix=False)
            layer=edit.shape_key_add(name='Review adjustments',from_mix=False)
            basis.data.foreach_set('co',np.float32((data['before']-LOCAL_ORIGIN)*.001).ravel())
            layer.data.foreach_set('co',np.float32((v-LOCAL_ORIGIN)*.001).ravel())
            layer.value=1.
            edit.active_shape_key_index=1
    for side,letter in ((1,'R'),(-1,'L')):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=128,ring_count=80,radius=SPEC['eye_radius_mm']*.001,
                   location=(side*.03528,.11155,1.691),calc_uvs=False)
        eye=bpy.context.object
        eye.name='Globe.'+letter
        eye.data.name=eye.name
        for collection in list(eye.users_collection):
            collection.objects.unlink(eye)
        co.objects.link(eye)
        eye.data.materials.append(m)
        eye.data.polygons.foreach_set('use_smooth',np.ones(len(eye.data.polygons),bool))
        eye['purpose']='individual eye surface | hairless neutral form study'
        eye.select_set(False)
    bpy.context.view_layer.objects.active=edit
    if k=='B':
        edit.select_set(True)
    text=bpy.data.texts.new('M01 • READ ME.txt')
    text.write('M01  '+k+'   /   '+meta['stage']+'   •   比較専用・未採用\n'
               '成人男性、無毛、無彩色。眼球は別面。耳根と顎下、頭頂・背面は補完。\n'
               '単位は mm。+X 本人右、+Y 前、+Z 上。カメラは View.art_head ほか。\n'
               +('A.Rails の目をオンにして選択。制御線を編集すると Skin の曲面が追従します。\n'
                 '頂点番号は固定してください。Skin 側の頂点は編集しません。\n' if k=='A' else
                 'Skin の低密度ケージを編集できます。細分化モディファイアは未適用です。\n')
               +('Review adjustments は 0 で初回、1 で修正版。\n' if meta['stage']=='revised' else '')
               +'撮影仕様 SHA256 '+digest(CONFIG)+'\n')
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                sp=area.spaces.active
                sp.region_3d.view_rotation=mathutils.Quaternion((0.,.0,.70710678,.70710678))
                sp.region_3d.view_location=(0,.025,1.664)
                sp.region_3d.view_distance=.508
                sp.region_3d.view_perspective='ORTHO'
                sp.clip_start=.0002
                sp.clip_end=40.
                sp.overlay.show_overlays=False
                sp.shading.color_type='MATERIAL'
    bpy.context.view_layer.update()
    assert len([o for o in scene.objects if o.type=='MESH' and not o.hide_render])==3
    assert bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True,relative_remap=False)=={'FINISHED'}
    print('MODEL',k,out.stat().st_size,digest(out))


if __name__=='__main__':
    construct(*(Path(q).resolve() for q in sys.argv[sys.argv.index('--')+1:]))
