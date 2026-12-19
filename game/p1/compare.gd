extends "res://room.gd"
## P1 comparison checkpoint. P0 room, movement and GLB are reused in a working copy.
const SAVE := "user://p1-comparison.json"
const SCALES := [Vector3.ONE, Vector3(0.79, 1.13, 0.85)]
const ANGLES := [0.0, PI / 2.0, PI, PI / 4.0, PI / 4.0, PI / 4.0]
const NAMES := ["Front", "Side", "Back", "Oblique", "Face", "Hands / feet"]
const FOCUSES := [1.04, 1.04, 1.04, 1.04, 1.68, 0.56]
const SIZES := [2.62, 2.62, 2.62, 2.62, 0.78, 1.60]
var comparing := true
var variant := 0
var preset := 0
var orbit := 0.0
var zoom := 1.0
var compare_cam := Camera3D.new()
var status := Label.new()
var last_action := ""

func _ready():
    super._ready()
    compare_cam.projection = Camera3D.PROJECTION_ORTHOGONAL
    add_child(compare_cam)
    var top := CanvasLayer.new()
    add_child(top)
    var panel := PanelContainer.new()
    top.add_child(panel)
    panel.position = Vector2(25, 94)
    style(panel)
    var col := VBoxContainer.new()
    panel.add_child(col)
    status.add_theme_font_size_override("font_size", 19)
    col.add_child(status)
    var row := HBoxContainer.new()
    col.add_child(row)
    add_button(row, "A / B", func(): set_variant(1 - variant))
    for i in NAMES.size():
        add_button(row, NAMES[i], set_preset.bind(i))
    var row2 := HBoxContainer.new()
    col.add_child(row2)
    add_button(row2, "Reset view", func(): set_preset(preset))
    add_button(row2, "Walk / Compare", func(): set_mode(not comparing))
    add_button(row2, "Save", func(): save_state())
    add_button(row2, "Load", func(): load_state())
    label(col, "Compare: right-drag to orbit, wheel to zoom. Walk: WASD, arrows to look.", 13, "c2e9e2")
    load_state()
    set_mode(true)

func add_button(row, label_text: String, handler: Callable):
    var button := Button.new()
    button.text = label_text
    button.focus_mode = Control.FOCUS_NONE
    button.pressed.connect(handler)
    row.add_child(button)

func sync_compare():
    if is_instance_valid(status) and status.is_inside_tree():
        status.text = "LIVS  /  P1 LAB   |   Fixture %s   |   %s%s" % [("A" if variant == 0 else "B"), (NAMES[preset] if comparing else "Walk"), ("  ·  " + last_action if not last_action.is_empty() else "")]
    if not comparing:
        return
    var target := Vector3(0.0, FOCUSES[preset], 0.75)
    var angle: float = ANGLES[preset] + orbit
    compare_cam.position = target + Vector3(sin(angle) * 3.1, 0.08, cos(angle) * 3.1)
    compare_cam.look_at(target)
    compare_cam.size = SIZES[preset] * zoom

func set_variant(value: int):
    variant = clampi(value, 0, SCALES.size()-1)
    actor.scale = SCALES[variant]
    var capsule: CapsuleShape3D = player.get_child(0).shape
    var h: float = 1.79 * actor.scale.y
    capsule.height = h
    capsule.radius = 0.43 * maxf(actor.scale.x, actor.scale.z)
    player.get_child(0).position.y = h * 0.5
    sync_compare()

func set_preset(value: int):
    preset = clampi(value, 0, NAMES.size()-1)
    orbit = 0.0
    zoom = 1.0
    sync_compare()

func set_mode(value: bool):
    comparing = value
    keys.clear()
    if comparing:
        player.position = Vector3(0.0, 0.0, 0.75)
        player.velocity = Vector3.ZERO
        actor.position = Vector3.ZERO
        actor.rotation = Vector3.ZERO
        actor.visible = true
        bones.reset_bone_poses()
        compare_cam.make_current()
    else:
        cam.make_current()
    sync_compare()

func save_state(path: String = SAVE) -> bool:
    var f := FileAccess.open(path, FileAccess.WRITE)
    if f == null:
        last_action = "Save failed"
        sync_compare()
        return false
    f.store_string(JSON.stringify({"schema": 1, "variant": variant, "preset": preset}))
    f.flush()
    last_action = "Saved"
    sync_compare()
    return true

func load_state(path: String = SAVE) -> bool:
    if not FileAccess.file_exists(path):
        return false
    var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(path))
    if not (parsed is Dictionary) or parsed.get("schema", -1) != 1:
        last_action = "Unsupported save"
        sync_compare()
        return false
    var v: Variant = parsed.get("variant")
    var p: Variant = parsed.get("preset")
    if not valid_index(v,SCALES.size()) or not valid_index(p,NAMES.size()):
        last_action = "Invalid save"
        sync_compare()
        return false
    set_variant(int(v))
    set_preset(int(p))
    set_mode(true)
    last_action = "Loaded"
    sync_compare()
    return true

func valid_index(value: Variant, limit: int) -> bool:
    if not (value is int or value is float):
        return false
    return value >= 0 and value < limit and floor(value) == value

func _input(event):
    if event is InputEventKey and event.pressed and not event.echo:
        match event.keycode:
            KEY_TAB: set_variant(1 - variant); return
            KEY_F1: set_mode(not comparing); return
    if comparing:
        if event is InputEventMouseMotion and event.button_mask & MOUSE_BUTTON_MASK_RIGHT:
            orbit -= event.relative.x * 0.009
            sync_compare()
            return
        if event is InputEventMouseButton and event.pressed:
            if event.button_index in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN]:
                zoom = clampf(zoom * (0.88 if event.button_index == MOUSE_BUTTON_WHEEL_UP else 1.14), 0.6, 1.8)
                sync_compare()
                return
    super._input(event)

func _physics_process(dt):
    if not comparing:
        super._physics_process(dt)
