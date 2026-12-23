"""Render auxiliary data from the study for head-only close-ups, including oblique cameras.

No vertex or view changes. A temporary emission override classifies visible surface samples by
their actual Z coordinate so a shoulder behind the chin can be excluded without painting.
"""
import sys
from pathlib import Path
import bpy
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from studio import open_file,readj,objhash,switchview,writej
from optic import HEIGHT
def run(folder,dst,keys):
    root=Path(folder).resolve()
    sha=objhash(root/'study.blend')
    scene=open_file(root/'study.blend')
    md=readj(root/'readback.json')
    assert sha==md['blend_sha256']
    cs=readj(root/'cameras.json')
    assert objhash(root/'cameras.json')==md['cameras_sha256']
    dst=Path(dst).resolve();dst.mkdir(exist_ok=True,parents=True)
    person=md['person']
    # A single transverse cut fixed in millimetres across all head shots and revisions.
    level=HEIGHT[person]-(265 if person=='M01' else 256)
    scene.frame_set(1)
    scene.view_settings.look='None';scene.view_settings.view_transform='Raw'
    scene.view_settings.exposure=0.;scene.view_settings.gamma=1.
    scene.cycles.samples=7
    scene.cycles.use_adaptive_sampling=False
    scene.cycles.max_bounces=0
    scene.render.use_persistent_data=True
    scene.render.dither_intensity=0.
    scene.render.film_transparent=False
    scene.render.image_settings.color_mode='BW'
    scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=0.
    material=bpy.data.materials.new('DV.Aux.WorldHeight')
    material.use_nodes=True
    nt=material.node_tree;nt.nodes.clear()
    geo=nt.nodes.new('ShaderNodeNewGeometry')
    xyz=nt.nodes.new('ShaderNodeSeparateXYZ')
    logic=nt.nodes.new('ShaderNodeMath');logic.operation='GREATER_THAN'
    logic.inputs[1].default_value=level*.001
    emit=nt.nodes.new('ShaderNodeEmission')
    out=nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(geo.outputs['Position'],xyz.inputs[0]);nt.links.new(xyz.outputs[2],logic.inputs[0])
    nt.links.new(logic.outputs[0],emit.inputs['Color']);nt.links.new(emit.outputs[0],out.inputs['Surface'])
    bpy.context.view_layer.material_override=material
    masks={}
    for k in keys:
        cam=cs[k]
        switchview(scene,scene.objects['DV.'+k],k,cam)
        out=dst/(k+'.png')
        scene.render.filepath=str(out);bpy.ops.render.render(write_still=True)
        masks[k]=dict(width=cam['n'],mask_sha256=objhash(out))
    writej(dst/'window.json',dict(person=person,revision=md['revision'],study_sha256=sha,
              cameras_sha256=md['cameras_sha256'],minimum_z_mm=level,frame=1,
              criterion='Visible surface above a fixed world height. Display crop only.',masks=masks))
if __name__=='__main__':
    folder,dst,*keys=sys.argv[sys.argv.index('--')+1:]
    run(folder,dst,keys or ['head_high','head_low'])
