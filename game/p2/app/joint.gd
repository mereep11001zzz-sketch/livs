extends RefCounted
# Draw only the three actual left-arm bone ranges, with the same skin binding.
var display
var captions=[]
var enabled=false
func setup(lab):
    for i in 3:
        var c=lab.label(26,527+29*i,["●   Humerus","●   Ulna","●   Radius"][i],16,["f6e6bb","7de4cf","ff997f"][i])
        captions.append(c)
        c.hide()
func close(lab):
    if not enabled:return
    enabled=false
    for c in captions:c.hide()
    if is_instance_valid(display):
        display.hide()
        display.queue_free()
    lab.people[lab.who].set_layer(0)
func open(lab):
    var a=lab.people[lab.who]
    if a.special:return
    lab.view=8
    lab.arm_view=true
    lab.elbow_view=true
    lab.measured=false
    lab.zoom=1.
    lab.orbit=0.
    a.ensure_tissues()
    var old=a.meshes[2].mesh.surface_get_arrays(0)
    var mesh=ArrayMesh.new()
    for i in 3:
        var range_info=a.meta.arm_paths.Structure[i]
        var lo=int(range_info[3])
        var hi=int(range_info[4])
        var ar=[]
        ar.resize(Mesh.ARRAY_MAX)
        ar[0]=old[0].slice(lo,hi)
        ar[1]=old[1].slice(lo,hi)
        for ix in [Mesh.ARRAY_BONES,Mesh.ARRAY_WEIGHTS]:ar[ix]=old[ix].slice(4*lo,4*hi)
        var tri=PackedInt32Array()
        for ix in old[Mesh.ARRAY_INDEX]:
            if ix>=lo and ix<hi:tri.append(ix-lo)
        ar[Mesh.ARRAY_INDEX]=tri
        mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,ar)
        var m=a.material(["f6e6bb","67d8bd","f6876b"][i])
        mesh.surface_set_material(i,m)
        captions[i].show()
    display=MeshInstance3D.new()
    a.rig.add_child(display)
    display.mesh=mesh
    display.skeleton=NodePath("..")
    display.skin=a.meshes[2].skin
    a.body.hide()
    a.face_root.hide()
    enabled=true
func tissue(lab):
    var a=lab.people[lab.who]
    a.set_layer(1 if a.layer==2 else 2)
    a.meshes[2].hide()
func layout(lab):
    var a=lab.people[lab.who]
    var h=a.pivot("ArmL")
    var center=a.to_global(a.pivot("ForeL").origin)
    var down=h.basis*(a.rest.ForeL-a.rest.ArmL).normalized()
    var right=h.basis*(Vector3.BACK.cross(a.rest.HandL-a.rest.ForeL)).normalized()
    var side=right.rotated(down,.08+lab.orbit)
    lab.cam.position=center+side*2.
    lab.cam.look_at(center,-down)
    lab.cam.size=.145*lab.zoom
    lab.cam.h_offset=lab.cam.size*134/648
    lab.piece.hide()
    var q=a.rig.get_bone_pose_rotation(a.rig.find_bone("ForeL"))
    lab.active.text="ELBOW   /   "+a.sex+"   •   %.1f°"%rad_to_deg(q.get_angle())
    lab.status.text="F   Skin       Drag   Orbit"
    lab.action.text="L  Bones     •     Forearm rotation" if a.layer==2 else "L  Muscles    •    Forearm rotation"
static func snapshot(lab,event):
    var a=lab.people[lab.who]
    a.ensure_tissues()
    var ar=a.meshes[2].mesh.surface_get_arrays(0)
    var fk=a.transforms()
    var p=PackedVector3Array()
    for j in range(int(a.meta.arm_paths.Structure[0][3]),int(a.meta.arm_paths.Structure[2][4])):
        var pt=Vector3.ZERO
        for k in range(4*j,4*j+4):pt+=(fk[a.idx[2][k]]*ar[0][j])*a.wts[2][k]
        p.append(a.to_global(pt))
    var q=a.rig.get_bone_pose_rotation(a.rig.find_bone("ForeL"))
    event.elbow_deg=rad_to_deg(q.get_angle())
    event.bones_view=lab.joint.enabled
    event.tendon=lab.joint.enabled and a.layer==2
    event.origin=lab.triple(a.to_global(a.pivot("ForeL").origin))
    var f=FileAccess.open(lab.folder.path_join("%04d.joint"%event.n),FileAccess.WRITE)
    f.store_buffer(p.to_byte_array())
    f.close()
static func sample(lab):
    lab.neutral()
    lab.pair=true
    lab.who=0
    lab.both(KEY_0)
    for i in 2:
        for lod in 2:
            var prefix=["M","F"][i]+str(lod)+"-"
            lab.tap(KEY_G)
            lab.tap(KEY_F)
            await lab.record(prefix+"reach",19)
            await lab.record(prefix+"hold",21)
            lab.tap(KEY_K)
            await lab.record(prefix+"move",12)
            await lab.record(prefix+"carry",17)
            lab.tap(KEY_L)
            await lab.record(prefix+"tendon",16)
            lab.tap(KEY_L)
            lab.drag()
            await lab.record(prefix+"orbit",14)
            lab.tap(KEY_F)
            await lab.record(prefix+"skin",13)
            lab.tap(KEY_E)
            await lab.record(prefix+"grip",15)
            lab.tap(KEY_G)
            lab.tap(KEY_F)
            await lab.record(prefix+"release",30)
            lab.tap(KEY_G)
            lab.tap(KEY_N)
        lab.tap(KEY_TAB)
