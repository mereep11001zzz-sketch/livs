extends Node
# Opt-in test instrument. It injects input events only, and never sets poses.
# Frame numbers refer to unmodified viewport samples, not physics ticks.
var app
var folder := ""
var suite := ""
var phase := "boot"
var seq := 0
var pending := {}
var busy := false
var complete := false
var file: FileAccess
var index := Label.new()

func setup(room):
    app = room
    folder = OS.get_environment("LIVS_P1_CAPTURE")
    suite = OS.get_environment("LIVS_P1_SUITE")
    if suite not in ["full","restore","quick"] or not folder.is_absolute_path() or not DirAccess.dir_exists_absolute(folder):
        return
    if FileAccess.file_exists(folder.path_join("run.jsonl")):
        return
    file = FileAccess.open(folder.path_join("run.jsonl"),FileAccess.WRITE)
    if not file:
        return
    Engine.max_fps = 30
    app.panel.add_child(index)
    index.position = Vector2(232,22)
    index.add_theme_font_size_override("font_size",14)
    index.add_theme_color_override("font_color",Color("95c8df"))
    index.add_theme_constant_override("outline_size",5)
    index.add_theme_color_override("font_outline_color",Color("102030"))
    RenderingServer.frame_pre_draw.connect(sample)
    RenderingServer.frame_post_draw.connect(store)

func save_row(row):
    file.store_line(JSON.stringify(row,"",false))
    file.flush()

func sample():
    if complete or (seq>0 and not busy) or seq>=2200:
        return
    var a = app.actions
    var cam = app.compare_cam
    var eye = a.eyes[0]
    var arm = a.world_bone("Arm0")
    var xyz = a.coords
    var inputs = Array(app.events)
    app.events.clear()
    pending = {"event":"draw","n":seq,"phase":phase,"ms":Time.get_ticks_msec(),
        "pid":OS.get_process_id(),"exe":OS.get_executable_path(),"build":app.Build.ID,
        "keys":inputs,"id":app.variant,"shape":xyz.call(app.actor.scale),"view":app.preset,
        "mode":app.comparing,"zoom":app.zoom,"orbit":app.orbit,"size":cam.size,
        "camera":xyz.call(cam.global_position),"axis":xyz.call(cam.global_basis.z),
        "offset":cam.h_offset,"floor":xyz.call(app.player.global_position),
        "light":[app.stage.get_child(-2).light_energy,app.stage.get_child(-1).light_energy],
        "shoe":[a.low("Leg0"),a.low("Leg2")],"samples":[a.soles.Leg0.size(),a.soles.Leg2.size()],
        "walk":a.walking,"stance":a.stance,"body_y":app.actor.global_position.y,
        "lift":a.lift,"arm":xyz.call(arm.basis.y),"eye":eye.scale.y/app.actor.scale.y,
        "blink":a.blink_time,"jaw":a.jaw,"mouth":a.mouth.scale.y/app.actor.scale.y,
        "trial":a.trial,"grip":a.grip,"contact":a.contact(),"save":app.last_action}

func _process(_dt):
    index.text = "REC   %04d"%seq

func store():
    if pending.is_empty():
        return
    var image = get_viewport().get_texture().get_image()
    var path = folder.path_join("%04d.jpg"%seq)
    if image.save_jpg(path,.965)!=OK:
        push_error("Frame write failed")
        complete = true
        return
    save_row(pending)
    pending = {}
    seq += 1

func finish():
    if file:
        save_row({"event":"escape","frames":seq,"ms":Time.get_ticks_msec()})
        file.close()
        file = null
    complete = true

func emit_input(e):
    Input.parse_input_event(e)
    Input.flush_buffered_events()

func key(code,down):
    var e := InputEventKey.new()
    e.keycode = code
    e.pressed = down
    emit_input(e)

func tap(code):
    key(code,true)
    key(code,false)

func drag():
    var press := InputEventMouseButton.new()
    press.button_index = MOUSE_BUTTON_RIGHT
    press.position = Vector2(430,310)
    press.pressed = true
    emit_input(press)
    var move := InputEventMouseMotion.new()
    move.position = Vector2(373,310)
    move.relative = Vector2(-57,0)
    move.button_mask = MOUSE_BUTTON_MASK_RIGHT
    emit_input(move)
    var released := press.duplicate()
    released.pressed = false
    emit_input(released)

func scroll():
    var wheel := InputEventMouseButton.new()
    wheel.button_index = MOUSE_BUTTON_WHEEL_UP
    wheel.position = Vector2(400,310)
    wheel.pressed = true
    emit_input(wheel)
    var released = wheel.duplicate()
    released.pressed = false
    emit_input(released)

func wait_ticks(label, ticks):
    phase = label
    var n := seq
    for i in ticks:
        await get_tree().physics_frame
    while seq-n<2:
        await get_tree().physics_frame

func start():
    if not busy and file and not complete:
        busy = true
        run.call_deferred()

func run():
    await wait_ticks("opening",24)
    if suite=="full":
        if app.variant!=0:
            tap(KEY_TAB)
        for i in 7:
            tap(app.VIEW_KEYS[i])
            await wait_ticks("view-"+str(i),19)
            tap(KEY_TAB)
            await wait_ticks("view-"+str(i),19)
            tap(KEY_TAB)
        tap(KEY_F5)
        await wait_ticks("anchor",18)
        drag()
        await wait_ticks("drag",20)
        scroll()
        await wait_ticks("wheel",18)
        tap(KEY_TAB)
        await wait_ticks("switch",16)
        tap(KEY_SPACE)
        await wait_ticks("reset",16)
        tap(KEY_TAB)
        for v in 2:
            if v==1:
                tap(KEY_TAB)
            tap(KEY_F2)
            tap(KEY_F1)
            key(KEY_W,true)
            await wait_ticks("walk",49)
            key(KEY_W,false)
            await wait_ticks("stop",18)
            tap(KEY_F1)
            tap(KEY_C)
            await wait_ticks("crouch",29)
            tap(KEY_C)
            await wait_ticks("rise",26)
            tap(KEY_R)
            await wait_ticks("raise",31)
            tap(KEY_R)
            await wait_ticks("lower",26)
            tap(KEY_F6)
            await wait_ticks("eyes-open",11)
            tap(KEY_B)
            await wait_ticks("blink",31)
            tap(KEY_J)
            await wait_ticks("jaw-open",25)
            tap(KEY_J)
            await wait_ticks("jaw-close",22)
            tap(KEY_F2)
            tap(KEY_C)
            tap(KEY_R)
            tap(KEY_J)
            await wait_ticks("combined",32)
            tap(KEY_B)
            await wait_ticks("combined-blink",28)
            tap(KEY_C)
            tap(KEY_R)
            tap(KEY_J)
            await wait_ticks("idle",31)
            for t in 3:
                tap(KEY_F9)
                tap(KEY_1+t)
                await wait_ticks("approach",16)
                tap(KEY_G)
                await wait_ticks("grip",53)
                tap(KEY_H)
                await wait_ticks("carry",42)
                tap(KEY_G)
                await wait_ticks("release",49)
                tap(KEY_H)
                await wait_ticks("detached",13)
            tap(KEY_1)
        tap(KEY_F5)
        drag()
        scroll()
        tap(KEY_G)
        await wait_ticks("before-save",46)
        tap(KEY_C)
        tap(KEY_R)
        tap(KEY_J)
        await wait_ticks("save-pose",20)
        tap(KEY_B)
        await wait_ticks("saving",6)
        tap(KEY_F10)
        await wait_ticks("saved",6)
    elif suite=="restore":
        await wait_ticks("restored",28)
        tap(KEY_TAB)
        await wait_ticks("other",19)
        tap(KEY_F11)
        await wait_ticks("reloaded",24)
    else:
        tap(KEY_R)
        await wait_ticks("quick",30)
    complete = true
    FileAccess.open(folder.path_join("finished.txt"),FileAccess.WRITE).store_string(str(seq))
