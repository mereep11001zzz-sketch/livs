"""Fixed bpy operations for the LIVS MCP service."""
import json
import math
from pathlib import Path
import sys

import bpy

job, destination, length_arg, hex_color, roughness, metallic = sys.argv[sys.argv.index("--")+1:]
out=Path(destination)
length=float(length_arg)
bones=("Base","Tip")

def save():
    bpy.ops.wm.save_as_mainfile(filepath=str(out))

def blockout():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    n=12; r=0.13*length
    verts=[(r*math.cos(j*math.tau/n),r*math.sin(j*math.tau/n),length*k/4)
           for k in range(5) for j in range(n)]
    faces=[(k*n+j,k*n+(j+1)%n,(k+1)*n+(j+1)%n,(k+1)*n+j)
           for k in range(4) for j in range(n)]
    faces += [tuple(reversed(range(n))),tuple(range(4*n,5*n))]
    mesh=bpy.data.meshes.new("FixtureSurface")
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    obj=bpy.data.objects.new("Fixture",mesh)
    bpy.context.scene.collection.objects.link(obj)
    bpy.context.scene.unit_settings.system="METRIC"
    save()

def define():
    obj=bpy.data.objects["Fixture"]
    extent=max(v.co.z for v in obj.data.vertices)
    data=bpy.data.armatures.new("FixtureBones")
    arm=bpy.data.objects.new("FixtureSkeleton",data)
    bpy.context.scene.collection.objects.link(arm)
    bpy.context.view_layer.objects.active=arm
    bpy.ops.object.mode_set(mode="EDIT")
    base=data.edit_bones.new(bones[0]); base.head=(0,0,0); base.tail=(0,0,extent/2)
    tip=data.edit_bones.new(bones[1]); tip.head=base.tail; tip.tail=(0,0,extent)
    tip.parent=base; tip.use_connect=True
    bpy.ops.object.mode_set(mode="OBJECT")
    save()

def bind():
    obj=bpy.data.objects["Fixture"]
    arm=bpy.data.objects["FixtureSkeleton"]
    z=max(v.co.z for v in obj.data.vertices)
    base,tip=[obj.vertex_groups.new(name=n) for n in bones]
    for v in obj.data.vertices:
        w=max(0,min(1,(v.co.z/z-0.25)/0.5))
        if w<1: base.add([v.index],1-w,"REPLACE")
        if w>0: tip.add([v.index],w,"REPLACE")
    mod=obj.modifiers.new("Armature","ARMATURE"); mod.object=arm
    obj.parent=arm
    p=arm.pose.bones["Tip"]; p.rotation_mode="XYZ"
    p.rotation_euler.x=0; p.keyframe_insert("rotation_euler",frame=1)
    p.rotation_euler.x=math.radians(35); p.keyframe_insert("rotation_euler",frame=16)
    bpy.context.scene.frame_end=16
    bpy.context.scene.frame_set(1)
    save()

def shade():
    obj=bpy.data.objects["Fixture"]
    def linear(channel):
        v=int(channel,16)/255
        return v/12.92 if v<=0.04045 else ((v+0.055)/1.055)**2.4
    color=tuple(linear(hex_color[i:i+2]) for i in (1,3,5))+(1,)
    mat=bpy.data.materials.new("LIVS_PBR_Fixture")
    mat.use_nodes=True
    mat.diffuse_color=color
    mat.roughness=float(roughness)
    mat.metallic=float(metallic)
    node=next(n for n in mat.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
    node.label="LIVS game-compatible PBR"
    node.inputs["Base Color"].default_value=color
    node.inputs["Roughness"].default_value=float(roughness)
    node.inputs["Metallic"].default_value=float(metallic)
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    save()

def hierarchy():
    return [{"armature":o.name,"bones":[{"name":b.name,"parent":b.parent.name if b.parent else None,
             "length_m":round(b.length,6)} for b in list(o.data.bones)[:256]]}
            for o in list(bpy.data.objects) if o.type=="ARMATURE"][:64]

def audit():
    obj=bpy.data.objects["Fixture"]
    arm=bpy.data.objects["FixtureSkeleton"]
    if [b.name for b in arm.data.bones]!=list(bones) or arm.data.bones["Tip"].parent.name!="Base":
        raise RuntimeError("Fixture bone hierarchy mismatch")
    weights=[sum(g.weight for g in v.groups) for v in obj.data.vertices]
    def snapshot(frame):
        bpy.context.scene.frame_set(frame)
        graph=bpy.context.evaluated_depsgraph_get()
        evaluated=obj.evaluated_get(graph)
        return [v.co.copy() for v in evaluated.data.vertices]
    rest,bent=snapshot(1),snapshot(16)
    displacement=max((a-b).length for a,b in zip(rest,bent))
    if max(abs(w-1) for w in weights)>1e-5 or displacement<=0.01:
        raise RuntimeError("Fixture weights or deformation invalid")
    bpy.context.scene.frame_set(1)
    return {"hierarchy":hierarchy(),"vertex_count":len(weights),
            "max_bend_displacement_m":round(displacement,6),"weight_sums_ok":True}

if job=="model_blockout": blockout()
elif job=="define_bones": define()
elif job=="bind_rig": bind()
elif job=="shade_pbr": shade()
elif job=="inspect_rig": out.write_text(json.dumps(audit()))
elif job=="inspect_approved":
    out.write_text(json.dumps({"hierarchy":hierarchy(),"mesh_objects":{
        o.name:len(o.data.vertices) for o in list(bpy.data.objects)[:512] if o.type=="MESH"},
        "note":"Inventory only; cannot establish topology, deformation or visual approval."}))
elif job=="export_glb":
    audit()
    bpy.ops.export_scene.gltf(filepath=str(out),export_format="GLB")
else: raise ValueError("Unknown fixed operation")
