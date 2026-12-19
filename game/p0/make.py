"""blender -b -t 4 --factory-startup --python make.py -- <project> <revision>"""
import bpy as b
import math, sys
from pathlib import Path

out, revision = sys.argv[sys.argv.index("--")+1:]
out = Path(out)
b.ops.wm.read_factory_settings(use_empty=True)
scene = b.context.scene
scene.render.fps = 24
scene.frame_start, scene.frame_end = 0, 48
rig = b.data.objects.new("Pip", b.data.armatures.new("Pip"))
scene.collection.objects.link(rig)
b.context.view_layer.objects.active = rig
rig.select_set(True)
b.ops.object.mode_set(mode="EDIT")
def joint(name, start, end, parent=None):
    j = rig.data.edit_bones.new(name)
    j.head, j.tail = start, end
    if parent:
        j.parent = rig.data.edit_bones[parent]

joint("Root", (0,0,0), (0,0,.6))
joint("Head", (0,0,.93), (0,0,1.45), "Root")
for s in (-1,1):
    joint("Arm"+str(s+1), (s*.35,0,.86), (s*.35,0,.4), "Root")
    joint("Leg"+str(s+1), (s*.17,0,.49), (s*.17,0,.09), "Root")
b.ops.object.mode_set(mode="OBJECT")
rig.select_set(False)
palette = {}
parts = []
def part(bone, pos, dims, color, bevel=.04):
    b.ops.mesh.primitive_cube_add(size=1, location=pos)
    ob = b.context.object
    ob.scale = dims
    b.ops.object.transform_apply(location=False, rotation=False, scale=True)
    m = ob.modifiers.new("Round", "BEVEL")
    m.width, m.segments = bevel, 5
    b.ops.object.modifier_apply(modifier=m.name)
    for p in ob.data.polygons:
        p.use_smooth = p.area < .003
    if color not in palette:
        mat = b.data.materials.new("Shell_"+color)
        mat.diffuse_color = tuple((x/255)**2.2 for x in bytes.fromhex(color))+(1,)
        mat.roughness = .54
        palette[color] = mat
    ob.data.materials.append(palette[color])
    if bone:
        ob.vertex_groups.new(name=bone).add(list(range(len(ob.data.vertices))),1,'REPLACE')
    parts.append(ob)

def join(name):
    b.ops.object.select_all(action="DESELECT")
    for o in parts:
        o.select_set(True)
    b.context.view_layer.objects.active = parts[0]
    b.ops.object.join()
    ob = b.context.object
    ob.name = name
    b.ops.object.transform_apply(location=True, rotation=True, scale=True)
    parts.clear()
    return ob

def export(name, anim=False):
    b.ops.export_scene.gltf(filepath=str(out/(name+".glb")), export_format="GLB",
        use_selection=True, export_animations=anim, export_frame_range=True,
        export_force_sampling=True, export_yup=True)

ivory, ocean, ink, gold = "fff3cc","259d9a","183048","ff962e"
part("Root",(0,0,.69),(.61,.46,.61),ocean,.16)
part("Root",(0,-.23,.71),(.38,.08,.27),ivory,.04)
part("Root",(0,.23,.71),(.46,.24,.44),gold,.095)
part("Root",(0,.354,.76),(.36,.03,.06),ivory,.01)
part("Head",(0,0,1.25),(.92,.68,.61),ivory,.19)
part("Head",(0,-.266,1.24),(.76,.2,.41),ink,.098)
part("Head",(0,0,1.615),(.04,.04,.18),ink,.015)
part("Head",(0,0,1.715),(.135,.135,.135),gold,.066)
for s in (-1,1):
    a, l = "Arm"+str(s+1), "Leg"+str(s+1)
    part("Head",(s*.164,-.37,1.25),(.07,.032,.154),"96fff2",.015)
    part("Head",(s*.452,0,1.24),(.115,.29,.28),ocean,.054)
    if revision != "1":
        part("Head",(s*.513,0,1.24),(.024,.154,.14),gold,.011)
    part(a,(s*.394,0,.72),(.172,.23,.38),ivory,.083)
    part(a,(s*.394,0,.505),(.19,.232,.165),ink,.079)
    part(l,(s*.161,0,.33),(.183,.23,.31),ink,.075)
    part(l,(s*.161,-.04,.129),(.267,.425,.251),ivory,.096)
    part(l,(s*.161,-.04,.052),(.264,.414,.087),ocean,.04)
skin = join("Shell")
skin.parent = rig
skin.modifiers.new("Skin","ARMATURE").object = rig
rig.select_set(True)
export("pip")
for fr, angle in [(0,0),(24,1.28),(48,0)]:
    p = rig.pose.bones["Arm2"]
    p.rotation_mode = "XYZ"
    p.rotation_euler.x = angle
    p.keyframe_insert(data_path="rotation_euler",frame=fr)
rig.animation_data.action.name = "Bend"
scene.frame_set(0)
export("bend",True)
part(None,(0,0,.3),(.86,.63,.6),gold,.17)
part(None,(0,0,.63),(.3,.34,.26),gold,.09)
part(None,(0,0,.77),(.42,.42,.09),gold,.04)
join("Vase")
export("vase")
print("PIP_EXPORT",revision)
