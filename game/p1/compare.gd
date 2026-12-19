extends "res://room.gd"

const SCALES := [Vector3.ONE, Vector3(.79,1.13,.85)]
const NAMES := ["Front","Side","Back","Oblique","Face","Hand","Feet","Contact"]
const SIZES := [2.60,2.60,2.60,2.60,1.37,.94,.86,.88]
const FOCUS := [1.02,1.02,1.02,1.02,1.405,.665,.226,.803]
const ANGLES := [0.0,PI/2,PI,PI/4,.09,.42,.24,.43]
const VIEW_KEYS := [KEY_F2,KEY_F3,KEY_F4,KEY_F5,KEY_F6,KEY_F7,KEY_F8,KEY_F9]
var comparing := true
var variant := 0
var preset := 0
var orbit := 0.0
var zoom := 1.0
var compare_cam := Camera3D.new()
var actions = preload("res://actions.gd").new()
var panel = preload("res://panel.gd").new()
var stage := Node3D.new()
var last_action := ""
var recorder
var save_path := "user://p1-comparison.json"
var events := PackedStringArray()

func _ready():
    super._ready()
    add_child(actions)
    add_child(stage)
    space.visible = false
    player.get_child(2).visible = false
    space.shadow(player,0,0,1.32,.85)
    player.get_child(3).position.y = .003
    var base := actions.box(Vector3(17,.1,17),"203245")
    base.position.y = -.05
    stage.add_child(base)
    for i in range(-20,21):
        for j in 2:
            var grid := actions.box(Vector3(20,.0004,.004 if i%2==0 else .002),"2c4053")
            grid.position = Vector3(0,.001,.75+.5*i) if j==0 else Vector3(.5*i,.001,.75)
            grid.rotation.y = j*PI/2
            grid.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
            stage.add_child(grid)
    for i in 2:
        var light := DirectionalLight3D.new()
        light.rotation_degrees = Vector3(-43,32,0) if i==0 else Vector3(-22,199,0)
        light.light_energy = .43 if i==0 else .26
        light.light_color = Color("ffeddc" if i==0 else "a7ddff")
        light.shadow_enabled = i==0
        light.directional_shadow_max_distance = 7
        light.shadow_bias = .02
        stage.add_child(light)
    var env := Environment.new()
    env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
    env.tonemap_exposure = .83
    env.background_mode = Environment.BG_COLOR
    env.background_color = Color("23394f")
    env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
    env.ambient_light_color = Color("dbebff")
    env.ambient_light_energy = .43
    compare_cam.environment = env
    compare_cam.projection = Camera3D.PROJECTION_ORTHOGONAL
    add_child(compare_cam)
    compare_cam.make_current()
    var top := CanvasLayer.new()
    add_child(top)
    top.add_child(panel)
    panel.setup(self)
    actions.setup(self)
    var folder := OS.get_environment("LIVS_P1_PROFILE")
    if folder.is_absolute_path() and DirAccess.dir_exists_absolute(folder):
        save_path = folder.path_join("p1-comparison.json")
    set_mode(true)
    load_state()
    if not OS.get_environment("LIVS_P1_CAPTURE").is_empty():
        recorder = preload("res://capture.gd").new()
        add_child(recorder)
        recorder.setup(self)

func sync_compare():
    var target := Vector3(0,FOCUS[preset],.75)
    var angle: float = ANGLES[preset]+orbit
    var size: float = SIZES[preset]*zoom
    var slope := .35
    if preset==4:
        slope = .035
    if preset==5:
        target += Vector3(.35,0,.04)
        slope = .055
    if preset==6:
        slope = .68
    if preset==7:
        target = Vector3(.48,.808,1.27)
        slope = 1.72
        if actions.grip==5:
            target.y = .54
            size = 1.54*zoom
        if actions.trial==2:
            target = Vector3(-.25,1.06,1.14)
            size = 2.91*zoom
    if actions.trial==1 or (actions.trial==2 and preset!=7):
        target += actions.SHIFT
    if not comparing:
        target = player.position+Vector3.UP*1.02
        angle = yaw+.47
        size = 3.1
        slope = 1.25
    compare_cam.position = target+Vector3(sin(angle)*3.1,slope,cos(angle)*3.1)
    compare_cam.look_at(target)
    compare_cam.size = size
    compare_cam.h_offset = size*147/648

func set_variant(value: int):
    variant = clampi(value,0,1)
    actor.scale = SCALES[variant]
    var capsule: CapsuleShape3D = player.get_child(0).shape
    var h: float = 1.79*actor.scale.y
    capsule.height = h
    capsule.radius = .43*maxf(actor.scale.x,actor.scale.z)
    player.get_child(0).position.y = h*.5
    var t: int = actions.trial
    var selected: bool = actions.selected
    actions.reset()
    if selected:
        actions.set_trial(t)
    sync_compare()

func set_preset(value: int):
    preset = clampi(value,0,NAMES.size()-1)
    orbit = 0.0
    zoom = 1.0
    sync_compare()

func set_mode(value: bool):
    comparing = value
    keys.clear()
    player.position = actions.HOME
    player.velocity = Vector3.ZERO
    actor.position = Vector3.ZERO
    actor.rotation = Vector3.ZERO
    actor.visible = true
    yaw = 0.0
    gait = 0.0
    actions.reset()
    sync_compare()

func valid_index(v: Variant, limit: int) -> bool:
    return (v is int or v is float) and v>=0 and v<limit and floor(v)==v

func bounded(v: Variant, lo: float, hi: float) -> bool:
    return (v is int or v is float) and is_finite(v) and v>=lo and v<=hi

func valid(s: Variant) -> bool:
    if not s is Dictionary or not bounded(s.get("schema"),2,2) or s.size()!=5:
        return false
    return valid_index(s.get("variant"),2) and valid_index(s.get("preset"),NAMES.size()) and bounded(s.get("orbit"),-PI,PI) and bounded(s.get("zoom"),.6,1.8)

func save_state(path: String = "") -> bool:
    if path.is_empty():
        path = save_path
    var s := {"schema":2,"variant":variant,"preset":preset,"orbit":orbit,"zoom":zoom}
    if not valid(s) or not actor.scale.is_equal_approx(SCALES[variant]):
        last_action = "Invalid settings"
        return false
    var file := FileAccess.open(path+".new",FileAccess.WRITE)
    last_action = "Save failed"
    if not file:
        return false
    file.store_string(JSON.stringify(s,"",true,true))
    file.close()
    if not valid(JSON.parse_string(FileAccess.get_file_as_string(path+".new"))):
        return false
    if DirAccess.rename_absolute(ProjectSettings.globalize_path(path+".new"),ProjectSettings.globalize_path(path))!=OK:
        return false
    last_action = "Saved"
    return true

func load_state(path: String = "") -> bool:
    if path.is_empty():
        path = save_path
    if not FileAccess.file_exists(path):
        last_action = "No save"
        return false
    var parser := JSON.new()
    if parser.parse(FileAccess.get_file_as_string(path))!=OK:
        last_action = "Invalid JSON"
        return false
    var s: Variant = parser.data
    if not valid(s):
        last_action = "Invalid save"
        return false
    set_variant(int(s.variant))
    set_preset(int(s.preset))
    orbit = s.orbit
    zoom = s.zoom
    set_mode(true)
    last_action = "Loaded"
    return true

func command(k):
    last_action = ""
    if k==KEY_TAB:
        set_variant(1-variant)
    elif k==KEY_F1:
        set_mode(not comparing)
    elif k==KEY_F10:
        save_state()
    elif k==KEY_F11:
        load_state()
    elif k==KEY_SPACE or k==KEY_HOME:
        set_preset(preset)
    elif VIEW_KEYS.has(k):
        if not comparing:
            set_mode(true)
        set_preset(VIEW_KEYS.find(k))
    elif comparing:
        match k:
            KEY_C: actions.crouch = not actions.crouch
            KEY_R: actions.raise_arm = not actions.raise_arm
            KEY_B: actions.blink_time = .36
            KEY_J: actions.mouth_open = not actions.mouth_open
            KEY_G: actions.press_grip()
            KEY_H: actions.move_held()
            KEY_1,KEY_2,KEY_3: actions.set_trial(k-KEY_1)
    sync_compare()

func _input(event):
    if event is InputEventKey and not event.echo:
        if recorder:
            events.append(OS.get_keycode_string(event.keycode)+("+" if event.pressed else "-"))
        if event.keycode==KEY_ESCAPE and event.pressed:
            if recorder:
                recorder.finish()
            get_tree().quit()
            return
        if event.pressed:
            if event.keycode==KEY_F12 and recorder:
                recorder.start()
            else:
                command(event.keycode)
        if not comparing:
            super._input(event)
    if comparing and event is InputEventMouseMotion and event.button_mask & MOUSE_BUTTON_MASK_RIGHT:
        orbit = wrapf(orbit-event.relative.x*.009,-PI,PI)
        if recorder:
            events.append("drag")
        sync_compare()
    if comparing and event is InputEventMouseButton and event.pressed:
        if event.button_index in [MOUSE_BUTTON_WHEEL_UP,MOUSE_BUTTON_WHEEL_DOWN]:
            zoom = clampf(zoom*(.88 if event.button_index==MOUSE_BUTTON_WHEEL_UP else 1.14),.6,1.8)
            if recorder:
                events.append("wheel")
            sync_compare()

func _physics_process(dt):
    if not comparing:
        super._physics_process(dt)
        actor.visible = true
        actions.walking = Vector2(player.get_position_delta().x,player.get_position_delta().z).length()>.002
    actions.feedback(dt)
    sync_compare()
    panel.refresh()
