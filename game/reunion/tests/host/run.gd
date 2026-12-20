extends RefCounted
## Invoked by -- --test=trace-M01 --slot=<new-id>. All QA writes remain
## in the named slot. Both the editor and the exported player run this script.

const Scenario = preload("res://tests/world/scenario.gd")

var game
var mode := ""
var start_id := ""
var samples := []
var errors := []
var _done := false
var initial := {}
var commands := ""
var screenshots := false
var tape := false
var events := []
var checkpoint := {}
var resumed := false
var exit_moving := false
var contact := {"checks":0, "off_floor":0,"max_abs_m":0.0,"peak_tick":0}


func setup(host, test: String) -> void:
	game = host
	mode = test
	screenshots = "--shots" in OS.get_cmdline_user_args() and DisplayServer.get_name() != "headless"
	tape = mode.get_slice("-",0) in ["trace", "pause", "resume"]
	if tape:
		start_id = mode.get_slice("-",1)
		if start_id not in ["M01", "F01"]:
			_fail("unknown Liv ID")
			_finish()
			return
		if mode.begins_with("resume-"):
			_resume()
			return
		if game.store.was_loaded or not game.store.error.is_empty():
			_fail("trace needs a fresh slot")
			_finish()
			return
		game.select_liv(start_id)
		initial = game.world.snapshot()
	elif mode in ["exit-M01", "exit-F01"]:
		if game.dummy or game.store.was_loaded or DisplayServer.get_name() == "headless":
			_fail("Title button and live exit need a fresh rendered session with the real actors")
			_finish()
			return
		start_id = mode.get_slice("-",1)
		exit_moving = true
	elif mode == "restore":
		if not game.store.was_loaded:
			_fail("save did not load")
		_dump("restore", {"start_id": game.world.active, "world": game.world.snapshot(),
			"restored": game.store.was_loaded, "recovered": game.store.recovered})
		_finish()
	elif mode == "controls" and game.store.was_loaded:
		_fail("controls needs a fresh slot")
		_finish()
	elif mode not in ["controls", "views", "camera"]:
		_fail("unknown test " + mode)
		_finish()


func before_step(tick: int) -> void:
	if _done:
		return
	if tape:
		var direction := Scenario.move_at(game.world.tick, start_id)
		game.drive(direction)
	elif exit_moving:
		if tick == 10:
			var click := InputEventMouseButton.new()
			click.position = Vector2(393 if start_id == "M01" else 887,615)
			click.button_index = MOUSE_BUTTON_LEFT
			click.pressed = true
			Input.parse_input_event(click)
			Input.flush_buffered_events()
			click = click.duplicate()
			click.pressed = false
			Input.parse_input_event(click)
			Input.flush_buffered_events()
		elif tick == 25:
			_key(KEY_W)
	elif mode == "controls":
		_input(tick)
	elif mode == "views":
		_views(tick)


func after_step(tick: int) -> void:
	if _done:
		return
	if tape:
		_sample()
	elif exit_moving:
		if tick == 23 and (not game.started or game.world.active != start_id):
			_fail("Mouse selection did not reach the requested Liv")
			_finish()
		elif game.footsteps[start_id].played > 0:
			var world: Dictionary = game.world.snapshot()
			if not world.livs[start_id].moving:
				_fail("Unexpected stop before live exit")
				_finish()
				return
			_dump("exit", {"start_id":start_id, "world":world, "errors":errors})
			_tap(KEY_ESCAPE)
			if not game._closing:
				_fail("Esc did not begin a clean exit")
				_finish()
				return
			_done = true
			print("LIVS_QA ", mode, " PASS at first strike ",world.tick)
		elif tick > 120:
			_fail("No footfall during live exit test")
			_finish()
	elif mode == "camera" and tick == 3:
		_camera_sweep()
	elif mode == "controls":
		_check_inputs(tick)


func _resume() -> void:
	var file := FileAccess.open(game.store.directory.path_join("pause.json"), FileAccess.READ)
	if not file or not game.store.was_loaded or game.store.recovered:
		_fail("absent checkpoint or unclean restore")
		_finish()
		return
	var data = JSON.parse_string(file.get_as_text())
	var readback = preload("res://core/world.gd").new()
	if (not data is Dictionary or not readback.restore(data.get("world"))
			or readback.snapshot() != game.world.snapshot()
			or game.world.tick != 840 or game.world.active != start_id
			or data.get("build") != game.Build.ID or data.get("dummy") != game.dummy):
		_fail("checkpoint differs from restored primary")
		_finish()
		return
	initial = data.initial
	samples = data.samples
	commands = data.commands
	events = data.events
	contact = data.contact
	checkpoint = game.world.snapshot()
	resumed = true
	game.select_liv(start_id)


func _sample() -> void:
	commands += Scenario.token(game.last_command)
	var world = game.world
	for id in ["M01","F01"]:
		var body: CharacterBody3D = game.bodies[id]
		var err := absf(body.position.y)
		contact.checks += 1
		if err > contact.max_abs_m:
			contact.max_abs_m = err
			contact.peak_tick = world.tick
		if not body.is_on_floor() or err > Scenario.FLOOR_TOL:
			contact.off_floor += 1
			if contact.off_floor <= 4:
				_fail("lost floor at tick %s for %s" % [world.tick,id])
	for index in range(events.size(), world.events.size()):
		var e: Dictionary = world.events[index]
		var view: Dictionary = game.visibility_of(world.peer())
		if e.kind in ["depart","arrive"] and not view.hidden:
			_fail("counterpart visible when " + e.kind)
		events.append({"event": e, "sight": view, "world": world.snapshot()})
	if screenshots and world.tick in [2, 80, 362, 506, 780, 983, 1389, 1682, 2050, 2127, 2184]:
		if world.tick == 2184:
			game.hud.toggle_history()
		_shot("step-%04d" % world.tick)
	if world.tick in Scenario.SAMPLES:
		var floors := {}
		for id in ["M01", "F01"]:
			floors[id] = game.bodies[id].position.y
			if not game.bodies[id].is_on_floor() or absf(floors[id]) > Scenario.FLOOR_TOL:
				_fail("lost contact at tick %s for %s" % [world.tick, id])
		var sight: Dictionary = game.visibility_of(world.peer())
		if world.tick in [840, 1080] and not sight.hidden:
			_fail("unobstructed at tick %s" % world.tick)
		samples.append({"world": world.snapshot(), "floor": floors, "hidden": sight.hidden,
			"sight": sight})
	var pause_here: bool = mode.begins_with("pause-") and world.tick == 840
	if world.tick == Scenario.TOTAL or pause_here:
		if not game.save_now():
			_fail("save failed")
		_dump("pause" if pause_here else "trace", {"start_id": start_id,
			"world": world.snapshot(), "samples": samples,
			"events": events, "resumed": resumed, "checkpoint": checkpoint,
			"initial": initial, "commands": commands, "contact": contact,
			"metrics": game.metrics.report(), "errors": errors})
		_finish()


func _camera_sweep() -> void:
	const PROBES = [
		Vector3(-1.1,0,2.5), Vector3(1.1,0,2.5), Vector3(0,0,-6), Vector3(8,0,-6),
		Vector3(-1.1,0,7.5), Vector3(1.1,0,7.5), Vector3(14.36,0,-3.64),
		Vector3(2.36,0,10.36), Vector3(2.36,0,-3.65), Vector3(-2.36,0,-8.36),
		Vector3(-2.36,0,10.36), Vector3(14.36,0,-8.36), Vector3(2.7,0,-3.64)]
	var count := 0
	for at in PROBES:
		for i in 36:
			game.orbit.yaw = i * TAU / 36
			game.orbit.frame(at, true)
			var eye: Vector3 = game.camera.global_position
			var wall := eye.x > 2.7 and eye.z > -3.3
			var exterior := eye.x < -3.11 or eye.x > 15.08 or eye.z < -9.12 or eye.z > 11.12
			if wall or exterior:
				_fail("camera obstruction from %s, yaw %d" % [at, i * 10])
			for height in [0.0, 0.95, 1.95]:
				if not game.camera.is_position_in_frustum(at + Vector3.UP * height):
					_fail("cropped %.2f m from %s, yaw %d" % [height,at,i * 10])
			count += 1
	_dump("camera", {"poses": count, "heights_m": [0.0,0.95,1.95], "errors": errors})
	_finish()


func _key(key: Key, pressed := true) -> void:
	var event := InputEventKey.new()
	event.keycode = key
	event.physical_keycode = key
	event.pressed = pressed
	Input.parse_input_event(event)
	Input.flush_buffered_events()


func _tap(key: Key) -> void:
	_key(key)
	_key(key, false)


func _button(button: MouseButton, pressed: bool) -> void:
	var event := InputEventMouseButton.new()
	event.button_index = button
	event.pressed = pressed
	Input.parse_input_event(event)
	Input.flush_buffered_events()


func _drag_view() -> void:
	_button(MOUSE_BUTTON_RIGHT, true)
	var motion := InputEventMouseMotion.new()
	motion.button_mask = MOUSE_BUTTON_MASK_RIGHT
	motion.relative = Vector2(86, 25)
	Input.parse_input_event(motion)
	Input.flush_buffered_events()
	_button(MOUSE_BUTTON_RIGHT, false)
	_button(MOUSE_BUTTON_WHEEL_UP, true)
	_button(MOUSE_BUTTON_WHEEL_UP, false)


func _input(tick: int) -> void:
	match tick:
		1, 3: _tap(KEY_H)
		5: _tap(KEY_1)
		10: _key(KEY_W)
		80: _key(KEY_W, false)
		95: _key(KEY_A)
		200: _key(KEY_A, false)
		240: _tap(KEY_TAB)
		260: _key(KEY_W)
		320: _key(KEY_W, false)
		330: _key(KEY_D)
		425: _key(KEY_D, false)
		440: _key(KEY_Q)
		470: _key(KEY_Q, false)
		480: _tap(KEY_H)
		490: _tap(KEY_SPACE)
		500: _tap(KEY_H)
		502: _drag_view()
		508: _tap(KEY_SPACE)
		515: _tap(KEY_1)
		525: _tap(KEY_2)
		531: _tap(KEY_M)
		535: _tap(KEY_F10)
		551: _tap(KEY_ESCAPE)


func _check_inputs(tick: int) -> void:
	var w = game.world
	if tick in [2, 8, 85, 196, 236, 250, 325, 420, 478, 486, 496, 506, 510, 520, 530, 540]:
		samples.append({"tick": tick, "world": w.snapshot(), "yaw": game.orbit.yaw,
			"history": game.hud.history, "started": game.started, "camera": game.orbit.snapshot()})
		var passed := true
		match tick:
			2: passed = not game.started and game.hud.history and w.tick == 0
			8: passed = game.started and w.active == "M01"
			85: passed = w.position("M01").y < 1.0
			196: passed = w.position("M01").x > -2.39 and w.livs.M01.blocked and w.heading("M01") < -1.56
			236: passed = not w.livs.M01.moving
			250: passed = w.active == "F01"
			325: passed = w.position("F01").y < 1.2
			420: passed = w.position("F01").x < 2.39 and w.livs.F01.blocked and w.heading("F01") > 1.56
			478: passed = game.orbit.yaw > 0.5
			486: passed = game.hud.history
			496: passed = absf(game.orbit.yaw) < 0.001
			506: passed = game.orbit.yaw < -0.30 and game.orbit.pitch > 0.23 and game.orbit.distance < 4.0
			510: passed = not game.hud.history
			520: passed = w.active == "M01"
			530: passed = w.active == "F01"
			540: passed = not game.sound and FileAccess.file_exists(game.store.directory.path_join("progress.json"))
		if not passed:
			_fail("input assertion at " + str(tick))
		if tick == 540:
			_dump("controls", {"samples": samples, "errors": errors, "metrics": game.metrics.report()})
			if not errors.is_empty():
				_finish()
	elif tick == 560:
		_fail("Esc exit failed")
		_finish()


func _views(tick: int) -> void:
	if tick == 5:
		_shot("title")
	elif tick == 12:
		_tap(KEY_1)
	elif tick == 22:
		_shot("play")
	elif tick == 36:
		_tap(KEY_H)
	elif tick == 48:
		_shot("history")
	elif tick == 60:
		_finish()


func _shot(label: String) -> void:
	await RenderingServer.frame_post_draw
	var img: Image = game.get_viewport().get_texture().get_image()
	if img.save_png(game.store.directory.path_join(label + ".png")) != OK:
		_fail("screenshot " + label)


func _dump(label: String, payload: Dictionary) -> void:
	payload["build"] = game.Build.ID
	payload["sound"] = game.sound
	payload["camera"] = game.orbit.snapshot()
	payload["footsteps"] = {}
	for id in ["M01","F01"]:
		payload.footsteps[id] = {"contacts": game.footsteps[id].strikes, "played": game.footsteps[id].played}
	payload["dummy"] = game.dummy
	var file := FileAccess.open(game.store.directory.path_join(label + ".json"), FileAccess.WRITE)
	if not file:
		_fail("write " + label)
		return
	file.store_string(JSON.stringify(payload, "", true, true))
	file.close()


func _fail(message: String) -> void:
	errors.append(message)
	printerr("LIVS_QA_FAILURE ", message)


func _finish() -> void:
	print("LIVS_QA ", mode, " ", "PASS" if errors.is_empty() else "FAIL", " ", game.store.directory)
	_done = true
	game.finish_run(0 if errors.is_empty() else 1)
