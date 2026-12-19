extends Node3D

const Build = preload("res://build.gd")
var space = preload("res://space.gd").new()
var player = CharacterBody3D.new()
var cam = Camera3D.new()
var actor
var bones
var yaw = 0.0
var tilt = .24
var gait = 0.0
var keys = {}
var probe = ""
var last = -100
var count = 0
var ticket = ""

func _ready():
    add_child(space)
    space.furnish(Build.COLOR)
    add_child(player)
    player.position = Vector3(-.65,.04,0.75)
    var shape = CollisionShape3D.new()
    shape.shape = CapsuleShape3D.new()
    shape.shape.radius = .43
    shape.shape.height = 1.79
    shape.position.y = .895
    player.add_child(shape)
    actor = preload("res://pip.glb").instantiate()
    player.add_child(actor)
    space.shadow(player,0,0,1.56,1.07)
    bones = actor.find_children("*","Skeleton3D")[0]
    add_child(cam)
    cam.fov = 54
    cam.near = .045
    update_view()
    var ui = CanvasLayer.new()
    add_child(ui)
    var strip = PanelContainer.new()
    ui.add_child(strip)
    strip.position = Vector2(25,22)
    style(strip)
    var row = HBoxContainer.new()
    strip.add_child(row)
    row.add_theme_constant_override("separation",15)
    label(row,"L I V S",21,"fff7e2")
    label(row,"/    SUNROOM",15,"90d6c8")
    label(row,Build.ID,17,"ffdc89")
    var help = PanelContainer.new()
    ui.add_child(help)
    help.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT)
    help.position = Vector2(1152-436,648-66)
    style(help)
    label(help,"WASD   WALK       ARROWS   LOOK       ESC   EXIT",15,"fff7e2")
    # Opt-in QA recorder. Only records this viewport and the disposable ticket.
    var path = OS.get_environment("LIVS_P0_PROBE")
    if path.is_absolute_path() and FileAccess.file_exists(path.path_join("test-save.txt")):
        probe = path
        ticket = FileAccess.get_file_as_string(path.path_join("test-save.txt")).strip_edges()
        log_event("loaded")
        RenderingServer.frame_post_draw.connect(capture)

func style(panel):
    var s = StyleBoxFlat.new()
    s.bg_color = Color("122c37ef")
    s.set_corner_radius_all(9)
    s.content_margin_left = 18
    s.content_margin_right = 18
    s.content_margin_top = 10
    s.content_margin_bottom = 10
    panel.add_theme_stylebox_override("panel",s)

func label(parent, value, size, col):
    var l = Label.new()
    l.text = value
    l.add_theme_font_size_override("font_size",size)
    l.add_theme_color_override("font_color",Color(col))
    parent.add_child(l)

func log_event(what):
    if probe.is_empty():
        return
    var path = probe.path_join("run.jsonl")
    var f = FileAccess.open(path,FileAccess.READ_WRITE if FileAccess.file_exists(path) else FileAccess.WRITE)
    f.seek_end()
    f.store_line(JSON.stringify({"event":what,"ms":Time.get_ticks_msec(),"pid":OS.get_process_id(),
        "exe":OS.get_executable_path(),"build":Build.ID,"vase":space.vase.get_child(0).material_override.albedo_color.to_html(false),
        "save":ticket,"position":[player.position.x,player.position.y,player.position.z],
        "yaw":yaw,"pitch":tilt,"frame":count}))

func capture():
    var now = Time.get_ticks_msec()
    if count >= 360 or now-last < 62:
        return
    last = now
    var image = get_viewport().get_texture().get_image()
    image.save_jpg(probe.path_join("%04d.jpg"%count),.94)
    log_event("draw")
    count += 1

func _notification(what):
    if what == NOTIFICATION_APPLICATION_FOCUS_OUT:
        keys.clear()

func _input(event):
    if event is InputEventKey and not event.echo:
        var k = event.keycode
        if k == KEY_ESCAPE and event.pressed:
            log_event("escape")
            get_tree().quit()
        if k in [KEY_W,KEY_S,KEY_D,KEY_A,KEY_LEFT,KEY_RIGHT,KEY_UP,KEY_DOWN]:
            keys[k] = int(event.pressed)
            log_event(OS.get_keycode_string(k)+(" down" if event.pressed else " up"))
    if event is InputEventMouseMotion and event.button_mask & MOUSE_BUTTON_MASK_RIGHT:
        yaw -= event.relative.x*.005
        tilt = clampf(tilt+event.relative.y*.004,.04,.69)

func axis(a,b):
    return keys.get(a,0)-keys.get(b,0)

func update_view():
    var pivot = player.position+Vector3.UP*1.08
    var dir = Vector3(0,sin(tilt),cos(tilt)).rotated(Vector3.UP,yaw)
    var ray = PhysicsRayQueryParameters3D.create(pivot,pivot+dir*4.6,1,[player.get_rid()])
    var hit = get_world_3d().direct_space_state.intersect_ray(ray)
    var radius = 4.6 if hit.is_empty() else maxf(.15,pivot.distance_to(hit.position)-.17)
    cam.position = pivot+dir*radius
    cam.look_at(pivot)
    actor.visible = radius > 1.15

func _physics_process(dt):
    yaw += axis(KEY_LEFT,KEY_RIGHT)*1.65*dt
    tilt = clampf(tilt + axis(KEY_DOWN,KEY_UP)*dt,.04,.69)
    var dir = Vector3(axis(KEY_D,KEY_A),0,axis(KEY_S,KEY_W)).normalized().rotated(Vector3.UP,yaw)
    player.velocity = dir*2.52 + Vector3.DOWN*.85
    player.move_and_slide()
    var walk = player.get_position_delta().length() > .002
    if walk:
        actor.rotation.y = lerp_angle(actor.rotation.y,atan2(dir.x,dir.z),minf(1,dt*14))
        gait += dt*10
    var wave = sin(gait) if walk else 0.0
    actor.position.y = .021+abs(wave)*.038
    for limb in ["Arm0","Arm2","Leg0","Leg2"]:
        var i = bones.find_bone(limb)
        var rest = bones.get_bone_rest(i).basis.get_rotation_quaternion()
        var swing = (.48 if limb in ["Arm0","Leg2"] else -.48)*wave
        bones.set_bone_pose_rotation(i,rest*Quaternion(Vector3.RIGHT,swing))
    update_view()
