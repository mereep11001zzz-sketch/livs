"""Non-human surface anchor and shader design fixture. Blender 4.3.2."""
import bpy, math, json, os
from mathutils import Vector
from pathlib import Path
ROOT=Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
marks=[("mole-A",.27,.34,.021,0),("mole-B",.74,.69,.031,1),
       ("freckle-A",.46,.71,.013,0),("freckle-B",.49,.77,.009,0),
       ("freckle-C",.53,.69,.011,0),("spot-A",.65,.28,.052,0)]
mat=bpy.data.materials.new("ID13-14 UV specimen | not human skin")
mat.use_nodes=True
n=mat.node_tree.nodes; l=mat.node_tree.links
p=n.get("Principled BSDF");p.inputs["Roughness"].default_value=.59
uv=n.new("ShaderNodeUVMap");uv.uv_map="PermanentSurface"
color=(.55,.29,.18,1)
last=None; bumpmask=None
for mid,u,v,r,raised in marks:
    dist=n.new("ShaderNodeVectorMath");dist.operation="DISTANCE";dist.inputs[1].default_value=(u,v,0)
    l.new(uv.outputs["UV"],dist.inputs[0])
    ramp=n.new("ShaderNodeMapRange");ramp.clamp=True;ramp.interpolation_type="SMOOTHSTEP"
    ramp.inputs["From Min"].default_value=r*.55;ramp.inputs["From Max"].default_value=r
    ramp.inputs["To Min"].default_value=1;ramp.inputs["To Max"].default_value=0;l.new(dist.outputs["Value"],ramp.inputs["Value"])
    mix=n.new("ShaderNodeMixRGB");mix.label=mid;mix.inputs[1].default_value=color
    if last:l.new(last.outputs[0],mix.inputs[1])
    mix.inputs[2].default_value=(.10,.045,.025,1) if mid.startswith("mole") else ((.26,.12,.06,1) if mid.startswith("freckle") else (.39,.18,.08,1))
    l.new(ramp.outputs[0],mix.inputs[0])
    last=mix
    if raised:bumpmask=ramp.outputs[0]
l.new(last.outputs[0],p.inputs["Base Color"])
bump=n.new("ShaderNodeBump");bump.inputs["Strength"].default_value=.45;bump.inputs["Distance"].default_value=.003;l.new(bumpmask,bump.inputs["Height"]);l.new(bump.outputs["Normal"],p.inputs["Normal"])

def position(u,v,deform):
    if not deform:return ((u-.5)*.10,(v-.5)*.10,0)
    return ((u-.5)*.13,(v-.5)*.085,.013*math.sin(math.pi*u)*math.sin(math.pi*v))
def grid(name,N,deform,x):
    verts=[position(i/N,j/N,deform) for j in range(N+1) for i in range(N+1)]
    faces=[]
    for j in range(N):
        for i in range(N):
            a=j*(N+1)+i;faces.extend([(a,a+1,a+N+2),(a,a+N+2,a+N+1)])
    me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update()
    ob=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(ob);ob.location.x=x
    layer=me.uv_layers.new(name="PermanentSurface")
    for poly in me.polygons:
        poly.use_smooth=True
        for li in poly.loop_indices:
            idx=me.loops[li].vertex_index;layer.data[li].uv=(idx%(N+1)/N,idx//(N+1)/N)
    me.materials.append(mat);ob["surface_region"]="fixture";ob["surface_version"]=1
    return ob
grids=[grid("reference",64,False,-.15),grid("deformed",64,True,0),grid("low tessellation",12,True,.15)]
# Invert UV using triangles of actual saved mesh. Unique interior triangle expected, not a search by nearest vertex.
def locate(ob,u,v):
    matches=[]
    for p in ob.data.polygons:
        uv=[ob.data.uv_layers["PermanentSurface"].data[i].uv for i in p.loop_indices]
        a,b,c=uv;den=(b.y-c.y)*(a.x-c.x)+(c.x-b.x)*(a.y-c.y)
        if abs(den)<1e-14:continue
        A=((b.y-c.y)*(u-c.x)+(c.x-b.x)*(v-c.y))/den
        B=((c.y-a.y)*(u-c.x)+(a.x-c.x)*(v-c.y))/den
        C=1-A-B
        if min(A,B,C)>=-1e-8:
            xyz=sum((ob.data.vertices[i].co*w for i,w in zip(p.vertices,(A,B,C))),Vector())
            matches.append((p.index,xyz))
    # For edge hits, duplicate coordinates on adjacent faces are valid if unique 3D point; incompatible hits fail.
    if not matches:return None,"outside"
    if max((xyz-matches[0][1]).length for _,xyz in matches)>1e-7:return None,"ambiguous"
    return matches[0][1],"ok"
rows=[];checks=[]
for ob in grids:
    deform=ob.name!="reference"
    for mid,u,v,r,raised in marks:
        xyz,status=locate(ob,u,v)
        expected=Vector(position(u,v,deform))
        err=(xyz-expected).length*1000
        rows.append({"mesh":ob.name,"mark":mid,"uv":[u,v],"position_mm":[round(t*1000,7) for t in xyz],"error_mm":round(err,7)})
        checks.append([ob.name+"/"+mid,status=="ok" and err<.3])
    checks.append([ob.name+"/outside",locate(ob,1.1,.5)[1]=="outside"])
for ob in grids: checks.append([ob.name+"/material",ob.data.materials[0]==mat])
checks.append(["all anchor ids unique",len(set(m[0] for m in marks))==len(marks)])
assert all(c[1] for c in checks),checks
sc=bpy.context.scene; sc.render.engine="CYCLES";sc.cycles.device="CPU";sc.cycles.samples=24;sc.cycles.use_denoising=False
sc.render.resolution_x=1260;sc.render.resolution_y=430;sc.render.resolution_percentage=100
sc.world=bpy.data.worlds.new("World");sc.world.use_nodes=True;sc.world.node_tree.nodes["Background"].inputs[0].default_value=(.23,.23,.23,1)
sc.world.node_tree.nodes["Background"].inputs[1].default_value=.6
bpy.ops.object.camera_add(location=(0,0,.65));camera=bpy.context.object;camera.rotation_euler=(0,0,0);camera.data.type="ORTHO";camera.data.ortho_scale=.46;sc.camera=camera
bpy.ops.object.light_add(type="AREA",location=(-.18,.17,.28));light=bpy.context.object;light.rotation_euler=(Vector((0,0,0))-light.location).to_track_quat("-Z","Y").to_euler();light.data.energy=15;light.data.shape="DISK";light.data.size=.18
sc.view_settings.view_transform="AgX"
sc.render.image_settings.file_format="PNG";sc.render.filepath=str(ROOT/"surface-render.png")
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/"surface-fixture.blend"),compress=True)
bpy.ops.render.render(write_still=True)
(ROOT/"results.json").write_text(json.dumps({"blender":bpy.app.version_string,"marks":marks,"tests":checks,"anchor_rows":rows,"max_error_mm":max(r["error_mm"] for r in rows),"purpose":"artificial non-human UV patch, not anatomy or real skin"},indent=2))
