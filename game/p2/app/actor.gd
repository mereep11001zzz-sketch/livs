extends Node3D

var toes=preload("res://toe_roll.gd").new()
const KneeTrack=preload("res://knee_track.gd")
var rig=Skeleton3D.new()
var meshes=[]
var meta
var rest={}
var corr=[{},{}]
var lifted=0.0
var crouched=0.0
var knee=[{},{}]
const HIP_SHAPES=["HipMid","HipL","HipR"]
var hip_fields=[[{},{},{}],[{},{},{}]]
var hip_amount=[0.,0.,0.]
var flex_zone=[PackedByteArray(),PackedByteArray()]
var flex_keys=[[{},{},{},{}],[{},{},{},{}]]
var flex_weights=[0.,0.,0.,0.]
const FLEX=["FlexL","FoldL","FlexR","FoldR"]
var elbow_shape=[[{},{}],[{},{}]]
var elbow_amount=Vector2.ZERO
var corrective=true
var special=false
var sex
var layer=0
var planar=false
var far_view=false
var options={}
var hair
var eyes=[]
var brows=MeshInstance3D.new()
var expression=preload('res://expression.gd').new()
var lid=0.0
var mouth=0.0
var soles=[[],[]]
var pads=[[],[]]
var orig=[]
var wts=[]
var idx=[]
var shape_names=[]
var materials=[]
var body
var face_root=Node3D.new()
var scalp
var top
var support=[]
var last=0.0
static var library={}
static func bytes(f):
    return f.get_buffer(f.get_32())
static func info(f):
    return JSON.parse_string(bytes(f).get_string_from_utf8())
static func load_data(tag):
    if library.has(tag):return library[tag]
    var f=FileAccess.open("res://"+tag+".bin",FileAccess.READ)
    var data=[info(f)]
    for n in (2 if (tag.ends_with("X") or tag=="Growth") else 5):
        var ar=[]
        ar.resize(Mesh.ARRAY_MAX)
        ar[0]=bytes(f).to_vector3_array()
        ar[1]=bytes(f).to_vector3_array()
        ar[Mesh.ARRAY_BONES]=bytes(f).to_int32_array()
        ar[Mesh.ARRAY_WEIGHTS]=bytes(f).to_float32_array()
        ar[Mesh.ARRAY_INDEX]=bytes(f).to_int32_array()
        var keys={}
        for k in info(f):
            keys[k]=[bytes(f).to_int32_array(),bytes(f).to_vector3_array()]
        # Bind the plantar correction once. Edited shapes use the seated
        # neutral heel as their reference, in both LODs.
        if keys.has("HeelSeat"):
            var seat=keys.HeelSeat
            for j in seat[0].size():ar[0][seat[0][j]]+=seat[1][j]
            var dn=keys.HeelSeatNormal
            for j in dn[0].size():
                var id=dn[0][j]
                ar[1][id]=(ar[1][id]+dn[1][j]).normalized()
            keys.erase("HeelSeat")
            keys.erase("HeelSeatNormal")
        if keys.has("Pigment"):preload("res://expression.gd").tint(ar,keys.Pigment)
        data.append([ar,keys])
    assert(f.get_position()==f.get_length())
    library[tag]=data
    return data
func vec(a):return Vector3(a[0],a[1],a[2])
func material(c):
    var m=StandardMaterial3D.new()
    m.albedo_color=Color(c)
    m.roughness=.77
    return m
func setup(tag):
    sex=tag
    special=tag.ends_with('X') or tag=='Growth'
    var data=load_data(tag)
    meta=data[0]
    add_child(rig)
    for b in meta.bones:
        rest[b[0]]=vec(b[2])
        var i=rig.add_bone(b[0])
        var p=Vector3.ZERO
        if b[1]!="":
            rig.set_bone_parent(i,rig.find_bone(b[1]))
            p=rest[b[1]]
        rig.set_bone_rest(i,Transform3D(Basis.IDENTITY,rest[b[0]]-p))
    rig.reset_bone_poses()
    var sk=rig.create_skin_from_rest_transforms()
    for i in (2 if special else 5):
        var m=MeshInstance3D.new()
        rig.add_child(m)
        m.skeleton=NodePath("..")
        m.skin=sk
        m.material_override=material(["e1bda5","e1bda5","f1ddbb","ba5748","ecac54"][i])
        if i<2 and tag!='Growth':m.material_override.vertex_color_use_as_albedo=true
        meshes.append(m)
        var ar=data[i+1][0]
        orig.append(ar[0])
        idx.append(ar[Mesh.ARRAY_BONES])
        wts.append(ar[Mesh.ARRAY_WEIGHTS])
        if i>=2:
            m.mesh=ArrayMesh.new()
            m.mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,ar)
        else:
            flex_zone[i].resize(ar[0].size())
            for j in ar[0].size():
                var v=ar[0][j]
                if meta.has("knee") and absf(v.y-rest.ShinL.y)<.17:flex_zone[i][j]=1
                if v.y<.035:soles[i].append(j)
                if v.x>.24 and v.y<rest.HandL.y-.035:pads[i].append(j)
    cache_triangles()
    shape_names=data[1][1].keys()
    add_child(face_root)
    face_root.add_child(brows)
    var tint=material("ffffff")
    tint.cull_mode=BaseMaterial3D.CULL_DISABLED
    tint.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
    tint.vertex_color_use_as_albedo=true
    brows.material_override=tint
    for d in [-1,1]:
        var e=vec(meta.eye if sex=="Growth" else meta.face.center)-rest.Head
        e.x*=d
        var radius=.029 if sex=="Growth" else meta.face.radius
        var eye=orb(e,Vector3.ONE*radius,"fff6e7")
        eye.mesh.radial_segments=48
        eye.mesh.rings=28
        eye.material_override=expression.eye_material()
        eyes.append(eye)
    if sex=="Growth":brows.hide()
    else:expression.mount(self)
    standard=rest.duplicate()
    top=vec(meta.crown)
    update_body({})
    set_layer(0)
func orb(pos,radii,col,par=face_root):
    var o=MeshInstance3D.new()
    var sp=SphereMesh.new()
    sp.radial_segments=24
    sp.rings=14
    sp.radius=1.0
    sp.height=2.0
    o.mesh=sp
    par.add_child(o)
    o.position=pos if par==face_root else pos/.032
    o.scale=radii if par==face_root else radii/.032
    o.material_override=material(col)
    return o
# Surface-following eyebrows. A change in face proportions invalidates both LODs.
var brow_meshes=[null,null]
var brow_key=[]
var brow_surfaces=[null,null]
func fit_brows(lod):
    var pos=orig[lod]
    var eye=eye_origin()
    if not brow_surfaces[lod]:
        var ix=library[sex][lod+1][0][Mesh.ARRAY_INDEX]
        var region=[]
        for n in range(0,ix.size(),3):
            var q=pos[ix[n]]
            if q.z>.015 and q.y>eye.y-.033 and q.y<eye.y+.115:
                region.append([ix[n],ix[n+1],ix[n+2]])
        brow_surfaces[lod]=region
    var vs=PackedVector3Array()
    var tri=PackedInt32Array()
    var colors=PackedColorArray()
    for side in [-1,1]:
        var brow_start=vs.size()
        for j in 17:
            var t=j/16.
            var arch=.0038*sin(t*PI)-.0035*t*t
            var half_width=.00025+.0037*pow(maxf(0.,sin(t*PI)),.47)*(1.-.61*t)
            for row in [-1,0,1]:
                var x=side*(eye.x-.022+.046*t)
                var y=eye.y+.033+.007*val("Brow")+arch+row*half_width
                var ray=Vector3(x,y,.27)
                var best=-1.
                for ids in brow_surfaces[lod]:
                    var u=pos[ids[0]]
                    if absf(u.x-x)>.066 or absf(u.y-y)>.061:continue
                    var point=Geometry3D.ray_intersects_triangle(ray,Vector3.FORWARD,u,pos[ids[1]],pos[ids[2]])
                    if point!=null:best=maxf(best,point.z)
                if best<0:
                    push_error("Brow lost its surface")
                    return null
                vs.append(Vector3(x,y,best+.0009+.00045*(1-abs(row)))-rest.Head)
                colors.append(Color("593729").lerp(Color("321e1a"),.8*t))
            if j>0:
                for row in 2:
                    var v=brow_start+3*j+row
                    tri.append_array(PackedInt32Array([v-3,v,v+1,v-3,v+1,v-2]))
    var data=[]
    data.resize(Mesh.ARRAY_MAX)
    data[0]=vs
    data[Mesh.ARRAY_COLOR]=colors
    data[Mesh.ARRAY_INDEX]=tri
    var mesh=ArrayMesh.new()
    mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,data)
    return mesh
func fit_face():
    if sex=="Growth":return
    var shape=[val("Brow"),val("Lid"),val("Nose"),val("Cheek"),val("Age")]
    if shape==brow_key:return
    brow_key=shape
    for i in 2:brow_meshes[i]=fit_brows(i)
var tissues_dirty=true
func set_layer(i):
    realize_skin(int(far_view))
    if i>0:ensure_tissues()
    layer=i
    for j in meshes.size():meshes[j].visible=(j==int(far_view) if i==0 else j>=2 and j<=i+1)
    face_root.visible=i==0
    body=meshes[int(far_view)]
    if sex!="Growth":brows.mesh=brow_meshes[int(far_view)]
func val(k):return float(options.get(k,0))
var allocation=[{},{}]
var volume_target={}
const Budget=preload('res://depot.gd')
func edit_weights():
    var edits=options.duplicate()
    if val("Biceps")<0:edits.Biceps=val("Biceps")*.45
    if val("Chest")<0:edits.Chest=val("Chest")*.34
    if val("Pectoral")<0:edits.Pectoral=val("Pectoral")*.5
    if val("Wrist")<0:edits.Wrist=val("Wrist")*.58
    return edits
var curtain_fit=0.
var standard={}
var current_rest={}
func rebind():
    if sex=="Growth":return
    var dimensions={}
    for k in meta.segments:
        if val(k)!=0.:dimensions[k]=val(k)
    if dimensions==current_rest:return
    current_rest=dimensions
    rest=standard.duplicate()
    for key in dimensions:
        for n in meta.segments[key]:
            rest[n]+=vec(meta.segments[key][n])*dimensions[key]
    for b in meta.bones:
        var parent=rest[b[1]] if b[1]!="" else Vector3.ZERO
        rig.set_bone_rest(rig.find_bone(b[0]),Transform3D(Basis.IDENTITY,rest[b[0]]-parent))
    rig.reset_bone_poses()
    var binding=rig.create_skin_from_rest_transforms()
    for model in meshes:model.skin=binding
    test_edges.clear()
func head_ratio():
    return (top.y-rest.Head.y)/(top.y-standard.Head.y)
func eye_origin():
    return vec(meta.eye)+rest.Head-standard.Head
func profile_height(y):
    # The horizontal inspection plane follows the individual chest landmarks.
    var u=inverse_lerp(standard.Ribs.y,standard.ArmL.y+.008,y)
    return lerpf(rest.Ribs.y,rest.ArmL.y+.008,u)
func update_body(values):
    toes.tables.clear()
    options=values.duplicate()
    rebind()
    # Use the measured maximum forward excursion inside the long-hair corridor.
    curtain_fit=0.
    scale.y=1+val("Height")*.1
    for i in 2:
        var src=library[sex][i+1]
        var ar=src[0].duplicate()
        var verts=ar[0].duplicate()
        var edits=edit_weights()
        if sex!="Growth":
            expression.fit(i,src[1],val("Lid"))
            volume_target=Budget.targets(sex,options)
            allocation[i]=Budget.solve(meta.depots[i],volume_target,edits)
        # Finish the rest cage before creating normalized blink and pose targets.
        var normal=ar[1].duplicate()
        for k in src[1]:
            var weight=allocation[i].get(k,edits.get(k,0.))
            if weight==0:continue
            var edit=src[1][k]
            for n in edit[0].size():verts[edit[0][n]]+=edit[1][n]*weight
            if src[1].has(k+"Normal"):
                var dn=src[1][k+"Normal"]
                for n in dn[0].size():
                    var j=dn[0][n]
                    normal[j]=(normal[j]+dn[1][n]*weight).normalized()
        # On wide, thin palms the opposed metacarpal otherwise exits
        # the skin. Feather this local edit into the thenar pad, keeping
        # the crease between digit and palm clear on the smaller cage.
        if val("Hand")>0. and sex!="Growth":
            for j in src[1].Hand[0]:
                var side="L" if verts[j].x>0 else "R"
                if not standard.has("Digit0"+side):continue
                var c=standard["Digit0"+side].lerp(standard["Mcp0"+side],.64)
                var d=ar[0][j].distance_to(c)
                var amount=(1.-smoothstep(.017,.039,d))*val("Hand")*(.45+.55*maxf(0.,-val("PalmDepth")))
                if sex.begins_with("F"):
                    var rel=ar[0][j]-standard["Digit0"+side]
                    var medial=smoothstep(.005,.014,rel.x*(-1. if side=="L" else 1.))
                    var beyond=smoothstep(0.024,0.033,-rel.y)
                    amount*=maxf(medial,beyond)
                verts[j]+=normal[j]*amount*0.0036
        ar[1]=normal
        ar[0]=verts
        orig[i]=verts
        if i==0 and sex!="Growth":
            var front=0.
            var base=src[0][0]
            if not options.is_empty():
                for j in src[1].RibDepth[0]:
                    if base[j].z>.047 and base[j].y>standard.Ribs.y-.112 and base[j].y<standard.ArmL.y:
                        front=maxf(front,verts[j].z-base[j].z)
            curtain_fit=clampf((.006+front*1.36)/.085,0.,1.)
        pending_skin[i]=ar
    if sex!="Growth":pinch_fit()
    if sex=='Growth':
        for i in 2:meshes[i].material_override=material('87afbd')
    fit_face()
    tissues_dirty=true
    set_layer(layer)

# Shape data and contact references stay current in both resolutions. Only
# expand morph arrays and upload triangles when that resolution is requested.
var pending_skin=[null,null]
func realize_skin(i):
    var ar=pending_skin[i]
    if ar==null:return
    pending_skin[i]=null
    var verts=ar[0]
    var normal=ar[1]
    var src=library[sex][i+1]
    var bs=[]
    var am=ArrayMesh.new()
    am.blend_shape_mode=Mesh.BLEND_SHAPE_MODE_NORMALIZED
    for k in src[1]:
        var key=src[1][k]
        if k in ["Blink","HalfBlink","Raise","Squat"]:
            if k=="Squat":
                for j in key[0].size():knee[i][key[0][j]]=key[1][j]
            if k=="Raise":
                for j in key[0].size():corr[i][key[0][j]]=key[1][j]
            var d=verts.duplicate()
            for n in key[0].size():d[key[0][n]]+=key[1][n]
            var shape=[]
            shape.resize(Mesh.ARRAY_MAX)
            shape[0]=expression.adjust(k,src[1],d)
            shape[1]=expression.normals(ar[1],src[1][k+"Normal"]) if src[1].has(k+"Normal") else ar[1]
            bs.append(shape)
            am.add_blend_shape(k)
    if sex!="Growth":
        pressure_key(i,ar,am,bs)
        for pose_id in 5:
            var name_key=["ElbowReach","ElbowCarry","WalkLeft","WalkRight","Advance"][pose_id]
            var change=src[1][name_key]
            var edit=verts.duplicate()
            var cache=elbow_shape[i][pose_id] if pose_id<2 else stride_shape[i][pose_id-2]
            for j in change[0].size():
                var id=change[0][j]
                cache[id]=change[1][j]
                edit[id]+=change[1][j]
            var morph=[]
            morph.resize(Mesh.ARRAY_MAX)
            morph[0]=edit
            morph[1]=expression.normals(normal,src[1][name_key+"Normal"])
            am.add_blend_shape(name_key)
            bs.append(morph)
        if rest.has("Toe1L"):toes.attach(self,i,am,bs,verts,normal)
        if meta.has("knee"):
            assert(bs.size()==12)
            for slot in 7:
                var name_key=FLEX[slot] if slot<4 else HIP_SHAPES[slot-4]
                var change=src[1][name_key]
                var edit=verts.duplicate()
                var cache=flex_keys[i][slot] if slot<4 else hip_fields[i][slot-4]
                for j in change[0].size():
                    var id=change[0][j]
                    cache[id]=change[1][j]
                    edit[id]+=change[1][j]
                var morph=[]
                morph.resize(Mesh.ARRAY_MAX)
                morph[0]=edit
                morph[1]=expression.normals(normal,src[1][name_key+"Normal"])
                am.add_blend_shape(name_key)
                bs.append(morph)
    if not special:belly.attach(self,i,ar,am,bs)
    am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,ar,bs)
    meshes[i].mesh=am

func pivot(n):
    return rig.get_bone_global_pose(rig.find_bone(n))
func rotate_joint(n,axis,angle):
    rig.set_bone_pose_rotation(rig.find_bone(n),Quaternion(axis,angle))
func translate_joint(n,delta):
    var k=rig.find_bone(n)
    rig.set_bone_pose_position(k,rig.get_bone_rest(k).origin+delta)
func resize_joint(n,v):rig.set_bone_pose_scale(rig.find_bone(n),v)
var stride_shape=[[{},{},{}],[{},{},{}]]
var advance=0.
var gait=0.
func deform(j,trans):
    var a=int(far_view)
    var v=orig[a][j]
    if belly.weights[a]!=0.:v+=belly.offset(a,j)
    var side=int(v.x<0.)
    if toes.amount[side]>0. and toes.pads[a][side].has(j):v+=toes.amount[side]*toes.pads[a][side][j]
    if expression.deltas[a].has(j):v+=expression.at(a,j)
    if pressure>0 and pressed[a].has(j):v+=pressure*pressed[a][j]
    if lifted>0. and corr[a].has(j):v+=lifted*corr[a][j]
    if elbow_amount.x>0. and elbow_shape[a][0].has(j):v+=elbow_amount.x*elbow_shape[a][0][j]
    if elbow_amount.y>0. and elbow_shape[a][1].has(j):v+=elbow_amount.y*elbow_shape[a][1][j]
    if advance>0. and stride_shape[a][2].has(j):v+=advance*stride_shape[a][2][j]
    if gait!=0.:
        var step_key=stride_shape[a][int(gait<0.)]
        if step_key.has(j):v+=absf(gait)*step_key[j]
    if flex_zone[a][j]:
        var offset=2*int(orig[a][j].x<0.)
        for k in [offset,offset+1]:
            if flex_weights[k]>0. and flex_keys[a][k].has(j):v+=flex_weights[k]*flex_keys[a][k][j]
    if crouched>0. and knee[a].has(j):v+=crouched*knee[a][j]
    if meta.has("knee"):
        for i in 3:
            if hip_amount[i]>0. and hip_fields[a][i].has(j):v+=hip_fields[a][i][j]*hip_amount[i]
    var out=Vector3.ZERO
    for k in range(4*j,4*j+4):out+=(trans[idx[a][k]]*v)*wts[a][k]
    return out
func transforms():
    var arr=[]
    for k in rig.get_bone_count():
        var t=rig.get_bone_global_pose(k)
        t.origin-=t.basis*rest[rig.get_bone_name(k)]
        arr.append(t)
    return arr
var measure_feet=false
var region_height=[0.,0.,0.,0.]
func place():
    var low=[9.0,9.0]
    var split=[9.,9.,9.,9.]
    var tr=transforms()
    var lod=int(far_view)
    var base:PackedVector3Array=orig[lod]
    var bones:PackedInt32Array=idx[lod]
    var weights:PackedFloat32Array=wts[lod]
    # The adult foot is outside the other animated shape fields.
    # Evaluate all sole vertices, bypass upper-body lookups and zero weights.
    var pad=toes.pads[lod]
    var amounts=toes.amount
    for j in soles[lod]:
        var v=Vector3.ZERO
        if sex=="Growth":
            v=deform(j,tr)
        else:
            var p=base[j]
            var side=int(p.x<0.)
            if amounts[side]>0. and pad[side].has(j):p+=amounts[side]*pad[side][j]
            var off=4*j
            v=(tr[bones[off]]*p)*weights[off]
            for k in range(off+1,off+4):
                if weights[k]!=0.:v+=(tr[bones[k]]*p)*weights[k]
        var i=int(v.x>0)
        low[i]=minf(low[i],v.y)
        if measure_feet:
            var k=i*2+int(base[j].z>.040)
            split[k]=minf(split[k],v.y)
    position.y=-minf(low[0],low[1])*scale.y
    if measure_feet:
        for j in 4:region_height[j]=split[j]*scale.y+position.y
    support=[low[0]*scale.y+position.y,low[1]*scale.y+position.y]
func aim(n,next,target):
    var k=rig.find_bone(n)
    var axis=(rest[next]-rest[n]).normalized()
    var local=rig.get_bone_global_pose(rig.get_bone_parent(k)).basis.inverse()*(target-pivot(n).origin)
    rig.set_bone_pose_rotation(k,Quaternion(axis,local.normalized()))
func reach(wrist,amount,clearance):
    var a=pivot("ArmL").origin
    var axis=(wrist-a).normalized()
    var b=rest.ArmL.distance_to(rest.ForeL)
    var c=rest.ForeL.distance_to(rest.HandL)
    var dist=clampf(wrist.distance_to(a),abs(b-c)+.001,b+c-.001)
    var u=(b*b+dist*dist-c*c)/(2*dist)
    var q=pinch_rotations(0)[0]
    # The hand direction sets a pole on the circle of reachable elbow positions.
    var palm=q*(rest.Digit2L-rest.HandL).normalized()
    # While clearing the object keep the elbow behind the wrist. During
    # descent move toward the pole that reduces the forearm/palm angle.
    var pole=(-palm).lerp(Vector3(1,-.55,-.68),.14+.8*clearance)
    var elbow=a+axis*u+pole.slide(axis).normalized()*sqrt(maxf(0,b*b-u*u))
    var before=pivot("HandL").origin
    aim("ArmL","ForeL",pivot("ForeL").origin.lerp(elbow,amount))
    aim("ForeL","HandL",before.lerp(wrist,amount))
    # Rotate about the forearm's own long axis. Do not add this twist to
    # the final world-space finger orientation or change the reach length.
    var target=pivot("ForeL").basis.get_rotation_quaternion().inverse()*q
    var axis_local=(rest.HandL-rest.ForeL).normalized()
    var rotation=2.*atan2(Vector3(target.x,target.y,target.z).dot(axis_local),target.w)
    rotation=wrapf(rotation,-PI,PI)
    var twist=Quaternion(axis_local,clampf(rotation*.95,-1.50,1.50)*amount)
    if sex!="Growth":rig.set_bone_pose_rotation(rig.find_bone("RollL"),twist)
    # Let the palm follow the distal forearm until close to the approach point.
    var align=amount*amount
    rig.set_bone_pose_rotation(rig.find_bone("HandL"),twist.slerp(target,align))
func facial_pose(blink,jaw):
    expression.express(body,blink)
    rotate_joint("Mandible",Vector3.RIGHT,deg_to_rad(meta.face.degrees)*jaw)
    translate_joint("Mandible",Vector3(0,-.0016,.003)*jaw)
    expression.articulate(self,jaw)
func elevation_arc(side,d,stride,up):
    # Solve vertical displacement of the upper arm after the clavicle
    # finishes its share of elevation. The origin follows the current rig.
    if up<=0.:return .95
    var parent=pivot("Clavicle"+side).basis*Basis(Vector3.BACK,d*(1.-up)*.19)
    var vertical=parent.transposed()*Vector3.UP
    var axis=Quaternion(Vector3.RIGHT,.41*stride)*(rest["Fore"+side]-rest["Arm"+side])
    var a=axis.x*vertical.x+axis.y*vertical.y
    var b=d*(axis.x*vertical.y-axis.y*vertical.x)
    var c=axis.z*vertical.z
    var radius=maxf(.00001,sqrt(a*a+b*b))
    return atan2(-a,b)-asin(clampf(c/radius,-1.,1.))
func curl_digits(side,d,amount):
    # Free closure. The distal joints follow the middle joints, then the
    # knuckles finish closing the palm. Grip has separate contact targets.
    var mcp=smoothstep(.06,1.,amount)
    var pip=smoothstep(0.,.86,amount)
    var dip=smoothstep(.13,.92,amount)
    var thumb=smoothstep(.05,.97,amount)
    var web=roll(-.71*d*thumb,-.30*thumb,-.25*d*thumb)
    var chain=oppose_thumb(web,Quaternion(Vector3.RIGHT,-.32*dip),thumb,side,false)
    rig.set_bone_pose_rotation(rig.find_bone("Web"+side),web)
    for k in 3:rig.set_bone_pose_rotation(rig.find_bone(["Digit0","Mcp0","Tip0"][k]+side),chain[k])
    for j in range(1,5):
        var suffix=str(j)+side
        var finger=Quaternion(Vector3.BACK,-d*mcp*[.89,.95,.98,1.01][j-1])
        if j==1:finger=Quaternion(Vector3.RIGHT,(-.112 if sex.begins_with('M') else -.042)*pip)*finger
        rig.set_bone_pose_rotation(rig.find_bone("Digit"+suffix),finger)
        var bend=[1.14,1.20,1.21,1.18][j-1]
        rotate_joint("Tip"+suffix,Vector3.BACK,-d*pip*bend)
        rotate_joint("Dip"+suffix,Vector3.BACK,-d*dip*bend*[.77,.75,.75,.57][j-1])
func pose(walk,bend,up,twist,close,blink,jaw,turn,wrist=null,reaching=0.0,clearance=0.,stepper=null):
    rig.reset_bone_poses()
    if stepper!=null:bend=stepper.effective(bend)
    rotate_joint("Spine",Vector3.RIGHT,.27*bend+val("Posture")*.13)
    rotate_joint("Neck",Vector3.RIGHT,val("Age")*.105)
    if rest.has("Cervical"):rotate_joint("Cervical",Vector3.UP,turn*.4)
    rotate_joint("Head",Vector3.UP,turn)
    resize_joint("Head",Vector3(1+val("Skull")*.12,head_ratio(),1+val("SkullDepth")*.05))
    for side in ["L","R"]:
        var d=1 if side=="L" else -1
        translate_joint("Arm"+side,Vector3(0,d*.019*val("Asymmetry"),0))
        var stride=walk*d
        rotate_joint("Thigh"+side,Vector3.RIGHT,-.45*stride-.78*bend)
        rotate_joint("Shin"+side,Vector3.RIGHT,maxf(0,-stride)*.39+1.48*bend)
        rotate_joint("Foot"+side,Vector3.RIGHT,.26*stride-.70*bend)
        rotate_joint("Clavicle"+side,Vector3.BACK,d*up*.19)
        rig.set_bone_pose_rotation(rig.find_bone("Arm"+side),Quaternion(Vector3.BACK,d*up*elevation_arc(side,d,stride,up))*Quaternion(Vector3.RIGHT,.41*stride))
        if sex.ends_with("X") and side=="R":
            rotate_joint("ForeR",(rest.ForeR-rest.ArmR).normalized(),twist*d*.42)
            continue
        for part in (["Fore"] if sex=="Growth" else ["Roll","Hand"]):rotate_joint(part+side,(rest["Hand"+side]-rest["Fore"+side]).normalized(),twist*d*1.3)
        if wrist!=null:continue
        if rest.has("Dip1"+side):
            curl_digits(side,d,close)
            continue
        var curl=.77 if sex.begins_with("M") else 1.08
        rig.set_bone_pose_rotation(rig.find_bone("Digit0"+side),roll(-.71*d*close,-.30*close,-.25*d*close))
        rotate_joint("Tip0"+side,Vector3.RIGHT,-.32*close)
        for j in range(1,5):
            var flex=Quaternion(Vector3.BACK,-d*close*curl)
            # A small radial deviation keeps the index pad clear of the middle finger.
            if j==1 and sex.begins_with("M"):flex=Quaternion(Vector3.RIGHT,-.036*close)*flex
            rig.set_bone_pose_rotation(rig.find_bone("Digit"+str(j)+side),flex)
            var distal=curl+.06
            if j==4 and sex.begins_with("M"):distal*=.80
            rotate_joint("Tip"+str(j)+side,Vector3.BACK,-d*close*distal)
    toes.peak=[0.,0.]
    if rest.has("Toe1L") and (toes.lift>0. or toes.curl>0.):
        for d in [1,-1]:toes.joints(self,"L" if d==1 else "R",d,0.)
    if stepper!=null and wrist==null:stepper.apply(self,bend)
    if meta.has("knee"):
        for side in ["L","R"]:KneeTrack.solve(self,side,1 if side=="L" else -1)
    pressure=0.
    elbow_amount=Vector2.ZERO
    if wrist!=null:
        reach(wrist,reaching,clearance)
        var rots=pinch_rotations(1.-close)
        rig.set_bone_pose_rotation(rig.find_bone("WebL"),Quaternion.IDENTITY.slerp(rots[1],reaching))
        var thumb=oppose_thumb(Quaternion.IDENTITY.slerp(rots[1],reaching),Quaternion.IDENTITY.slerp(rots[2],reaching),reaching,"L",true,1.-close)
        for j in 3:rig.set_bone_pose_rotation(rig.find_bone(["Digit0L","Mcp0L","Tip0L"][j]),thumb[j])
        for j in range(1,5):
            for k in 2:
                var rot=rots[j*2+k+1] if j<2 else Quaternion.IDENTITY
                if j>=2 and corrective:
                    # Follow the pinch progressively, keeping the middle finger clear of the block.
                    var follow_grip=(.46+.54*close)*(.82+.18*smoothstep(.35,1.,reaching))
                    var bend_angle=([.15,.26,.38] if k==0 else [.25,.41,.54])[j-2]
                    if sex.begins_with("M"):bend_angle*=1.35
                    rot=Quaternion(Vector3.BACK,-bend_angle*follow_grip)
                rig.set_bone_pose_rotation(rig.find_bone(["Digit","Tip"][k]+str(j)+"L"),Quaternion.IDENTITY.slerp(rot,reaching))
        pressure=smoothstep(.25,.74,close)
        var q=rig.get_bone_pose_rotation(rig.find_bone("ForeL"))
        var male=sex.begins_with("M")
        var mix_pose=smoothstep(.36 if male else .29,.815 if male else .684,absf(q.z)/maxf(.05,absf(q.x)))
        var reference=lerpf(1.22 if male else 1.04,1.51 if male else 1.41,mix_pose)
        var activation=clampf(q.get_angle()/reference,0.,1.14)*smoothstep(.0,.38,q.get_angle())
        if corrective:elbow_amount=Vector2(1.-mix_pose,mix_pose)*activation
    if sex!="Growth":
        body.set_blend_shape_value(4,pressure)
        body.set_blend_shape_value(5,elbow_amount.x)
        body.set_blend_shape_value(6,elbow_amount.y)
        gait=walk*(1.-up)
        body.set_blend_shape_value(7,maxf(0.,gait))
        body.set_blend_shape_value(8,maxf(0.,-gait))
        advance=0.
        if wrist!=null and corrective:
            var shoulder_angle=rig.get_bone_pose_rotation(rig.find_bone("ArmL")).get_angle()
            var phase=elbow_amount.x+elbow_amount.y
            if sex.begins_with("M"):
                advance=smoothstep(.94,1.085,phase)*smoothstep(.63,.81,shoulder_angle)
            else:
                advance=smoothstep(.30,.67,shoulder_angle)*(1.-smoothstep(.04,.65,phase))
        body.set_blend_shape_value(9,advance)
        if rest.has("Toe1L"):
            for j in 2:
                toes.amount[j]=rad_to_deg(toes.peak[j])/toes.MAX_ANGLE
                body.set_blend_shape_value(10+j,toes.amount[j])
        if not special:
            slide_weights=[up,maxf(0.,gait),maxf(0.,-gait),elbow_amount.x,elbow_amount.y,minf(1.,elbow_amount.x+elbow_amount.y)]
            if layer>=2:
                for k in slide_offsets.size():meshes[3].set_blend_shape_value(k,slide_weights[k])
        if layer==3 and not special:
            meshes[4].set_blend_shape_value(0,up)
            meshes[4].set_blend_shape_value(1,elbow_amount.x)
            meshes[4].set_blend_shape_value(2,elbow_amount.y)
            meshes[4].set_blend_shape_value(3,maxf(0.,gait))
            meshes[4].set_blend_shape_value(4,maxf(0.,-gait))
            meshes[4].set_blend_shape_value(5,advance)
            if rest.has("Toe1L"):
                for j in 2:meshes[4].set_blend_shape_value(6+j,toes.amount[j])
    belly.apply(self)
    if meta.has("thigh"):thigh_fit.apply(self,bend,gait)
    follow(turn,up)
    face_root.transform=pivot("Head")
    if sex!="Growth":
        facial_pose(blink,jaw)
        lifted=up
        body.set_blend_shape_value(2,lifted)
        if meta.has("knee"):
            for j in 4:body.set_blend_shape_value(12+j,flex_weights[j])
            hip_amount[0]=4.*bend*(1.-bend)
            for j in 2:
                # Read the post-IK angle relative to the pelvis. Squat already
                # accounts for the paired motion; the stride supplies the rest.
                var axis=rig.get_bone_pose_rotation(rig.find_bone("Thigh"+("L" if j==0 else "R")))*Vector3.UP
                hip_amount[j+1]=clampf((atan2(-axis.z,axis.y)-.78*bend)/.55,0.,1.1)
            for j in 3:body.set_blend_shape_value(16+j,hip_amount[j])
        crouched=bend
        body.set_blend_shape_value(3,crouched)
    place()
# Main fascicles are followed by two sets of 22 secondary paths in author.anatomy.
# Preserve both end rings and the centre of every intermediate cross section.
const REPLACED_BANDS=[0,1,2,3,8,9,12,13,14,15,20,21,34,35,37,38,40,45,56,57,59,60,62,67]
var belly=preload("res://belly.gd").new()
var thigh_fit=preload("res://thigh_fit.gd").new()
var section_vertices=[null,null,null,null,null]
func fibre_index(band):
    var before=0
    for former in REPLACED_BANDS:
        if former<band:before+=1
    return band-before

var support_offsets=[]
var tendon_offsets=PackedVector3Array()
const SLIDES=["SlideRaise","SlideStride","SlideReverse","SlideReach","SlideCarry"]
var slide_offsets=[]
var slide_weights=[0.,0.,0.,0.,0.,0.]
func muscle_offset(j):
    var q=belly.offset(3,j)
    for k in slide_offsets.size():
        if slide_weights[k]!=0.:q+=slide_offsets[k][j]*slide_weights[k]
    return q
func flex_tendon(verts,mesh,ar):
    # Offsets are part of MuscleM/F, authored in bind coordinates.
    var fields=library[sex][4][1]
    var shapes=[]
    mesh.blend_shape_mode=Mesh.BLEND_SHAPE_MODE_NORMALIZED
    if slide_offsets.is_empty():
        for name in SLIDES:
            var data=fields[name]
            var shift=PackedVector3Array()
            shift.resize(verts.size())
            for j in data[0].size():shift[data[0][j]]=data[1][j]
            slide_offsets.append(shift)
        if sex=="F":
            tendon_offsets.resize(verts.size())
            for path in meta.arm_paths.Muscle:
                if path[0]!="BicepsShort" or path[1]!="L":continue
                for i in 2:
                    var shift=[Vector3(-.096,-.068,.16),Vector3(-.2875,-.0625,.675)][i]*.001
                    for j in 16:tendon_offsets[int(path[3])+16*(11+i)+j]=shift
            slide_offsets.append(tendon_offsets)
    for k in slide_offsets.size():
        var bent=verts.duplicate()
        for j in range(int(meta.arm_paths.Muscle[0][3]),verts.size()):bent[j]+=slide_offsets[k][j]
        var shape=[]
        shape.resize(Mesh.ARRAY_MAX)
        shape[0]=bent
        shape[1]=ar[1]
        mesh.add_blend_shape(SLIDES[k] if k<5 else "Flexion")
        shapes.append(shape)
    thigh_fit.prepare(self,3,verts,ar,mesh,shapes)
    belly.attach(self,3,ar,mesh,shapes)
    mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,ar,shapes)
func ensure_tissues():
    if special or not tissues_dirty:return
    tissues_dirty=false
    var primary=["Deltoid","Biceps","Biceps","","","Lat","Abdominal","Glute","Quadriceps","Quadriceps","",""]
    var secondary=["NeckWidth","Deltoid","Lat","","Abdominal","","Abdominal","","Abdominal","Glute","Quadriceps","Quadriceps","","","Quadriceps","","","","","","",""]
    for i in [2,3,4]:
        var ar=library[sex][i+1][0].duplicate()
        var verts=ar[0].duplicate()
        if i==3:
            var paths=primary+primary+secondary+secondary
            for j in range(REPLACED_BANDS.size()-1,-1,-1):paths.remove_at(REPLACED_BANDS[j])
            assert(int(meta.arm_paths.Muscle[0][3])==paths.size()*70)
            for k in paths.size():
                var amount=val(paths[k])
                if amount==0:continue
                if paths[k]=="Biceps" and amount<0:amount*=.45
                for ring in range(1,6):
                    var point=70*k+10*ring
                    var center=Vector3.ZERO
                    for j in 10:center+=verts[point+j]*.1
                    for j in 10:verts[point+j]=center+(verts[point+j]-center)*(1+amount*.31*sin(ring*PI/6.))
        var fields=library[sex][i+1][1]
        var edits=edit_weights()
        for k in fields:
            var amount=allocation[0].get(k,edits.get(k,0.))
            if amount==0:continue
            var edit=fields[k]
            for j in edit[0].size():verts[edit[0][j]]+=edit[1][j]*amount
        ar[0]=verts
        section_vertices[i]=verts
        var m=ArrayMesh.new()
        if i==3:flex_tendon(verts,m,ar)
        elif i!=4:
            m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,ar)
        else:
            # Bind this debug layer once to the full-resolution authoring surface.
            var start=int(meta.arm_paths.Support[0][3])
            var shapes=[]
            m.blend_shape_mode=Mesh.BLEND_SHAPE_MODE_NORMALIZED
            if support_offsets.is_empty():
                for field in [corr[0],elbow_shape[0][0],elbow_shape[0][1],stride_shape[0][0],stride_shape[0][1],stride_shape[0][2]]:
                    var delta=PackedVector3Array()
                    delta.resize(verts.size())
                    for j in meta.arm_bindings.size():
                        var binding=meta.arm_bindings[j]
                        var offset=Vector3.ZERO
                        for k in 3:offset+=field.get(int(binding[k]),Vector3.ZERO)*binding[k+3]
                        delta[start+j]=offset
                    support_offsets.append(delta)
            for key in 6:
                var shape=[]
                shape.resize(Mesh.ARRAY_MAX)
                var buffer=verts.duplicate()
                for j in range(start,buffer.size()):buffer[j]+=support_offsets[key][j]
                shape[0]=buffer
                shape[1]=ar[1]
                m.add_blend_shape(["Lift","Reach","Carry","WalkLeft","WalkRight","Advance"][key])
                shapes.append(shape)
            if rest.has("Toe1L"):toes.compress(self,m,shapes,verts,ar[1])
            thigh_fit.prepare(self,4,verts,ar,m,shapes)
            belly.attach(self,4,ar,m,shapes)
            m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,ar,shapes)
        meshes[i].mesh=m
# Collect local edge-length ratios on the actual skin after bone deformation.
# Endpoints share material coordinates. No inference from capsule displacement.
var test_edges={}
func strain():
    var a=int(far_view)
    if not test_edges.has(a):
        var ar=library[sex][a+1][0][Mesh.ARRAY_INDEX]
        var pairs={}
        var marks={"axilla":rest.ArmL+Vector3(0,-.081,0),"elbow":rest.ForeL,"hip":rest.ThighL,"knee":rest.ShinL,"wrist":rest.HandL}
        for key in marks:pairs[key]=[]
        var chosen={}
        for k in range(0,ar.size(),3):
            for j in 3:
                var left=ar[k+j]
                var right=ar[k+(j+1)%3]
                if left>=right:continue
                var x=orig[a][left];var y=orig[a][right]
                if x.x<0 or x.distance_squared_to(y)<.000001:continue
                for key in marks:
                    var point=(x+y)*.5
                    if point.distance_squared_to(marks[key])<(.0064 if key!="wrist" else .0028):
                        pairs[key].append(Vector2i(left,right))
        test_edges[a]=pairs
    var tr=transforms()
    var res={}
    var deformed={}
    for region in test_edges[a]:
        var values=[]
        for pair in test_edges[a][region]:
            for v in [pair.x,pair.y]:
                if not deformed.has(v):deformed[v]=deform(v,tr)
            values.append(deformed[pair.x].distance_to(deformed[pair.y])/orig[a][pair.x].distance_to(orig[a][pair.y]))
        values.sort()
        if values.size():res[region]=[values.size(),values[0],values[int(.05*values.size())],values[int(.95*values.size())],values[-1]]
    return res
# Hair cards share the authored scalp paths across optical variants.
static var coiffures={}
static var atlas
static var optics={}
static func fiber_texture():
    if atlas:return atlas
    var im=Image.create(512,256,false,Image.FORMAT_RGBA8)
    var rng=RandomNumberGenerator.new()
    rng.seed=24
    var strands=[]
    for i in 512:
        var width=(i%128)/127.
        var spread=smoothstep(.34,.5,absf(width-.5))
        strands.append([rng.randf_range(.55,1.),rng.randf_range(.78,1.04)-.19*spread,rng.randf_range(.15,1.),rng.randf_range(.0,1.)])
    for x in 512:
        var u=(x%128)/127.
        for y in 256:
            var v=y/255.
            var idx=clampi(x+roundi(1.2*sin(v*6.+u*6.)+1.7*sin(3.*v+u*18.)*v),0,511)
            var item=strands[idx]
            var edge=smoothstep(.0,.24,minf(u,1.-u))
            var a=edge*(1.-smoothstep(item[1]-.12,item[1],v))
            var value=item[0]*lerpf(.68,1.,smoothstep(.0,.38,v))*(.94+.06*sin(27.*u+3.*v))
            im.set_pixel(x,y,Color(value,item[3],item[2],a*(.68+item[2]*.32)))
    im.generate_mipmaps()
    atlas=ImageTexture.create_from_image(im)
    return atlas
static func gloss(mode,matte=false):
    var key=mode+(5 if matte else 0)
    if optics.has(key):return optics[key]
    var shader=Shader.new()
    # 8x8 ordered coverage for the GL Compatibility path. Keep depth testing.
    var ordered="""
    ivec2 px=ivec2(FRAGCOORD.xy);
    int rank=0;
    for(int bit=0;bit<3;bit++){
        int x=(px.x>>bit)&1;
        int y=(px.y>>bit)&1;
        rank=rank*4+2*(x^y)+y;
    }
    rank=(rank+int(COLOR.r*809.))%64;
    ALPHA_SCISSOR_THRESHOLD=(float(rank)+.5)/64.;
"""
    # Opaque locks write depth. Only the feathered margins blend against that depth.
    var fringe="""
    if(tex.a>=.25 || tex.a<=.015){discard;}
    ALPHA=smoothstep(.015,.35,tex.a);
"""
    var coverage=["ALPHA_SCISSOR_THRESHOLD=0.37;",ordered,"","ALPHA_SCISSOR_THRESHOLD=.25;",fringe][mode]
    shader.code="""
shader_type spatial;
render_mode cull_disabled;
uniform sampler2D fibers : filter_linear_mipmap,repeat_disable;
varying vec3 flow;
varying float offset;
varying float glint;
varying float sheen;
void vertex(){
    flow=normalize((MODELVIEW_MATRIX*vec4(CUSTOM0.xyz,0.)).xyz);
}
void fragment(){
    vec4 tex=texture(fibers,UV);
    float s=fract(UV.x*4.);
    float v=UV.y;
    float id=UV2.x;
    float lift=UV2.y;
    float x=s+.017*sin(v*5.+id*28.)+.024*v*sin(v*9.+id*17.);
    float wave=x*6.283185*4.+id*190.;
    float aa=1.-smoothstep(1.3,4.9,fwidth(wave));
    float filament=.5+.5*sin(wave+.65*sin(wave*.4+v*6.));
    float band=.5+.5*cos(x*17.+id*11.+v*5.);
    float edge=smoothstep(.01,.26,min(s,1.-s));

    float end=mix(.895,1.,band*.26+.74*id);
    float alpha=mix(tex.a,1.,.60)*edge*(1.-smoothstep(end-.115,end+.014,v));
    float face=abs(dot(normalize(cross(dFdx(VERTEX),dFdy(VERTEX))),VIEW));
    tex.a=alpha*mix(.50,1.,smoothstep(.0,.32,face));
    float depth=mix(.48,1.03,lift);
    float root=smoothstep(.01,.44,v);
    float ridge=mix(.73,1.07,edge);
    float tint=.93+.12*band+aa*.48*(filament-.5);
    ALBEDO=COLOR.rgb*tint*depth*ridge*mix(vec3(.63,.53,.54),vec3(1.,.96,.96),root);
    glint=(.72+.46*tex.b)*(.75+.35*band+aa*.73*(filament-.5));
    offset=(tex.g-.5)*.16+.05*(band-.5)+.026*sin(v*8.+id*6.);
    sheen=mix(.2,1.,lift)*smoothstep(.0,.17,v)*(.48+.52*ridge);
    ROUGHNESS=.53;
    SPECULAR=.3;
    ALPHA=tex.a;
    COVERAGE
}
void light(){
    vec3 T=normalize(flow);
    vec3 H=normalize(VIEW+LIGHT);
    float t=dot(H,T)+offset;
    float facing=abs(dot(NORMAL,LIGHT));
    float broad=exp(-11.*(t+.16)*(t+.16));
    float fine=exp(-65.*(t-.02)*(t-.02));
    float scatter=sqrt(max(.0,1.-pow(abs(dot(T,LIGHT)),2.)));
    vec3 energy=LIGHT_COLOR*ATTENUATION/PI;
    DIFFUSE_LIGHT+=energy*(.48*facing+.28*scatter);
    float exposure=.18+.82*facing;
    vec3 reflected=mix(ALBEDO,vec3(.39,.315,.27),.68);
    SPECULAR_LIGHT+=energy*sheen*exposure*glint*(reflected*fine+ALBEDO*broad*1.10)*LUSTER;
}
""".replace("COVERAGE",coverage).replace("LUSTER","0.0" if matte else "1.0")
    var mat=ShaderMaterial.new()
    mat.shader=shader
    mat.set_shader_parameter("fibers",fiber_texture())
    if mode==3:mat.next_pass=gloss(4,matte)
    optics[key]=mat
    return mat
func hair_mesh(style,low,reverse_order=false):
    var name_key=sex.left(1)+str(style)
    var key=name_key+str(low)+str(reverse_order)
    if coiffures.has(key):return coiffures[key]
    var guides=FileAccess.get_file_as_bytes("res://"+name_key+".bin").to_vector3_array()
    var vert=PackedVector3Array()
    var modes=[PackedVector3Array(),PackedVector3Array(),PackedVector3Array(),PackedVector3Array(),PackedVector3Array()]
    if style==2:
        modes.append(PackedVector3Array())
        modes.append(PackedVector3Array())
    var normal=PackedVector3Array()
    var tangents=PackedFloat32Array()
    var uv=PackedVector2Array()
    var locks=PackedVector2Array()
    var grain=PackedVector3Array()
    var colors=PackedColorArray()
    var tris=PackedInt32Array()
    var rng=RandomNumberGenerator.new()
    var center=Vector3(0,meta.eye[1]+.017,.014)
    for i in 720:
        if low and i>=112:
            if i<184:
                if (i-112)%2!=1:continue
            else:
                var member=(i-184)%8
                if not member in [1,3,4,6]:continue
        rng.seed=i*933+5
        var strand=Color("221613").lerp(Color("70492f"),.24+rng.randf()*.53)
        var width=(.007 if i<112 else rng.randf_range(.0048,.0095))*(1.23 if low else 1.)
        if style>=2 and low and i>=184:width*=1.20
        if i>=184 and (i-184)%8 in [0,7]:width*=.39
        if i>=112 and i<184:width*=.44
        if i<112:width*=.87
        var last_dir=Vector3.ZERO
        var last_axis=Vector3.ZERO
        # Preserve the exact first interval of each binding. Sample the
        # hanging helices more densely than the crown, including on LOD 1.
        var path=PackedVector3Array()
        var times=PackedFloat32Array()
        var knots=([12,16,28] if low else [16,24,36])[style-1]
        var crown_steps=(12 if low else 16) if style==3 else knots
        var start=i*17
        for j in knots+1:
            var t=0. if j==0 else 1.+(j-1.)*((8. if style==3 else 16.)-1.)/(crown_steps-1.)
            if j>crown_steps:t=8.+8.*(j-crown_steps)/(knots-crown_steps)
            var a=mini(floori(t),15)
            var k=start+a
            var p=guides[k].cubic_interpolate(guides[k+1],guides[maxi(start,k-1)],guides[mini(k+2,start+16)],t-a)
            path.append(guides[720*17+i] if low and j==0 else p)
            times.append(t/16.)
        # Long locks pass the shoulder on unevenly spaced guide intervals.
        # Diffuse corners along the local chord, retaining the first binding and tip.
        if style>=2 and i>=184:
            var original=path.duplicate()
            for iteration in 4:
                var relaxed=path.duplicate()
                for j in range(crown_steps+1 if style==3 else 2,knots):
                    var before=path[j]-path[j-1]
                    var after=path[j+1]-path[j]
                    var corner=1.-before.normalized().dot(after.normalized())
                    if style==3 and corner<.16:continue
                    var u=before.length()/maxf(.000001,before.length()+after.length())
                    var target=path[j-1].lerp(path[j+1],u)
                    # Move samples inwards on either side of tight bends.
                    var left=1.-before.normalized().dot((path[j-1]-path[j-2]).normalized())
                    var right=1.-after.normalized().dot((path[mini(j+2,knots)]-path[j+1]).normalized()) if j+1<knots else 0.
                    var slide=.23*(smoothstep(.08,.32,right)-smoothstep(.08,.32,left))
                    relaxed[j]=path[j].lerp(path[j+(1 if slide>0. else -1)],absf(slide))
                    relaxed[j]=relaxed[j].lerp(target,0.46*smoothstep(.01,0.13,corner))
                    relaxed[j]=original[j]+(relaxed[j]-original[j]).limit_length(.003 if style==3 else .006)
                path=relaxed
        for j in knots+1:
            var distance=center.y-path[j].y
            var n=(path[j]-center).normalized()
            if distance>.04:n.y*=.14
            n=n.normalized()
            var forward=(path[mini(j+1,knots)]-path[maxi(j-1,0)]).normalized()
            var edge=forward.cross(n).normalized()
            if edge.dot(last_dir)<0:edge=-edge
            if j>0:
                var transport=Quaternion(last_axis,forward)*last_dir
                if edge.dot(transport)<0.:edge=-edge
                var travel=path[j].distance_to(path[j-1])
                var steer=minf(.38,.15*travel/width)
                edge=transport.lerp(edge,steer).normalized()
            last_axis=forward
            last_dir=edge
            var time=times[j]
            var size=width*(.008+.992*smoothstep(.0,.17,time))*(1.-.95*pow(time,3.92))
            # Limit both longitudinal offsets to 24% of the adjoining interval.
            for adj in [maxi(0,j-1),mini(knots,j+1)]:
                if j==adj:continue
                var step=path[adj]-path[j]
                size=minf(size,.24*step.length_squared()/maxf(.000001,absf(step.dot(edge))))
            var u=vert.size()
            for d in [-1,1]:
                var point=path[j]-standard.Head+edge*size*d
                vert.append(point)
                var lag=pow(time,2)*smoothstep(.04,.24,distance)
                var shift=Vector3(.036,0,-n.x*.009)*lag
                # Preserve head rotation at the root, reduce it over the shoulders.
                var reduction=smoothstep(.057,.151,distance)
                modes[0].append(point-shift)
                modes[1].append(point+shift)
                var turn_point=point
                var drape=style==2 and guides[start+16].y<standard.Head.y-.035
                var front=guides[start+16].z>0.
                if drape:
                    var allowance=smoothstep(-.042,.103,-point.y)
                    turn_point.z+=(.026 if front else -.022)*allowance
                modes[2].append(turn_point.rotated(Vector3.UP,.63*reduction))
                modes[3].append(turn_point.rotated(Vector3.UP,-.63*reduction))
                # Keep the scalp attached and allow for chest and back depth.
                var curtain=smoothstep(.040,.118,point.z)*smoothstep(.082,.202,distance) if j>0 else 0.
                if drape:
                    curtain=smoothstep(.063,.215,-point.y) if front else -.17*smoothstep(.058,.174,-point.y)
                modes[4].append(point+Vector3(0,0,.085*curtain))
                if style==2:
                    # Below the neck let gravity oppose the forward tilt of the head.
                    var fall=maxf(0.,-point.y) if drape else 0.
                    modes[5].append(point+Vector3(0.,0.,(.105 if front else .074)*fall*smoothstep(.010,.105,fall)))
                    # Open only the free lengths in response to a shorter neck,
                    # reduced skull or a moving shoulder. Keep the roots pinned.
                    var extra=(.027 if sex.begins_with("M") else .036) if front else -.018
                    var outer=smoothstep(.086,.143,absf(path[j].x))
                    if front:extra+=.011*outer
                    modes[6].append(point+Vector3(0.,0.,extra*smoothstep(-.050,.080,-point.y) if drape else 0.))
                normal.append((n+edge*.14*d).normalized())
                tangents.append_array(PackedFloat32Array([forward.x,forward.y,forward.z,1.]))
                uv.append(Vector2((float(i%4)+(.01 if d==-1 else .99))*.25,time))
                var lift=.10 if i<112 else (.46 if i<184 else .62+.38*float((i-184)%8)/7.)
                grain.append(forward)
                locks.append(Vector2(fposmod(float(i)*.618034,1.),lift))
                colors.append(strand)
            if j>0:tris.append_array(PackedInt32Array([u-2,u-1,u,u,u-1,u+1]))
    var a=[]
    a.resize(Mesh.ARRAY_MAX)
    a[0]=vert;a[1]=normal;a[Mesh.ARRAY_TANGENT]=tangents
    if reverse_order:
        var swapped=PackedInt32Array()
        swapped.resize(tris.size())
        for j in range(0,tris.size(),3):
            for k in 3:swapped[j+k]=tris[tris.size()-3-j+k]
        tris=swapped
    a[Mesh.ARRAY_CUSTOM0]=grain.to_byte_array().to_float32_array()
    a[Mesh.ARRAY_TEX_UV2]=locks
    a[Mesh.ARRAY_TEX_UV]=uv;a[Mesh.ARRAY_COLOR]=colors;a[Mesh.ARRAY_INDEX]=tris
    var mesh=ArrayMesh.new()
    var targets=[]
    mesh.blend_shape_mode=Mesh.BLEND_SHAPE_MODE_NORMALIZED
    for target in modes:
        var arrays=[]
        arrays.resize(Mesh.ARRAY_MAX)
        arrays[0]=target;arrays[1]=normal;arrays[Mesh.ARRAY_TANGENT]=tangents
        mesh.add_blend_shape("lag"+str(targets.size()))
        targets.append(arrays)
    mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,a,targets,{},Mesh.ARRAY_CUSTOM_RGB_FLOAT<<Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT)
    if style==2 and OS.get_environment("LIVS_P2_SUITE")=="drape":
        mesh.set_meta("drape",[tris,vert,modes])
    coiffures[key]=mesh
    return mesh
func dress(style,alpha,matte=false):
    if not hair:
        hair=MeshInstance3D.new()
        face_root.add_child(hair)
    if lining:lining.visible=style!=0
    hair.visible=style!=0
    if style==0:return
    hair.mesh=hair_mesh(style,far_view)
    if planar:
        var mat=StandardMaterial3D.new()
        mat.vertex_color_use_as_albedo=true
        mat.cull_mode=BaseMaterial3D.CULL_DISABLED
        hair.material_override=mat
    else:hair.material_override=gloss(alpha,matte)
    undercoat(style,far_view)
var lining
static var caps={}
func undercoat(style,low):
    if not lining:
        lining=MeshInstance3D.new()
        face_root.add_child(lining)
        lining.material_override=material("352321")
        lining.material_override.cull_mode=BaseMaterial3D.CULL_DISABLED
    var key=sex.left(1)+str(style)
    if not caps.has(key):
        var d=FileAccess.get_file_as_bytes("res://"+key+".bin").to_vector3_array()
        var p=PackedVector3Array()
        var norms=PackedVector3Array()
        var tri=PackedInt32Array()
        var center=Vector3(0,meta.eye[1]+.017,.014)
        var rings=14
        var apex=Vector3.ZERO
        for i in 112:
            for j in rings:
                var k=17*i+j+1
                var n=(d[k]-center).normalized()
                p.append(d[k]-standard.Head-n*.001)
                norms.append(n)
                if j==0:apex+=p[-1]/112.
                var a=i*rings+j
                var b=((i+1)%112)*rings+j
                if j==0:tri.append_array(PackedInt32Array([a,b,rings*112]))
                if j<rings-1:tri.append_array(PackedInt32Array([a,b,b+1,a,b+1,a+1]))
        p.append(apex+Vector3.UP*.001)
        norms.append(Vector3.UP)
        var ar=[]
        ar.resize(Mesh.ARRAY_MAX)
        ar[0]=p;ar[1]=norms;ar[Mesh.ARRAY_INDEX]=tri
        var m=ArrayMesh.new()
        m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,ar)
        caps[key]=m
    lining.mesh=caps[key]
    lining.visible=true
var swing=0.
var angular=0.
var previous=0.
var speed=1./60.
func follow(turn,up):
    var dt=clampf(speed,.001,.035)
    var velocity=(turn-previous)/dt
    previous=turn
    angular+=(-112*swing-15*angular-19*velocity)*dt
    swing=clampf(swing+angular*dt,-1,1)
    if hair and hair.visible:
        hair.set_blend_shape_value(0,maxf(0,-swing))
        hair.set_blend_shape_value(1,maxf(0,swing))
        hair.set_blend_shape_value(2,clampf(-turn/.63,0.,1.))
        hair.set_blend_shape_value(3,clampf(turn/.63,0.,1.))
        hair.set_blend_shape_value(4,curtain_fit)
        if hair.mesh.get_blend_shape_count()>5:
            hair.set_blend_shape_value(5,val("Age"))
            var fit=-.40*val("Skull")-.36*val("SkullDepth")-.52*val("NeckLength")
            fit+=.32*absf(val("Age"))+.24*absf(val("Asymmetry"))+.36*maxf(0.,val("Lat"))
            fit+=.33*maxf(0.,val("RibDepth"))+.24*maxf(0.,val("Fat"))
            hair.set_blend_shape_value(6,clampf(maxf(0.,fit)+.55*up+.36*absf(swing),0.,1.))
var hand_tri=[[],[]]
# Wrist-local IK for a 32 mm block. Solve only on a profile edit, never per draw.
var pinch_pose=[]
var wrist_offset=Vector3.ZERO
var pressed=[{},{}]
var pressure=0.0
var patch=[0.,0.]
var normal_load=[0.,0.]
var compression=[0.,0.]
var opposition_ok=false

func roll(y,x,z):
    return Quaternion(Vector3.BACK,z)*Quaternion(Vector3.RIGHT,x)*Quaternion(Vector3.UP,y)
func pinch_rotations(opening):
    var u=pinch_pose
    # Yaw the palm toward the line of approach. Counter-rotate at the two
    # digit joints in their parent frames to keep both pad normals opposed.
    var yaw=.24 if sex.begins_with('M') else .28
    var proximal=0.5
    var distal=1.-proximal
    var base=Quaternion(Vector3.UP,PI)*roll(u[0],u[1],u[2])
    var out=[Quaternion(Vector3.UP,yaw)*base,
        roll(u[3],u[4],u[5]-.13*opening),roll(0,u[6],0),
        roll(0,u[7],u[8]+.25*opening),roll(0,0,u[9])]
    var axis=base.inverse()*Vector3.UP
    for i in [1,3]:
        out[i+1]=Quaternion(out[i].inverse()*axis,-yaw*distal)*out[i+1]
        out[i]=Quaternion(axis,-yaw*proximal)*out[i]
    return out
func oppose_thumb(cmc,ip,amount,side="L",pinching=true,opening=0.):
    # Orient the plane of opposition in the palm frame. Rotation about
    # this axis alone keeps the MCP bend fixed, so solve bend separately.
    var u=rest["Mcp0"+side]-rest["Digit0"+side]
    var v=rest["Tip0"+side]-rest["Mcp0"+side]
    if amount<=0.:return [cmc,Quaternion.IDENTITY,ip]
    var axis=(cmc*(u+v)).normalized()
    var arc=(cmc*u).slide(axis)
    var tilt=(.16+.305*opening-.35*val("PalmDepth")) if sex.begins_with("M") else (.14+.285*opening-(.16-.08*opening)*val("PalmDepth"))
    var pole=(Vector3(tilt,0.,1.) if pinching else Vector3(.55 if side=="L" else -.55,-.24,1.)).slide(axis).normalized()
    var turn=arc.normalized().signed_angle_to(pole,axis)*smoothstep(.08,.78,amount)
    var spin=Quaternion(axis,turn)
    var metacarpal=spin*(cmc*u)
    var phalanx=spin*(cmc*v)
    # Extend on approach, then flex onto the object. Keep the knuckle
    # stable under the web when pinching. In free closure share the
    # rotation so the base-to-IP direction stays on the opposition axis.
    var extension=deg_to_rad(lerpf(1.,5.,opening) if pinching else 12.)*amount
    var bend_axis=phalanx.cross(metacarpal).normalized()
    var share=0.
    if not pinching:
        var final_bend=u.angle_to(v)-extension
        share=atan2(v.length()*sin(final_bend),u.length()+v.length()*cos(final_bend))-axis.angle_to(metacarpal)
        metacarpal=Quaternion(bend_axis,share)*metacarpal
    phalanx=Quaternion(bend_axis,extension+share)*phalanx
    var first=Quaternion((cmc*u).normalized(),metacarpal.normalized())*cmc
    var last=Quaternion((cmc*v).normalized(),phalanx.normalized())*cmc
    # Roll about the actual long axes. The distal frame still follows the
    # prescribed contact normal, and the endpoints stay in place.
    var sign_side=1. if side=="L" else -1.
    var roll_cmc=deg_to_rad(-7. if pinching else -10.)
    var roll_mcp=deg_to_rad((-10. if sex.begins_with("M") else -13.) if pinching else 0.)
    first=first*Quaternion(u.normalized(),roll_cmc*amount*sign_side)
    last=last*Quaternion(v.normalized(),roll_mcp*amount*sign_side)
    return [first,first.inverse()*last,last.inverse()*cmc*ip]
func palm_poses():
    var rotations=pinch_rotations(0.)
    var wrist=Basis(rotations[0])
    var out={rig.find_bone("HandL"):Transform3D(wrist,-(wrist*rest.HandL))}
    var thumb=oppose_thumb(rotations[1],rotations[2],1.)
    for i in 2:
        var parent=out[rig.find_bone("HandL")]
        for k in (3 if i==0 else 2):
            var name=["Digit0L","Mcp0L","Tip0L"][k] if i==0 else ["Digit1L","Tip1L"][k]
            var b=parent.basis*Basis(thumb[k] if i==0 else rotations[3+k])
            parent=Transform3D(b,parent*rest[name]-b*rest[name])
            out[rig.find_bone(name)]=parent
    var base=out[rig.find_bone("HandL")]
    var web=base.basis*Basis(rotations[1])
    out[rig.find_bone("WebL")]=Transform3D(web,base*rest.WebL-web*rest.WebL)
    out[rig.find_bone("Dip1L")]=out[rig.find_bone("Tip1L")]
    return out
func palm_vertex(lod,j,fk):
    var b=Basis(Vector3.ZERO,Vector3.ZERO,Vector3.ZERO)
    var pos=Vector3.ZERO
    for k in range(j*4,j*4+4):
        var weight=wts[lod][k]
        if weight==0:continue
        var t=fk.get(idx[lod][k],fk[rig.find_bone("HandL")])
        b.x+=t.basis.x*weight
        b.y+=t.basis.y*weight
        b.z+=t.basis.z*weight
        pos+=t.origin*weight
    return Transform3D(b,pos)
var tips=[[[],[]],[[],[]]]
func pinch_fit():
    pinch_pose=meta.pinch.angles.duplicate()
    var seed=pinch_pose.duplicate()
    # Refit the two pad landmarks on the edited near mesh. The protected
    # contact vertices are shared with the far mesh.
    var landmarks=[]
    for patch_ids in [[5425,4994,5568,4951,5552],[5353,5497,5592,5594,5482,5153]]:
        var point=Vector3.ZERO
        for j in patch_ids:point+=orig[0][j]
        landmarks.append(point/float(patch_ids.size()))
    var lo=-.34
    var hi=.34
    for step in 15:
        var alpha=(lo+hi)*.5
        pinch_pose[5]=seed[5]-alpha*.47
        pinch_pose[8]=seed[8]+alpha*.53
        var fk=palm_poses()
        var support_x=[9.,9.]
        var center=Vector3.ZERO
        for i in 2:
            var tip=fk[rig.find_bone("Tip"+str(i)+"L")]
            center+=tip*landmarks[i]*.5
            for j in tips[0][i]:
                var point=palm_vertex(0,j,fk)*orig[0][j]
                support_x[i]=minf(support_x[i],point.x*(1-2*i))
        if support_x[0]+support_x[1]>.027:hi=alpha
        else:lo=alpha
        wrist_offset=Vector3((support_x[1]-support_x[0])*.5,-center.y+seed[10]*.001,-center.z+seed[11]*.001)
func pressure_key(lod,ar,am,bs):
    var fk=palm_poses()
    var verts=orig[lod].duplicate()
    pressed[lod].clear()
    compression=[0.,0.]
    for i in 2:
        var sign_x=1.-2.*i
        for j in tips[lod][i]:
            var tr=palm_vertex(lod,j,fk)
            var p=tr*verts[j]+wrist_offset
            var depth=.016-sign_x*p.x
            # A face can intersect an edge even with a vertex just outside
            # the contact rectangle. Fade compression across its outer ring.
            if depth<=0:continue
            depth*=1.-smoothstep(.021,.028,absf(p.y*scale.y))
            depth*=1.-smoothstep(.045,.052,absf(p.z))
            if depth<=0:continue
            var shift=tr.basis.inverse()*Vector3(sign_x*depth,0,0)
            compression[i]=maxf(compression[i],depth*1000)
            pressed[lod][j]=shift
            verts[j]+=shift
    var shape=[]
    shape.resize(Mesh.ARRAY_MAX)
    shape[0]=verts
    shape[1]=ar[1]
    am.add_blend_shape("Press")
    bs.append(shape)
func clip_axis(poly,axis,d,bound):
    var result=[]
    for i in poly.size():
        var cur=poly[i];var prev=poly[i-1]
        if (cur[axis]*d<=bound)!=(prev[axis]*d<=bound):
            result.append(prev.lerp(cur,(d*bound-prev[axis])/(cur[axis]-prev[axis])))
        if cur[axis]*d<=bound:result.append(cur)
    return result
func area_mm2(poly,half,d):
    for axis in [1,2]:
        for sign_axis in [-1,1]:poly=clip_axis(poly,axis,sign_axis,half[axis]-.003)
    poly=clip_axis(poly,0,d,half.x+.00005)
    poly=clip_axis(poly,0,-d,-half.x+.00005)
    var area=0.
    for i in range(2,poly.size()):
        area+=absf((poly[i-1]-poly[0]).cross(poly[i]-poly[0]).x)
    return area*500000.
func friction_capacity(mu):
    # Toy pressure in N/mm², weaker surface limits the common normal force.
    var load_n=minf(normal_load[0],normal_load[1])
    return 2.*mu*load_n
func cache_triangles():
    for a in 2:
        var selected={}
        var arr=library[sex][a+1][0][Mesh.ARRAY_INDEX]
        for i in pads[a]:
            var n=rig.get_bone_name(idx[a][4*i])
            selected[i]=0 if n=="Tip0L" else 1 if n in ["Tip1L","Dip1L"] else 2
            if selected[i]<2:tips[a][selected[i]].append(i)
        for k in range(0,arr.size(),3):
            var x=arr[k];var y=arr[k+1];var z=arr[k+2]
            if selected.has(x) and selected.has(y) and selected.has(z):
                var ids=[selected[x],selected[y],selected[z]]
                ids.sort()
                hand_tri[a].append([x,y,z,ids[1]])
func contacts(center,half):
    var tr=transforms()
    var a=int(far_view)
    var v={}
    for j in pads[a]:v[j]=to_global(deform(j,tr))-center
    var gap=[1.,1.,1.]
    var contact_pts=[Vector3.ZERO,Vector3.ZERO]
    var penetrating=0
    patch=[0.,0.]
    for face in hand_tri[a]:
        var x=v[face[0]];var y=v[face[1]];var z=v[face[2]]
        var lo=x.min(y).min(z);var hi=x.max(y).max(z)
        if lo.y>half.y or hi.y< -half.y or lo.z>half.z or hi.z< -half.z:continue
        var poly=[x,y,z]
        for axis in [1,2]:
            for d in [-1,1]:
                poly=clip_axis(poly,axis,d,half[axis])
        if poly.is_empty():continue
        var left=poly[0];var right=poly[0]
        for p in poly:
            if p.x<left.x:left=p
            if p.x>right.x:right=p
        var g1=-right.x-half.x;var g2=left.x-half.x
        var group=face[3]
        if maxf(g1,g2)<-.00005:penetrating+=1
        var g=[g2,g1,maxf(g1,g2)][group]
        if group<2:
            var normal=(z-x).cross(y-x).normalized()
            var d=1-2*group
            if normal.x*d<-.8:patch[group]+=area_mm2(poly,half,d)
        if g<gap[group]:
            gap[group]=g
            if group<2:contact_pts[group]=center+(left if group==0 else right)
    for i in 2:normal_load[i]=patch[i]*.020
    opposition_ok=minf(patch[0],patch[1])>=6 and penetrating==0 and maxf(absf(gap[0]),absf(gap[1]))<=.002
    return [gap,penetrating,contact_pts]
var cannot_reach=false
func move_hand(prop,t):
    # The grip target is in world space. Compare in actor space so a nonuniform
    # height scale does not turn an unreachable posture into a fake pinch.
    var span=rest.ArmL.distance_to(rest.ForeL)+rest.ForeL.distance_to(rest.HandL)
    var shoulder=pivot("ArmL").origin
    cannot_reach=(to_local(prop)+wrist_offset).distance_to(shoulder)>span-.001
    if cannot_reach:t=minf(t,.54)
    var m=smoothstep(.0,.54,t)
    var v=1-smoothstep(.54,.86,t)
    var wrist=to_local(prop)+wrist_offset+Vector3.UP*0.072*v+Vector3.BACK*0.055*v
    wrist.x+=.16*sin(m*PI)
    pose(0,0,0,0,smoothstep(.86,1,t),0,0,0,wrist,m,v)
# Same live Skin and skeleton as the room. In the palm inspection view an
# index subset removes the occluding torso without posing a second hand.
var detail_mesh
var detail_source
func hand_detail(enabled):
    if not enabled:
        if detail_mesh and detail_mesh.visible:
            detail_mesh.hide()
            set_layer(layer)
        return
    var k=2 if layer==1 else int(far_view)
    var src=meshes[k]
    if not detail_mesh:
        detail_mesh=MeshInstance3D.new()
        rig.add_child(detail_mesh)
        detail_mesh.skeleton=NodePath("..")
    if detail_source!=src.mesh:
        var ar=src.mesh.surface_get_arrays(0)
        var tris=ar[Mesh.ARRAY_INDEX]
        var keep=PackedInt32Array()
        var verts=library[sex][k+1][0][0]
        var domain=PackedByteArray()
        for v in verts:
            domain.append(int(v.x>standard.HandL.x-.115 and v.y>standard.HandL.y-.28 and v.y<standard.HandL.y+.205))
        for j in range(0,tris.size(),3):
            if domain[tris[j]] and domain[tris[j+1]] and domain[tris[j+2]]:
                keep.append(tris[j]);keep.append(tris[j+1]);keep.append(tris[j+2])
        ar[Mesh.ARRAY_INDEX]=keep
        var focused=ArrayMesh.new()
        # Use the live pressure corrective in the isolated hand as well.
        focused.blend_shape_mode=src.mesh.blend_shape_mode
        for j in src.mesh.get_blend_shape_count():focused.add_blend_shape(src.mesh.get_blend_shape_name(j))
        focused.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,ar,src.mesh.surface_get_blend_shape_arrays(0))
        detail_mesh.mesh=focused
        detail_source=src.mesh
    detail_mesh.skin=src.skin
    for j in src.mesh.get_blend_shape_count():detail_mesh.set_blend_shape_value(j,src.get_blend_shape_value(j))
    # Slice across the posed forearm before the jagged edge of the subset.
    detail_mesh.material_override=cross_section("hand",k)
    for m in meshes:m.hide()
    face_root.hide()
    detail_mesh.show()

# Left-foot section of the active mesh. Retain the live skeleton and
# normalized blend shapes. Each layer references the same rest coordinates.
var sole_nodes={}
var sole_sources={}
var cut_materials={}
func cross_section(mode,k):
    var id=mode+str(k)
    if not cut_materials.has(id):
        var cut=ShaderMaterial.new()
        cut.shader=Shader.new()
        var knee_view=mode.begins_with("knee") or mode=="hand"
        var clip="max(extent.x, extent.y) > 0.140" if knee_view else "COLOR.a > 0.5"
        if mode=="hand":clip="extent.x > 0.116"
        var planes="""
uniform vec3 origin;
uniform vec3 proximal;
uniform vec3 distal;
varying vec2 extent;
void vertex(){
    vec3 p = VERTEX - origin;
    extent = vec2(dot(p, proximal), dot(p, distal));
}
""" if knee_view else ""
        cut.shader.code="""
shader_type spatial;
uniform vec4 tint : source_color;
%s
void fragment(){
    if (%s) discard;
    ALBEDO=tint.rgb*COLOR.rgb;
    ROUGHNESS=0.77;
}
"""%[planes,clip]
        cut_materials[id]=cut
    cut_materials[id].set_shader_parameter("tint",meshes[k].material_override.albedo_color)
    if mode=="hand":
        var center=pivot("HandL").origin
        cut_materials[id].set_shader_parameter("origin",center)
        cut_materials[id].set_shader_parameter("proximal",(pivot("ForeL").origin-center).normalized())
    elif mode.begins_with("knee"):
        var side=mode.right(1)
        var center=pivot("Shin"+side).origin
        cut_materials[id].set_shader_parameter("origin",center)
        cut_materials[id].set_shader_parameter("proximal",(pivot("Thigh"+side).origin-center).normalized())
        cut_materials[id].set_shader_parameter("distal",(pivot("Foot"+side).origin-center).normalized())
    return cut_materials[id]
var detail_mode=""
func leg_detail(enabled):
    if DisplayServer.get_name()=="headless":return
    if detail_mode!=enabled:
        for node in sole_nodes.values():node.queue_free()
        sole_nodes.clear()
        sole_sources.clear()
        detail_mode=enabled
        set_layer(layer)
    if enabled=="":return
    for node in sole_nodes.values():node.hide()
    for m in meshes:m.hide()
    face_root.hide()
    for k in ([int(far_view)] if layer==0 else range(2,layer+2)):
        var src=meshes[k]
        if not sole_nodes.has(k):
            var node=MeshInstance3D.new()
            rig.add_child(node)
            node.skeleton=NodePath("..")
            sole_nodes[k]=node
        var section=sole_nodes[k]
        if sole_sources.get(k)!=src.mesh:
            var ar=src.mesh.surface_get_arrays(0)
            var tris=ar[Mesh.ARRAY_INDEX]
            var keep=PackedInt32Array()
            var ref=library[sex][k+1][0][0]
            var domain=PackedByteArray()
            domain.resize(ref.size())
            if enabled=="skin":
                # Remove only the unrelated limbs in this close-up. Keep both
                # legs and the lower abdomen on the original skinned surface.
                for j in ref.size():
                    var p=ref[j]
                    var owner=rig.get_bone_name(idx[k][4*j])
                    domain[j]=int(owner in ["Root","Spine","Ribs","ThighL","ThighR","ShinL","ShinR","WrapL","WrapR","PatellaL","PatellaR"] and absf(p.x)<.235 and p.y<standard.ThighL.y+.49)
            elif enabled.begins_with("hip"):
                var side=enabled.right(1)
                var colors=PackedColorArray()
                colors.resize(ref.size())
                colors.fill(Color("f2e1c4"))
                if k==2:
                    for j in meta.thigh.pelvic_ids:domain[int(j)]=1
                    for path in meta.knee.Structure:
                        if path[0]=="Femur" and path[1]==side:
                            for j in range(int(path[2]),int(path[3])):domain[j]=1
                if k==3:
                    var palette={"RF":"ff9067","VI":"c45f54","VL":"cd6a60","VM":"e57b64","Add":"aa87d9","MedHam":"7587bf","LatHam":"598dac"}
                    for path in meta.thigh.Muscle:
                        if path[1]!=side:continue
                        for j in range(int(path[2]),int(path[3])):
                            domain[j]=1
                            colors[j]=Color(palette[path[0]])
                    for patch in meta.thigh.anchors:
                        if patch.side!=side:continue
                        for j in range(int(patch.first),int(patch.first)+int(patch.count)*2):colors[j]=Color("fff4df")
                ar[Mesh.ARRAY_COLOR]=colors
            elif enabled.begins_with("knee"):
                var leg=enabled.right(1)
                var colors=ar[Mesh.ARRAY_COLOR].duplicate() if k<2 else PackedColorArray()
                if k>=2:
                    colors.resize(ref.size())
                    colors.fill(Color.WHITE)
                    if k==3:
                        for path in meta.thigh.Muscle:
                            if path[1]==leg:
                                for j in range(int(path[2]),int(path[3])):domain[j]=1
                        var lo=int(meta.knee.bellies[leg])
                        for j in range(lo,lo+70):domain[j]=1
                    for path in meta.knee[["Structure","Muscle"][k-2]]:
                        if path[1]!=leg:continue
                        for j in range(int(path[2]),int(path[3])):
                            domain[j]=1
                            if path[0]=="Cap":colors[j]=Color("ffc478")
                for j in ref.size():
                    var dy=ref[j].y-standard.ShinL.y
                    if k<2:domain[j]=int((ref[j].x>0.)==(leg=="L") and absf(dy)<.289)
                ar[Mesh.ARRAY_COLOR]=colors
            elif k<2:
                # Interpolate the ankle cut inside triangles, including the
                # sparse lateral edges of the low-resolution cage.
                var colors=ar[Mesh.ARRAY_COLOR].duplicate()
                for j in ref.size():
                    domain[j]=int(ref[j].x>0 and ref[j].y<.31)
                    colors[j].a=clampf(ref[j].y/.32,0.,1.)
                ar[Mesh.ARRAY_COLOR]=colors
            else:
                for path in meta.foot_paths[["Structure","Muscle","Support"][k-2]]:
                    if path[1]=="L":
                        for j in range(int(path[2]),int(path[3])):domain[j]=1
            for j in range(0,tris.size(),3):
                if domain[tris[j]] and domain[tris[j+1]] and domain[tris[j+2]]:
                    keep.append(tris[j]);keep.append(tris[j+1]);keep.append(tris[j+2])
            ar[Mesh.ARRAY_INDEX]=keep
            var focused=ArrayMesh.new()
            focused.blend_shape_mode=src.mesh.blend_shape_mode
            for j in src.mesh.get_blend_shape_count():focused.add_blend_shape(src.mesh.get_blend_shape_name(j))
            focused.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,ar,src.mesh.surface_get_blend_shape_arrays(0))
            section.mesh=focused
            if enabled.begins_with("hip"):
                var paint=material("ffffff")
                paint.vertex_color_use_as_albedo=true
                section.material_override=paint
            sole_sources[k]=src.mesh
        section.skin=src.skin
        if enabled=="skin":section.material_override=src.material_override
        elif not enabled.begins_with("hip"):section.material_override=cross_section(enabled,k) if k<2 or enabled.begins_with("knee") else src.material_override
        for j in src.mesh.get_blend_shape_count():section.set_blend_shape_value(j,src.get_blend_shape_value(j))
        section.show()
