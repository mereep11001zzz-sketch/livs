extends Node3D

var rig=Skeleton3D.new()
var meshes=[]
var meta
var rest={}
var sex
var layer=0
var far_view=false
var options={}
var hair
var eyes=[]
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
    for n in 5:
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
    for i in 5:
        var m=MeshInstance3D.new()
        rig.add_child(m)
        m.skeleton=NodePath("..")
        m.skin=sk
        m.material_override=material(["e1bda5","e1bda5","f1ddbb","ba5748","ecac54"][i])
        meshes.append(m)
        var ar=data[i+1][0]
        orig.append(ar[0])
        idx.append(ar[Mesh.ARRAY_BONES])
        wts.append(ar[Mesh.ARRAY_WEIGHTS])
        if i>=2:
            m.mesh=ArrayMesh.new()
            m.mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,ar)
        else:
            for j in ar[0].size():
                var v=ar[0][j]
                if v.y<.035:soles[i].append(j)
                if v.x>.24 and v.y<rest.HandL.y-.035:pads[i].append(j)
    shape_names=data[1][1].keys()
    add_child(face_root)
    for d in [-1,1]:
        var e=vec(meta.eye)-rest.Head
        e.x*=d
        var eye=orb(e,Vector3(.032,.032,.032),"fff6e7")
        eyes.append(eye)
        orb(Vector3(-d*.003,0,.029),Vector3(.013,.014,.005),"36575a",eye)
        orb(Vector3(-d*.003,0,.033),Vector3(.007,.009,.002),"142832",eye)
        orb(Vector3(-d*.003-.003,.005,.035),Vector3(.0025,.0025,.001),"fffdfa",eye)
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
    o.position=pos
    o.scale=radii
    o.material_override=material(col)
    return o
func set_layer(i):
    layer=i
    for j in 5:meshes[j].visible=(j==int(far_view) if i==0 else j>=2 and j<=i+1)
    face_root.visible=i==0
    body=meshes[int(far_view)]
func val(k):return float(options.get(k,0))
func update_body(values):
    options=values.duplicate()
    scale.y=1+val("Height")*.1
    for i in 2:
        var src=library[sex][i+1]
        var ar=src[0].duplicate()
        var verts=ar[0].duplicate()
        var bs=[]
        var am=ArrayMesh.new()
        am.blend_shape_mode=Mesh.BLEND_SHAPE_MODE_RELATIVE
        for k in src[1]:
            var key=src[1][k]
            if k in ["Blink","Open"]:
                var d=PackedVector3Array()
                d.resize(verts.size())
                for n in key[0].size():d[key[0][n]]=key[1][n]
                var shape=[]
                shape.resize(Mesh.ARRAY_MAX)
                shape[0]=d
                var normals=PackedVector3Array()
                normals.resize(verts.size())
                shape[1]=normals
                bs.append(shape)
                am.add_blend_shape(k)
            elif val(k)!=0:
                var weight=val(k)
                for n in key[0].size():verts[key[0][n]]+=key[1][n]*weight
        ar[0]=verts
        orig[i]=verts
        am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,ar,bs)
        meshes[i].mesh=am
    set_layer(layer)
func pivot(n):
    return rig.get_bone_global_pose(rig.find_bone(n))
func rotate_joint(n,axis,angle):
    rig.set_bone_pose_rotation(rig.find_bone(n),Quaternion(axis,angle))
func translate_joint(n,delta):
    var k=rig.find_bone(n)
    rig.set_bone_pose_position(k,rig.get_bone_rest(k).origin+delta)
func resize_joint(n,v):rig.set_bone_pose_scale(rig.find_bone(n),v)
func deform(j,trans):
    var a=int(far_view)
    var v=orig[a][j]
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
func place():
    var low=[9.0,9.0]
    var tr=transforms()
    for j in soles[int(far_view)]:
        var v=deform(j,tr)
        var i=int(v.x>0)
        low[i]=minf(low[i],v.y)
    position.y=-minf(low[0],low[1])*scale.y
    support=[low[0]*scale.y+position.y,low[1]*scale.y+position.y]
func aim(n,next,target):
    var k=rig.find_bone(n)
    var axis=(rest[next]-rest[n]).normalized()
    var local=rig.get_bone_global_pose(rig.get_bone_parent(k)).basis.inverse()*(target-pivot(n).origin)
    rig.set_bone_pose_rotation(k,Quaternion(axis,local.normalized()))
func reach(wrist,amount):
    var a=pivot("ArmL").origin
    var axis=(wrist-a).normalized()
    var b=rest.ArmL.distance_to(rest.ForeL)
    var c=rest.ForeL.distance_to(rest.HandL)
    var dist=clampf(wrist.distance_to(a),abs(b-c)+.001,b+c-.001)
    var u=(b*b+dist*dist-c*c)/(2*dist)
    var elbow=a+axis*u+Vector3(.46,-1,-.3).slide(axis).normalized()*sqrt(maxf(0,b*b-u*u))
    var before=pivot("HandL").origin
    aim("ArmL","ForeL",pivot("ForeL").origin.lerp(elbow,amount))
    aim("ForeL","HandL",before.lerp(wrist,amount))
    rig.set_bone_pose_rotation(rig.find_bone("HandL"),Quaternion.IDENTITY.slerp(pivot("ForeL").basis.get_rotation_quaternion().inverse(),amount))
func pose(walk,bend,up,twist,close,blink,jaw,turn,wrist=null,reaching=0.0):
    rig.reset_bone_poses()
    rotate_joint("Spine",Vector3.RIGHT,.27*bend+val("Posture")*.13)
    rotate_joint("Head",Vector3.UP,turn)
    resize_joint("Head",Vector3(1+val("Skull")*.12,1,1+val("Skull")*.05))
    for side in ["L","R"]:
        var d=1 if side=="L" else -1
        translate_joint("Arm"+side,Vector3(d*.055*val("Shoulders"),0,0))
        translate_joint("Thigh"+side,Vector3(d*.027*val("Pelvis"),0,0))
        translate_joint("Shin"+side,Vector3(0,-.049*val("Femur"),0))
        translate_joint("Foot"+side,Vector3(0,.049*val("Femur"),0))
        resize_joint("Foot"+side,Vector3(1+.16*val("FootWidth"),1,1+.14*val("Toes")))
        resize_joint("Hand"+side,Vector3(1+.13*val("Hand"),1+.09*val("Digits"),1+.11*val("Hand")))
        var stride=walk*d
        rotate_joint("Thigh"+side,Vector3.RIGHT,-.45*stride-.78*bend)
        rotate_joint("Shin"+side,Vector3.RIGHT,maxf(0,-stride)*.39+1.48*bend)
        rotate_joint("Foot"+side,Vector3.RIGHT,.26*stride-.70*bend)
        rotate_joint("Clavicle"+side,Vector3.BACK,d*up*.19)
        rig.set_bone_pose_rotation(rig.find_bone("Arm"+side),Quaternion(Vector3.BACK,d*up*.95)*Quaternion(Vector3.RIGHT,.41*stride))
        rotate_joint("Fore"+side,(rest["Hand"+side]-rest["Fore"+side]).normalized(),twist*d*1.3)
        for j in 5:
            rotate_joint("Digit"+str(j)+side,Vector3.BACK,d*close*(.46 if j==0 else -.77))
            rotate_joint("Tip"+str(j)+side,Vector3.BACK,d*close*(.28 if j==0 else -.83))
    if wrist!=null:reach(wrist,reaching)
    face_root.transform=pivot("Head")
    for eye in eyes:eye.scale.y=.032*maxf(.03,1-blink)
    body.set_blend_shape_value(0,blink)
    body.set_blend_shape_value(1,jaw)
    place()
