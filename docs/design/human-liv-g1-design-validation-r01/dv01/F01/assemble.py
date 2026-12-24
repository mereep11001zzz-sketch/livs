"""DV01 F01 | Import the independently generated meshes into an empty file."""
import bpy
import numpy as np
import sys
from pathlib import Path

args = sys.argv[sys.argv.index('--')+1:]
archive = np.load(args[0])
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'
scene.unit_settings.scale_length = 1.
scene.unit_settings.length_unit = 'MILLIMETERS'
scene.frame_start, scene.frame_end = 1,2
materials = []
for name, level, rough in [
    ('Clay',.44,.68),('Arch',.057,.77),('Margin',.029,.76),
    ('Vermilion',.259,.66),('Sclera',.629,.34),('Iris',.081,.234),
    ('Limbus',.029,.23),('Pupil',.008,.229),('Knit',.24,.77), ('Binding',.198,.74),
    ('Neutral edge',.44,.71)
]:
    m = bpy.data.materials.new(name=name)
    m.use_nodes = True
    m.diffuse_color = (level,level,level,1.)
    bs = m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value = m.diffuse_color
    bs.inputs['Roughness'].default_value = rough
    bs.inputs['IOR'].default_value = 1.40
    if name=='Neutral edge':
        tone = m.node_tree.nodes.new('ShaderNodeAttribute')
        tone.attribute_name = 'NeutralTone'
        tone.location = (-560,160)
        m.node_tree.links.new(tone.outputs['Fac'],bs.inputs['Base Color'])
    materials.append(m)

wear = bpy.data.collections.new('Underwear')
body = bpy.data.collections.new('F01')
for col in (body,wear):
    scene.collection.children.link(col)


def add_mesh(name):
    p = archive[name]
    t = archive[name+'_T']
    mi = archive[name+'_M']
    me = bpy.data.meshes.new(name)
    ob = bpy.data.objects.new(name,me)
    (wear if name in ('Bra','Briefs') else body).objects.link(ob)
    me.vertices.add(len(p))
    me.vertices.foreach_set('co',(p*.001).astype(np.float32).ravel())
    me.loops.add(t.size)
    me.loops.foreach_set('vertex_index',t.astype(np.int32).ravel())
    me.polygons.add(len(t))
    me.polygons.foreach_set('loop_start',np.arange(0,t.size,3,dtype=np.int32))
    indices, remap = np.unique(mi,return_inverse=True)
    for idx in indices:
        me.materials.append(materials[int(idx)])
    me.polygons.foreach_set('material_index',remap.astype(np.int32).ravel())
    me.polygons.foreach_set('use_smooth',np.ones(len(t),bool))
    if name+'_G' in archive:
        value = me.attributes.new('NeutralTone','FLOAT','POINT')
        value.data.foreach_set('value',archive[name+'_G'].astype(np.float32))
    me.update(calc_edges=True)
    if me.validate(verbose=True):
        raise RuntimeError(name+' required repair')
    if name+'_A' in archive:
        ob.shape_key_add(name='Standing',from_mix=False)
        key = ob.shape_key_add(name='A',from_mix=False)
        key.data.foreach_set('co',(archive[name+'_A']*.001).astype(np.float32).ravel())
        for frame in (1,2):
            key.value = frame-1
            key.keyframe_insert('value',frame=frame)
    return ob


for key in archive:
    if key.endswith('_T'):
        obj = add_mesh(key[:-2])
scene.frame_set(1)
bpy.context.view_layer.objects.active=bpy.data.objects['Body']
scene['person'] = 'F01'
scene['version'] = 'DV01-04'
scene['usage'] = 'Independent design study | 1 standing, 2 A pose'
if len(args)>1:
    bpy.ops.wm.save_as_mainfile(filepath=str(Path(args[1]).resolve()), compress=True)
