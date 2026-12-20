"""Reorient both thumb arches on copies of P2.41 Adults and Forearm.
Keep CMC and IP fixed. Move the intervening pivot around the CMC-IP
axis, transport their neutral surfaces, then adjust camber for M on
the first metacarpal and the little finger's proximal phalanx.
Run once per old master, using a new output folder.
"""
from pathlib import Path
import bpy,sys,math
from mathutils import Quaternion,Vector

def edit(sex,bilateral):
    rig=bpy.data.objects['Drive.'+sex]
    assert 'thumb_plane_deg' not in rig
    mesh=bpy.data.objects['Structure'+sex] if bilateral else None
    bpy.context.view_layer.objects.active=rig
    rig.hide_set(False)
    bpy.ops.object.mode_set(mode='EDIT')
    angle=ROTATION[sex]
    updates={}
    for side in ('LR' if bilateral else 'L'):
        first=rig.data.edit_bones['Digit0'+side]
        second=rig.data.edit_bones['Mcp0'+side]
        a,b,c=first.head.copy(),second.head.copy(),second.tail.copy()
        assert (b-first.tail).length<1.e-6 and (c-rig.data.edit_bones['Tip0'+side].head).length<1.e-6
        # Blender (x,y,z) maps to game (x,z,-y), preserving handedness.
        turn=Quaternion((c-a).normalized(),math.radians(angle if side=='L' else -angle))
        pivot=a+turn@(b-a)
        for bone,anchor in ((first,a),(second,c)):
            rot=(b-anchor).rotation_difference(pivot-anchor)
            assert abs((pivot-anchor).length-(b-anchor).length)<1.e-6
            updates[bone.name]=(anchor,rot)
        first.tail=pivot
        second.head=pivot
        print(sex,side,angle,'pivot shift (mm)',round(1000*(pivot-b).length,4))
    bpy.ops.object.mode_set(mode='OBJECT')
    rig['thumb_plane_deg']=angle
    if mesh is None:return
    # In the wider M palm the distal thumb shaft touches the web.
    # Closing long fingers exposes the inside of the fifth digit.
    if sex=='M':
        for side in 'LR':
            updates['Digit4'+side]=(Vector(),Quaternion())
    ids={mesh.vertex_groups[k].index:k for k in updates}
    counts={k:0 for k in updates}
    for vert in mesh.data.vertices:
        for group in vert.groups:
            if group.group not in ids:continue
            assert group.weight>.9999
            name=ids[group.group]
            counts[name]+=1
            anchor,rot=updates[name]
            offset=anchor+rot@(vert.co-anchor)-vert.co
            if sex=='M' and name.startswith(('Digit0','Digit4')):
                bone=rig.data.bones[name]
                axis=bone.tail_local-bone.head_local
                fraction=(vert.co+offset-bone.head_local).dot(axis)/axis.length_squared
                sign=1. if name.endswith('L') else -1.
                if name.startswith('Digit0'):
                    center,width=.78,.32
                    camber=Vector((sign*.00087,0.,-.00058))
                else:
                    center,width=.37,.40
                    camber=Vector((sign*.00050,0.,0.))
                offset+=camber*max(0.,1.-((fraction-center)/width)**2)**2
            # Each edited morph still follows its own CMC, MCP and IP offsets.
            for block in mesh.data.shape_keys.key_blocks:
                block.data[vert.index].co+=offset
            vert.co+=offset
    assert set(counts.values())=={90},counts
    mesh.data.update()
    print(mesh.name,counts)

ROTATION={'M':-34.,'F':-43.}
out=Path(sys.argv[-1]).resolve()
assert out.stem==Path(bpy.data.filepath).stem and out.stem in ('Adults','Forearm') and not out.exists()
for sex in 'MF':edit(sex,out.stem=='Adults')
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
