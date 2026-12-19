extends SceneTree
var failed := false
func require(value: bool, description: String):
    if not value:
        push_error(description)
        failed = true

func _initialize():
    run.call_deferred()

func run():
    var scene = load("res://room.tscn").instantiate()
    root.add_child(scene)
    await process_frame
    require(scene.comparing, "starts in compare mode")
    var args := OS.get_cmdline_user_args()
    var restart_file := "user://p1-restart-probe.json"
    if "--write-probe" in args:
        scene.set_variant(1)
        scene.set_preset(4)
        require(scene.save_state(restart_file), "restart write failed")
        if not failed:
            print("P1_RESTART_PROBE_WRITTEN")
        quit(1 if failed else 0)
        return
    if "--read-probe" in args:
        require(scene.load_state(restart_file), "restart read failed")
        require(scene.variant == 1 and scene.preset == 4 and scene.comparing, "restart state mismatch")
        DirAccess.remove_absolute(ProjectSettings.globalize_path(restart_file))
        if not failed:
            print("P1_RESTART_PROBE_PASS")
        quit(1 if failed else 0)
        return
    scene.set_variant(0)
    for i in scene.NAMES.size():
        scene.set_preset(i)
        var snapshot: Transform3D = scene.compare_cam.global_transform
        var framing: float = scene.compare_cam.size
        var a: Vector3 = scene.actor.scale
        scene.set_variant(1)
        require(scene.actor.scale != a, "fixtures must differ")
        require(scene.compare_cam.global_transform.is_equal_approx(snapshot), "camera changed on switch")
        require(is_equal_approx(scene.compare_cam.size,framing), "framing changed on switch")
        scene.set_variant(0)
        require(scene.compare_cam.global_transform.is_equal_approx(snapshot), "camera changed on return")
    var key := InputEventKey.new()
    key.keycode = KEY_TAB
    key.pressed = true
    Input.parse_input_event(key)
    Input.flush_buffered_events()
    await process_frame
    require(scene.variant == 1, "Tab did not change fixture")
    scene.set_preset(3)
    scene.orbit = 0.45
    scene.zoom = 0.75
    scene.sync_compare()
    scene.set_preset(3)
    require(scene.orbit == 0.0 and scene.zoom == 1.0, "reset must return to preset")
    scene.set_variant(1)
    var p := "user://p1-comparison-test.json"
    require(scene.save_state(p), "test save failed")
    scene.set_variant(0)
    scene.set_preset(0)
    scene.set_mode(false)
    require(scene.load_state(p), "test load failed")
    require(scene.variant == 1 and scene.preset == 3 and scene.comparing, "wrong reload state")
    var f := FileAccess.open(p, FileAccess.WRITE)
    f.store_string('{"schema":1,"variant":7,"preset":3}')
    f.close()
    require(not scene.load_state(p) and scene.variant == 1, "bad data replaced valid controls")
    DirAccess.remove_absolute(ProjectSettings.globalize_path(p))
    if not failed:
        print("P1_COMPARE_SMOKE_PASS 6 views, A/B, reset, test-save roundtrip, invalid-save rejection")
    quit(1 if failed else 0)
