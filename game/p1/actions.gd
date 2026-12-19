extends Node3D
# World-aligned parallel gripper. Dimensions are metres. Only the workpiece
# follows a confirmed grip. Its rest position is independent of the rig.
const HOME := Vector3(0,0,.75)
const SHIFT := Vector3(-1.15,0,.26)
const PROP_START := Vector3(.48,.76,1.27)
const BLOCK := Vector3(.18,.17,.15)
const PAD := Vector3(.034,.12,.20)
const MAX_REACH := .70
const TOL := .00002
const STATES := ["Ready","Reaching","Closing","Holding","Carrying","Released","Out of reach"]
var lab
var tool: MeshInstance3D
var glove := Node3D.new()
var fingers: Array[MeshInstance3D] = []
var bridge: MeshInstance3D
var link: MeshInstance3D
var eyes: Array[MeshInstance3D] = []
var mouth: MeshInstance3D
var soles := {}
var crouch := false
var raise_arm := false
var mouth_open := false
var blink_time := 0.0
var jaw := 0.0
var lift := 0.0
var stance := 0.0
var grip := 0
var trial := 0
var grip_t := 0.0
var released_at := Vector3.ZERO
var goal := Vector3.ZERO
var offset := Vector3.ZERO
var last_contact := {}
var selected := false
var face_ratio := 1.0
var walking := false

func box(dims: Vector3, hue: String) -> MeshInstance3D:
    var node := MeshInstance3D.new()
    var mesh := BoxMesh.new()
    mesh.size = dims
    node.mesh = mesh
    var mat := StandardMaterial3D.new()
    mat.albedo_color = Color(hue)
    mat.roughness = .68
    node.material_override = mat
    return node

func setup(app):
    lab = app
    tool = box(BLOCK,"e27b22")
    add_child(tool)
    add_child(glove)
    for i in 2:
        var finger := box(PAD,"27bda4")
        glove.add_child(finger)
        fingers.append(finger)
    bridge = box(Vector3(.24,.068,.04),"43869c")
    glove.add_child(bridge)
    bridge.position.z = -.15
    link = box(Vector3(.058,.058,1),"63a6b0")
    add_child(link)
    var skin_mesh: MeshInstance3D = lab.bones.find_children("*","MeshInstance3D")[0]
    for i in skin_mesh.mesh.get_surface_count():
        var mat = skin_mesh.mesh.surface_get_material(i)
        var shell = mat.duplicate()
        shell.albedo_color *= Color(.79,.79,.79,1)
        skin_mesh.set_surface_override_material(i,shell)
        if mat.resource_name.to_lower().contains("96fff2") or (mat.albedo_color.g>.93 and mat.albedo_color.r<.75 and mat.albedo_color.b>.87):
            # Replace only Pip's original static cyan pixels, never the visor.
            var hidden := StandardMaterial3D.new()
            hidden.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
            hidden.albedo_color = Color(0,0,0,0)
            skin_mesh.set_surface_override_material(i,hidden)
    for side in ["Leg0","Leg2"]:
        cache_sole(skin_mesh,side)
        var eye := box(Vector3(.075,.147,.021),"97ffef")
        eye.material_override.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
        add_child(eye)
        eyes.append(eye)
    mouth = box(Vector3(.127,.025,.014),"ffb16a")
    mouth.material_override.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
    add_child(mouth)
    reset()

func world_bone(bone_name: String) -> Transform3D:
    var i: int = lab.bones.find_bone(bone_name)
    return lab.bones.global_transform * lab.bones.get_bone_global_pose(i)

func cache_sole(mesh: MeshInstance3D, side: String):
    # Both shoe materials are rigidly weighted to a single leg in the P0 GLB.
    var points := PackedVector3Array()
    var skin := mesh.skin
    var bone: int = lab.bones.find_bone(side)
    for surface in mesh.mesh.get_surface_count():
        var a := mesh.mesh.surface_get_arrays(surface)
        for j in a[Mesh.ARRAY_VERTEX].size():
            var v: Vector3 = a[Mesh.ARRAY_VERTEX][j]
            if v.y > .26:
                continue
            for k in range(4*j,4*j+4):
                if a[Mesh.ARRAY_WEIGHTS][k] < .9999:
                    continue
                var bind: int = a[Mesh.ARRAY_BONES][k]
                if skin.get_bind_name(bind)==side or skin.get_bind_bone(bind)==bone:
                    points.append(skin.get_bind_pose(bind)*v)
    if points.is_empty():
        push_error("Pip shoe surface missing: "+side)
    soles[side] = points

func low(side: String) -> float:
    var t := world_bone(side)
    var y := INF
    for v in t * soles[side]:
        y = minf(y,v.y)
    return y

func rest_rotation(side: String, axis: Vector3, angle: float):
    var i: int = lab.bones.find_bone(side)
    var rest: Quaternion = lab.bones.get_bone_rest(i).basis.get_rotation_quaternion()
    lab.bones.set_bone_pose_rotation(i,rest * Quaternion(axis,angle))

func reset():
    crouch = false
    raise_arm = false
    mouth_open = false
    walking = false
    blink_time = 0.0
    jaw = 0.0
    lift = 0.0
    stance = 0.0
    lab.bones.reset_bone_poses()
    set_trial(0)
    selected = false
    feedback(0.0)

func set_trial(n: int):
    selected = true
    trial = clampi(n,0,2)
    if lab.comparing:
        lab.player.position = HOME + (SHIFT if trial>0 else Vector3.ZERO)
    tool.global_position = PROP_START + (SHIFT if trial==1 else Vector3.ZERO)
    grip = 0
    grip_t = 0.0
    offset = Vector3.ZERO
    last_contact.clear()

func press_grip():
    if not lab.comparing:
        return
    selected = true
    if grip==0:
        goal = tool.global_position
        grip = 1
        grip_t = 0.0
    elif grip in [3,4]:
        released_at = tool.global_position
        grip = 5
        grip_t = 0.0
    elif grip==5:
        set_trial(trial)

func move_held():
    if grip==3:
        grip = 4
        grip_t = 0.0

func shoulder() -> Vector3:
    return world_bone("Arm2").origin

func overlap(a: AABB,b: AABB,axis: int) -> float:
    return maxf(0.0,minf(a.end[axis],b.end[axis])-maxf(a.position[axis],b.position[axis]))

func coords(v: Vector3) -> Array:
    return [v.x,v.y,v.z]

func contact() -> Dictionary:
    # This fixture has world-parallel box faces, including while translating.
    # Derive extents from the rendered meshes, not from desired pad commands.
    var block: AABB = tool.global_transform * tool.get_aabb()
    var data := {"center":coords(tool.global_position),"shoulder":coords(shoulder()),
        "hand":coords(glove.global_position),"visible":glove.visible}
    data.reach_m = shoulder().distance_to(tool.global_position)
    var rear: AABB = bridge.global_transform * bridge.get_aabb()
    data.bridge_gap_m = block.position.z-rear.end.z
    var strut: AABB = link.global_transform * link.get_aabb()
    data.strut_gap_m = block.position.z-strut.end.z
    data.valid = glove.visible and data.reach_m<=MAX_REACH and data.bridge_gap_m>=0 and data.strut_gap_m>=0
    for i in 2:
        var f := fingers[i]
        var pad: AABB = f.global_transform * f.get_aabb()
        var gap := block.position.x-pad.end.x if i==0 else pad.position.x-block.end.x
        var y := overlap(pad,block,1)
        var z := overlap(pad,block,2)
        var key := "left" if i==0 else "right"
        data[key+"_m"] = gap
        data[key+"_area"] = y*z
        data[key+"_pad"] = coords(f.global_position)
        data[key+"_yz"] = [y,z]
        data.valid = data.valid and absf(gap)<=TOL and y*z>.012 and f.global_basis.is_equal_approx(Basis.IDENTITY)
    return data

func ground():
    var sides := ["Leg0","Leg2"]
    for side in sides:
        var idx: int = lab.bones.find_bone(side)
        lab.bones.set_bone_pose_position(idx,lab.bones.get_bone_rest(idx).origin)
    lab.actor.position.y = 0.0
    var l := low("Leg0")
    var r := low("Leg2")
    var plant := minf(l,r)
    lab.actor.position.y = -plant
    if walking:
        # One foot supports. The opposite shoe clears the floor on its swing.
        var stride := sin(float(lab.gait))
        for i in 2:
            var bone: int = lab.bones.find_bone(sides[i])
            var delta := .074*maxf(0.0,stride if i==0 else -stride) - ((l if i==0 else r)-plant)
            var rest: Vector3 = lab.bones.get_bone_rest(bone).origin
            lab.bones.set_bone_pose_position(bone,rest+Vector3.UP*delta/lab.actor.scale.y)

func feedback(dt: float):
    var active: bool = lab.comparing
    if active:
        walking = false
    stance = move_toward(stance,1.0 if crouch else 0.0,dt*4)
    lift = move_toward(lift,1.0 if raise_arm else 0.0,dt*3.5)
    if not walking:
        rest_rotation("Leg0",Vector3.RIGHT,-1.18*stance)
        rest_rotation("Leg2",Vector3.RIGHT,-1.18*stance)
        rest_rotation("Arm0",Vector3.FORWARD,-1.72*lift)
        var deployed := 1.0 if grip!=0 else 0.0
        if grip==1:
            deployed = smoothstep(0,.3,grip_t)
        if grip==5:
            deployed = 1.0-smoothstep(.43,.70,grip_t)
        rest_rotation("Arm2",Vector3.RIGHT,-.65*deployed)
    ground()
    var head := world_bone("Head")
    blink_time = maxf(0.0,blink_time-dt)
    face_ratio = 1.0-.965*sin(PI*blink_time/.36)
    for i in 2:
        eyes[i].global_transform = head.translated_local(Vector3((i*2-1)*.164,.33,.383))
        eyes[i].scale.y *= face_ratio
    mouth.global_transform = head.translated_local(Vector3(0,.211,.383))
    jaw = move_toward(jaw,1.0 if mouth_open else 0.0,dt*5)
    mouth.scale.y *= .59+2.35*jaw
    tool.visible = active and (selected or lab.preset==7)
    glove.visible = active and (grip in [1,2,3,4,6] or (grip==5 and grip_t<.69))
    link.visible = glove.visible
    if not active:
        return
    grip_t += dt
    var wrist := world_bone("Arm2").translated_local(Vector3(.044,.355,0)).origin
    var rest := wrist + Vector3(.069,.045,.302)
    var hand := rest
    var opening := .065
    if grip in [1,2,3,4,6]:
        var reach := goal-shoulder()
        var target := shoulder()+reach.limit_length(MAX_REACH)
        if grip==1:
            # Center the open pads laterally before either tip enters the prop depth.
            hand = rest.lerp(target,smoothstep(.13,.38,grip_t))
            hand.x = lerpf(rest.x,target.x,smoothstep(0,.13,grip_t))
            if grip_t<.13 and reach.length()<=MAX_REACH:
                hand.z = minf(hand.z,target.z-.17)
            if grip_t>=.38:
                grip = 2 if reach.length()<=MAX_REACH else 6
                grip_t = 0.0
        else:
            hand = target
            if grip==2:
                opening *= 1.0-smoothstep(.0,.21,grip_t)
            elif grip in [3,4]:
                opening = 0.0
                if grip==4:
                    hand += Vector3(.12,.16,-.08)*smoothstep(0,.42,grip_t)
    elif grip==5:
        opening *= smoothstep(.0,.10,grip_t)
        hand = (released_at-offset).lerp(rest,smoothstep(.43,.70,grip_t))
        tool.global_position.y = maxf(BLOCK.y/2,released_at.y-4.9*pow(maxf(0,grip_t-.10),2))
    glove.global_position = hand
    var half_span := BLOCK.x*.5+PAD.x*.5+opening
    for i in 2:
        fingers[i].position = Vector3((2*i-1)*half_span,0,-.03)
    bridge.scale.x = (half_span*2+PAD.x)/.24
    var tip := hand-Vector3(0,0,.17)
    if wrist.distance_to(tip)>.0001:
        link.global_position = (wrist+tip)*.5
        link.look_at(tip,Vector3.UP if absf(wrist.direction_to(tip).y)<.999 else Vector3.RIGHT)
        link.scale.z = wrist.distance_to(tip)
    if grip==2 and grip_t>=.21:
        last_contact = contact()
        if last_contact.valid:
            offset = tool.global_position-hand
            grip = 3
        else:
            grip = 6
    elif grip in [3,4]:
        tool.global_position = hand+offset
        last_contact = contact()
        if not last_contact.valid:
            press_grip()
    elif grip==6:
        last_contact = contact()
