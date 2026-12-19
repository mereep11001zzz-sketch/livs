extends Node3D
## Articulated diagnostic attachments for Pip, not an anatomical rig or final character.
const HOME := Vector3(0,0,0.75)
const PROP_START := Vector3(.48,.76,1.27)
const TOOL_WIDTH := .18
const JAW_WIDTH := .034
const MAX_REACH := .70
const HAND_REST := Vector3(.37,.48,.02)

var lab
var tool: MeshInstance3D
var glove: Node3D
var left_jaw: MeshInstance3D
var right_jaw: MeshInstance3D
var link: MeshInstance3D
var eyes: Array[MeshInstance3D] = []
var mouth: MeshInstance3D
var crouch := false
var raise_arm := false
var mouth_open := false
var blink_time := 0.0
var grip := 0 # idle, reach, closing, held, held offset, released
var trial := 0 # home, common translated, actor-only translated
var hand_origin := Vector3.ZERO
var drop_v := 0.0
var grip_t := 0.0
var stance := 0.0
var report := ""
var last_contact: Dictionary = {}

func box(dims: Vector3, hue: String) -> MeshInstance3D:
    var node := MeshInstance3D.new()
    var mesh := BoxMesh.new()
    mesh.size = dims
    node.mesh = mesh
    var mat := StandardMaterial3D.new()
    mat.albedo_color = Color(hue)
    mat.roughness = .76
    node.material_override = mat
    return node

func setup(app):
    lab = app
    tool = box(Vector3(TOOL_WIDTH,.17,.15),"efad38")
    add_child(tool)
    glove = Node3D.new()
    add_child(glove)
    left_jaw = box(Vector3(JAW_WIDTH,.12,.14),"79f3d6")
    right_jaw = box(Vector3(JAW_WIDTH,.12,.14),"79f3d6")
    glove.add_child(left_jaw)
    glove.add_child(right_jaw)
    for i in [-1,1]:
        var eye := box(Vector3(.068,.054,.018),"a8fff5")
        add_child(eye)
        eyes.append(eye)
    mouth = box(Vector3(.14,.028,.018),"122434")
    add_child(mouth)
    link = box(Vector3(.072,.072,1),"327975")
    add_child(link)
    reset()

func world_bone(name: String) -> Transform3D:
    var i: int = lab.bones.find_bone(name)
    return lab.bones.global_transform * lab.bones.get_bone_global_pose(i)

func rest_rotation(name: String, axis: Vector3, angle: float):
    var i: int = lab.bones.find_bone(name)
    var rest: Quaternion = lab.bones.get_bone_rest(i).basis.get_rotation_quaternion()
    lab.bones.set_bone_pose_rotation(i,rest * Quaternion(axis,angle))

func reset():
    crouch = false
    raise_arm = false
    mouth_open = false
    blink_time = 0.0
    stance = 0.0
    set_trial(0)

func set_trial(n: int):
    trial = clampi(n,0,2)
    var shift := Vector3(-1.15,0,.26)
    if lab.comparing:
        lab.player.position = HOME + (shift if trial > 0 else Vector3.ZERO)
    tool.global_position = PROP_START + (shift if trial == 1 else Vector3.ZERO)
    grip = 0
    grip_t = 0.0
    drop_v = 0.0
    last_contact.clear()
    report = ["Home","Both moved","Actor only"][trial]

func press_grip():
    if not lab.comparing:
        return
    if grip != 0 and grip != 3 and grip != 4 and grip != 5:
        return
    if grip == 0:
        grip = 1
        grip_t = 0.0
        last_contact.clear()
        report = "Reaching"
    elif grip in [3,4]:
        grip = 5
        drop_v = 0.0
        report = "Released"
    else:
        set_trial(trial)

func move_held():
    if grip == 3:
        grip = 4
        grip_t = 0.0
        report = "Moving held tool"

func shoulder() -> Vector3:
    return world_bone("Arm2").origin

func origin_grip() -> Vector3:
    return lab.actor.to_global(HAND_REST)

func contact() -> Dictionary:
    var center := tool.global_position
    var dl := (center.x-TOOL_WIDTH*.5) - (left_jaw.global_position.x+JAW_WIDTH*.5)
    var dr := (right_jaw.global_position.x-JAW_WIDTH*.5) - (center.x+TOOL_WIDTH*.5)
    var dy := absf(glove.global_position.y-center.y)
    var dz := absf(glove.global_position.z-center.z)
    return {"left_m":dl,"right_m":dr,"y_m":dy,"z_m":dz,"reach_m":shoulder().distance_to(center),
            "valid":absf(dl)<.008 and absf(dr)<.008 and dy<.03 and dz<.03 and shoulder().distance_to(center)<MAX_REACH}

func feedback(dt: float):
    var active: bool = lab.comparing
    glove.visible = active and grip in [1,2,3,4]
    link.visible = glove.visible
    tool.visible = active
    if active:
        stance = move_toward(stance,1.0 if crouch else 0.0,dt*4.0)
        # Pip has no knees. Tilt both legs at the hip, then keep their broad shoe soles on the floor.
        var pitch := 1.12*stance
        rest_rotation("Leg0",Vector3.RIGHT,pitch)
        rest_rotation("Leg2",Vector3.RIGHT,pitch)
        lab.actor.position.y = lab.actor.scale.y*(.482*cos(pitch)+.247*sin(pitch)-.490)
        rest_rotation("Arm0",Vector3.FORWARD,-1.27 if raise_arm else 0.0)
        rest_rotation("Arm2",Vector3.RIGHT,-.75 if glove.visible else 0.0)
    var head := world_bone("Head")
    blink_time = maxf(0.0,blink_time-dt)
    var lid := 1.0-0.94*sin(PI*blink_time/.24)
    for i in eyes.size():
        eyes[i].visible = active
        eyes[i].global_transform = head.translated_local(Vector3((i*2-1)*.087,.318,.394))
        eyes[i].scale.y *= lid
    mouth.visible = active
    mouth.global_transform = head.translated_local(Vector3(0,.260,.392))
    mouth.scale.y *= 2.6 if mouth_open else .68
    if not active:
        return

    var opening := .095
    var hand := origin_grip()
    if grip in [1,2,3,4]:
        var target := PROP_START + (Vector3(-1.15,0,.26) if trial == 1 else Vector3.ZERO)
        if grip == 4:
            target += Vector3(.12,.16,-.08)*clampf(grip_t/.30,0.0,1.0)
        var direction := target - shoulder()
        var reachable := direction.length() < MAX_REACH
        if not reachable:
            target = shoulder()+direction.limit_length(MAX_REACH-.04)
        grip_t += dt
        if grip == 1:
            hand = hand.lerp(target,smoothstep(0.0,.30,grip_t))
            if grip_t >= .30:
                grip = 2
                grip_t = 0.0
        else:
            hand = target
            opening *= (1.0-clampf(grip_t/.15,0.0,1.0)) if grip == 2 else 0.0
        glove.global_position = hand
        var jaw_span := TOOL_WIDTH*.5+JAW_WIDTH*.5+opening
        left_jaw.position.x = -jaw_span
        right_jaw.position.x = jaw_span
        var start := world_bone("Arm2").translated_local(Vector3(.02,-.27,.06)).origin
        if start.distance_to(hand) > .001:
            link.global_position = (start+hand)*.5
            link.look_at(hand)
            link.scale.z = start.distance_to(hand)
        if grip == 2 and grip_t >= .15:
            last_contact = contact()
            if last_contact.valid:
                grip = 3
                report = "Held · both jaws contact"
            else:
                grip = 0
                report = "Out of reach · not held"
        elif grip in [3,4]:
            tool.global_position = hand
            last_contact = contact()
    elif grip == 5:
        if tool.position.y > .085:
            drop_v += 9.8*dt
            tool.position.y = maxf(.085,tool.position.y-drop_v*dt)
