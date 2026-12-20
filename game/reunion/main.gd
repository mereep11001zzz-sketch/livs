extends Node3D
## Godot owns input, collision, presentation and storage. The domain object
## advances only once both bodies have returned their actual contact results.

const Build = preload("res://build.gd")
const World = preload("res://core/world.gd")
const Store = preload("res://host/store.gd")
const Walker = preload("res://host/walker.gd")
const Orbit = preload("res://host/orbit.gd")
const Hud = preload("res://host/hud.gd")
const Road = preload("res://lane/road.gd")
const Metrics = preload("res://host/metrics.gd")
const Footsteps = preload("res://host/footsteps.gd")
const ACTOR = "res://actors/liv.gd"
const DIRECTOR = "res://capture/director.gd"

var world := World.new()
var store := Store.new()
var bodies := {}
var actors := {}
var camera := Camera3D.new()
var road := Road.new()
var orbit := Orbit.new()
var hud := Hud.new()
var metrics := Metrics.new()
var sound := true
var footsteps := {}
var started := false
var dummy := false
var startup_time := 0
var step_number := 0
var last_command := Vector2.ZERO

var _options := {}
var _driver
var _manual_drive := false
var _input_motion := Vector2.ZERO
var _changed := true
var _closing := false
var _exit_without_save := false
var _drag := false
var _last_save := -1
var _saved_liv := ""


func _ready() -> void:
	get_tree().auto_accept_quit = false
	_init_options()
	DisplayServer.window_set_title("LIVS   /   " + Build.ID)
	if not store.initialize(_options.get("slot", "")):
		_abort(store.error)
		return
	var test: String = _options.get("test", "")
	var mode: String = _options.get("director", "")
	if (not test.is_empty() or not mode.is_empty() or _options.has("dummy")) and store.directory == Store.NORMAL:
		_abort("QA, proxy and capture modes require a separate --slot")
		return
	store.load_into(world)
	sound = store.sound
	add_child(road)
	camera.near = 0.045
	camera.far = 128
	add_child(camera)
	camera.make_current()
	orbit.bind(camera, store.camera)

	dummy = _options.has("dummy")
	var actor_script
	if dummy:
		actor_script = preload("res://host/proxy.gd")
	elif ResourceLoader.exists(ACTOR):
		actor_script = load(ACTOR)
	if not actor_script:
		_abort("Character data absent. Use --dummy only for development checks.")
		return
	for id in World.IDS:
		var body := Walker.new()
		add_child(body)
		body.setup(id, world.position(id), world.heading(id), actor_script)
		bodies[id] = body
		actors[id] = body.visual
		var audio := Footsteps.new()
		body.add_child(audio)
		audio.setup(body.visual, id, sound)
		footsteps[id] = audio

	add_child(hud)
	hud.setup(self)
	if not store.error.is_empty():
		hud.toast(store.error, 600)
	elif store.recovered:
		hud.toast("直前のバックアップから復元しました", 360)
	if store.was_loaded:
		_follow(true)
	else:
		orbit.title()
	metrics.bind(get_viewport())
	print("LIVS_START ", Build.ID, " slot=", store.directory,
		" restored=", store.was_loaded, " world_tick=", world.tick, " dummy=", dummy)
	if not test.is_empty():
		_driver = preload("res://tests/host/run.gd").new()
		_driver.setup(self, test)
	elif not mode.is_empty():
		if not ResourceLoader.exists(DIRECTOR):
			_abort("No capture director in this build")
			return
		_driver = load(DIRECTOR).new()
		started = not mode.begins_with("ui-")
		_driver.setup(self, mode)
	startup_time = Time.get_ticks_msec()


func _init_options() -> void:
	for arg in OS.get_cmdline_user_args():
		if not arg.begins_with("--"):
			continue
		var parts := arg.trim_prefix("--").split("=", true, 1)
		_options[parts[0]] = parts[1] if parts.size() > 1 else ""


func _abort(message: String) -> void:
	_closing = true
	push_error(message)
	get_tree().quit(2)


func select_liv(id: String) -> void:
	if not world.select(id):
		return
	_changed = true
	started = true
	hud.select_liv(id)


func drive(direction: Vector2) -> void:
	_manual_drive = true
	_input_motion = direction


func set_view(eye: Vector3, aim: Vector3, fov: float) -> void:
	camera.global_position = eye
	camera.look_at(aim, Vector3.UP)
	camera.fov = fov


func set_footsteps(audible: bool) -> void:
	sound = audible
	for id in World.IDS:
		footsteps[id].set_enabled(sound)


func save_now() -> bool:
	if not started:
		return false
	if not store.save(world, orbit.snapshot(), sound):
		hud.toast(store.error, 360)
		return false
	_last_save = world.tick
	_saved_liv = world.active
	hud.toast("保存しました   ·   " + hud.clock_text(world.tick))
	print("LIVS_SAVED ", world.tick, " active=", world.active, " events=", world.events.size())
	return true


func exit_game() -> void:
	if _closing:
		return
	var changed := _last_save != world.tick or world.active != _saved_liv or orbit.snapshot() != store.camera or sound != store.sound
	if not _exit_without_save and started and changed and not save_now():
		hud.toast(store.error + "   Esc をもう一度押すと保存せず終了", 600)
		_exit_without_save = true
		return
	print("LIVS_EXIT ", Build.ID, " tick=", world.tick, " events=", world.events.size())
	finish_run(0)


func finish_run(code: int) -> void:
	_closing = true
	var pending := false
	for player in footsteps.values():
		if player.release_audio():
			pending = true
	if pending:
		# Only the audio mixer is draining. The world and its save stay frozen.
		# Real time is needed here because QA can run faster than the audio device.
		var deadline := Time.get_ticks_msec() + 140
		while Time.get_ticks_msec() < deadline:
			await get_tree().process_frame
	get_tree().quit(code)


func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_CLOSE_REQUEST:
		exit_game()
	elif what == NOTIFICATION_APPLICATION_FOCUS_OUT:
		_drag = false


func _input(event: InputEvent) -> void:
	if not is_node_ready() or _closing:
		return
	if event is InputEventMouseMotion:
		if _drag and started:
			orbit.rotate(Vector2(-event.relative.x, event.relative.y) * 0.005)
		return
	if event is InputEventMouseButton:
		if event.button_index == MOUSE_BUTTON_RIGHT:
			_drag = event.pressed
		elif event.button_index == MOUSE_BUTTON_LEFT and event.pressed:
			hud.click(event.position)
		elif event.button_index in [MOUSE_BUTTON_WHEEL_DOWN, MOUSE_BUTTON_WHEEL_UP] and event.pressed:
			var outwards: bool = event.button_index == MOUSE_BUTTON_WHEEL_DOWN
			if hud.history:
				hud.page(-1 if outwards else 1)
			elif started:
				orbit.zoom(1.10 if outwards else 0.91)
		return
	if not event is InputEventKey or not event.pressed or event.echo:
		return
	var key: Key = event.keycode if event.keycode else event.physical_keycode
	if key != KEY_ESCAPE:
		_exit_without_save = false
	match key:
		KEY_ESCAPE:
			exit_game()
		KEY_1, KEY_KP_1:
			select_liv("M01")
		KEY_2, KEY_KP_2:
			select_liv("F01")
		KEY_ENTER, KEY_KP_ENTER:
			if not started:
				select_liv(world.active)
		KEY_TAB:
			if started:
				select_liv(world.peer())
		KEY_H:
			hud.toggle_history()
		KEY_M:
			set_footsteps(not sound)
			hud.toast("足音をオンにしました" if sound else "足音を消しました", 100)
		KEY_PAGEUP, KEY_PAGEDOWN:
			if hud.history:
				hud.page(1 if key == KEY_PAGEUP else -1)
		KEY_SPACE:
			orbit.reset()
		KEY_F10:
			save_now()


func _keys(positive: Key, negative: Key) -> float:
	return float(Input.is_physical_key_pressed(positive)) - float(Input.is_physical_key_pressed(negative))


func _read_direction(delta: float) -> Vector2:
	var turn := _keys(KEY_Q, KEY_E)
	if not is_zero_approx(turn):
		orbit.rotate(Vector2(turn * delta * 1.85, 0.0))
	var movement := Vector2(
		_keys(KEY_D, KEY_A) + _keys(KEY_RIGHT, KEY_LEFT),
		_keys(KEY_S, KEY_W) + _keys(KEY_DOWN, KEY_UP))
	return orbit.world_input(movement)


func _physics_process(delta: float) -> void:
	if _closing:
		return
	if _driver:
		_driver.before_step(step_number)
	if _closing:
		return
	if started:
		_advance(delta, _input_motion if _manual_drive else _read_direction(delta))
		_follow(_changed)
		_changed = false
	elif store.was_loaded and step_number < 2:
		_follow(true)
	_manual_drive = false
	if _driver:
		_driver.after_step(step_number)
	for id in World.IDS:
		bodies[id].adjust_fill(camera, road.sun_direction)
	hud.update_state()
	step_number += 1


func _follow(change: bool) -> void:
	var waiting := Vector3.INF
	if world.livs[world.peer()].plan == "arrived":
		waiting = bodies[world.peer()].position
	orbit.frame(bodies[world.active].position, change, waiting)


func _advance(delta: float, direction: Vector2) -> void:
	last_command = direction
	var start := Time.get_ticks_usec()
	var intent := world.begin_step(direction)
	var pre_contact := Time.get_ticks_usec()
	if intent.is_empty():
		_abort(world.error)
		return
	var positions := {}
	var blocked := {}
	var grounded := {}
	for id in World.IDS:
		var body: CharacterBody3D = bodies[id]
		positions[id] = body.move_step(intent[id], delta)
		blocked[id] = body.blocked
		grounded[id] = body.is_on_floor()
	var post_contact := Time.get_ticks_usec()
	var event_count := world.events.size()
	if not world.end_step(positions, blocked, grounded):
		_abort(world.error)
		return
	var end := Time.get_ticks_usec()
	for id in World.IDS:
		bodies[id].pose(delta, world.heading(id), world.livs[id].moving)
	metrics.step(pre_contact - start + end - post_contact,
		post_contact - pre_contact, Time.get_ticks_usec() - end)
	for index in range(event_count, world.events.size()):
		hud.announce(world.events[index])


func _process(_delta: float) -> void:
	if started and not _closing:
		metrics.frame()


## Distinguish an off-camera Liv, an obstructed eye line and visible bodies.
func visibility_of(id: String) -> Dictionary:
	var at: Vector3 = bodies[id].position
	var eye: Vector3 = bodies[world.active].position + 1.48 * Vector3.UP
	var space := get_world_3d().direct_space_state
	var wall := true
	var visible := false
	for height in [0.15, 1.1, 1.75]:
		var sample: Vector3 = at + height * Vector3.UP
		if space.intersect_ray(PhysicsRayQueryParameters3D.create(
				eye, sample, Orbit.OCCLUDERS)).is_empty():
			wall = false
		if camera.is_position_in_frustum(sample) and space.intersect_ray(
				PhysicsRayQueryParameters3D.create(camera.global_position,
					sample, Orbit.OCCLUDERS)).is_empty():
			visible = true
	return {"wall": wall, "visible": visible, "hidden": wall and not visible}
