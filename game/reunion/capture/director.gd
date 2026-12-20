extends RefCounted
## Isolated capture harness. Uses the same controls and world as ordinary play.
## No transform is assigned to a Liv here. The walking clip changes camera only.

const Scenario = preload("res://tests/world/scenario.gd")
var game
var name := ""
var id := ""
var start_at := 0
var last_move: Key = KEY_NONE
var snapshots := []
var frames := []
var keylog := []
var observations := []
var initial := {}
var selected_start := {}
var commands := ""
var counter := 0
var shots := false
var done := false
var matrices := {}
var pose_files := {}
var bone_order := {}
var directions := [KEY_D,KEY_A,KEY_W,KEY_S]


func setup(host, mode: String) -> void:
	game = host
	name = mode
	shots = "--shots" in OS.get_cmdline_user_args()
	id = "F01" if mode.ends_with("F01") else "M01"
	if game.dummy or game.store.directory == game.store.NORMAL:
		_fail("Real models and an isolated slot are required")
		return
	if mode == "ui-reload":
		if not game.store.was_loaded:
			_fail("Missing save for restore capture")
			return
		id = game.world.active
	elif game.store.was_loaded:
		_fail("Capture needs a fresh slot")
		return
	initial = game.world.snapshot()
	for who in game.actors:
		var actor = game.actors[who]
		if not actor.ready_to_play:
			_fail("Missing actor")
			return
		var rig: Skeleton3D = actor.rig
		var bind := {}
		for label in ["Hips","Thigh.L","Shin.L","Foot.L","Toe.L","Thigh.R","Shin.R","Foot.R","Toe.R"]:
			var i := rig.find_bone(label)
			bind[label] = [i,rig.get_bone_global_rest(i).affine_inverse()]
		matrices[who] = bind
		if "--poses" in OS.get_cmdline_user_args():
			var path: String = game.store.directory.path_join(name+"-"+who+".f32")
			var stream := FileAccess.open(path, FileAccess.WRITE)
			if not stream:
				_fail("Could not open isolated pose recording")
				return
			pose_files[who] = stream
			bone_order[who] = []
			for index in rig.get_bone_count():
				bone_order[who].append(String(rig.get_bone_name(index)))
	if mode.begins_with("walk-") or mode.begins_with("portrait-"):
		game.select_liv(id)
		game.hud.visible = false
	elif mode.begins_with("ui-meet-"):
		start_at = 84
	elif not mode in ["ui-pair","ui-reload"]:
		_fail("Unknown recording")


func _fail(message: String) -> void:
	push_error(message)
	done = true
	game.get_tree().quit(4)


func _key(code: Key, pressed := true) -> void:
	var k := InputEventKey.new()
	k.keycode = code
	k.physical_keycode = code
	k.pressed = pressed
	Input.parse_input_event(k)
	Input.flush_buffered_events()
	keylog.append([counter,game.world.tick,OS.get_keycode_string(code),pressed])


func _tap(code: Key) -> void:
	_key(code)
	_key(code,false)


func _move(code: Key) -> void:
	if last_move == code:
		return
	if last_move != KEY_NONE:
		_key(last_move,false)
	if code != KEY_NONE:
		_key(code)
	last_move = code


func before_step(tick: int) -> void:
	if done:
		return
	counter = tick
	if name.begins_with("walk-"):
		match tick:
			42: _move(KEY_W)
			406: _move(KEY_D)
			514: _move(KEY_NONE)
			612: _finish()
	elif name.begins_with("portrait-"):
		if tick == 208:
			_finish()
	elif name.begins_with("ui-meet-"):
		if tick == start_at:
			_tap(KEY_1 if id == "M01" else KEY_2)
			selected_start = game.world.snapshot()
		if tick < start_at:
			return
		var w: int = game.world.tick
		if w >= Scenario.TOTAL:
			_finish()
			return
		var cmd := Scenario.move_at(w,id)
		var index := [Vector2.RIGHT,Vector2.LEFT,Vector2.UP,Vector2.DOWN].find(cmd)
		_move(KEY_NONE if index < 0 else directions[index])
		if w in [608,1150,2072]:
			_tap(KEY_H)
		if w == 2120:
			_tap(KEY_F10)
	elif name == "ui-reload":
		match tick:
			37: _tap(KEY_H)
			157: _tap(KEY_ENTER)
			265: _tap(KEY_H)
			320: _finish()
	elif name == "ui-pair":
		match tick:
			67: _tap(KEY_1)
			95: _move(KEY_W)
			187: _move(KEY_D)
			229: _move(KEY_NONE)
			250: _key(KEY_Q)
			313: _key(KEY_Q,false)
			345: _tap(KEY_SPACE)
			396: _tap(KEY_TAB)
			427: _move(KEY_W)
			521: _move(KEY_A)
			555: _move(KEY_NONE)
			604: _key(KEY_E)
			661: _key(KEY_E,false)
			701: _tap(KEY_SPACE)
			742: _tap(KEY_TAB)
			782: _tap(KEY_2)
			818: _tap(KEY_F10)
			861: _finish()


func _walking_view(tick: int) -> void:
	var p: Vector3 = game.bodies[id].position
	var trunk := 0.93 if id == "M01" else 0.86
	if tick < 184:
		game.set_view(p+Vector3(-1.49,1.24,-3.39),p+Vector3(0,trunk,0),34.2)
	elif tick < 382:
		game.set_view(p+Vector3(-1.47,0.45,0),p+Vector3(0,0.41,0.03),42.0)
	else:
		game.set_view(p+Vector3(-1.49,1.13,-2.45),p+Vector3(0.02,trunk,0),44.0)


func _portrait(tick: int) -> void:
	var p: Vector3 = game.bodies[id].position
	var yaw: float = game.actors[id].rotation.y
	var angle := 0.0 if tick < 64 else (deg_to_rad(42.0) if tick < 116 else (PI * 0.5 if tick < 172 else PI))
	var y := 1.669 if id == "M01" else 1.531
	var aim := p+Vector3(0,y,0)
	var offset := Vector3(sin(angle+yaw),.025,cos(angle+yaw))
	game.set_view(aim+offset*1.13,aim,26.3)


func _pose(who: String) -> Dictionary:
	var actor = game.actors[who]
	var m = actor.motion
	var a := {"id":who,"at": _vec(actor.global_position), "yaw":actor.rotation.y,
		"phase":m.phase, "swing":m.swing, "state":m.state, "stride":m.stride_m,
		"drive":m.drive, "distance":m.distance_m, "steps":m.half_steps, "bones":{}}
	for l in m.legs:
		a[l.side] = {"support":l.planted, "roll":l.pitch,"knee":l.knee_angle,
			"pivot_limit":l.constrained, "target":_vec(l.target), "air":l.lift}
	var sk: Skeleton3D = actor.rig
	for joint in matrices[who]:
		var pair: Array = matrices[who][joint]
		var x: Transform3D = sk.global_transform * sk.get_bone_global_pose(pair[0]) * pair[1]
		a.bones[joint] = [_vec(x.basis.x),_vec(x.basis.y),_vec(x.basis.z),_vec(x.origin)]
	return a


func _vec(p: Vector3) -> Array:
	return [p.x,p.y,p.z]


# One row-major 3x4 world transform per bone per physics tick.
# This optional stream allows a numerical comparison to the independent
# triangle audit, without depending on what the camera can see.
func _write_poses() -> void:
	for who in pose_files:
		var rig: Skeleton3D = game.actors[who].rig
		var palette := PackedFloat32Array()
		var parent := rig.global_transform
		for i in rig.get_bone_count():
			var x := parent * rig.get_bone_global_pose(i)
			var b := x.basis
			var p := x.origin
			palette.append_array(PackedFloat32Array([b.x.x,b.y.x,b.z.x,p.x,
				b.x.y,b.y.y,b.z.y,p.y, b.x.z,b.y.z,b.z.z,p.z]))
		pose_files[who].store_buffer(palette.to_byte_array())


func after_step(tick: int) -> void:
	if done:
		return
	if not pose_files.is_empty():
		_write_poses()
	var snapshot := false
	if name.begins_with("walk-"):
		_walking_view(tick)
		frames.append(_pose(id))
		snapshot = tick in [20,46,57,73,95,111,143,179,195,220,226,232,238,244,250,256,264,300,370,388,410,424,480,517,530,548,570,601]
	elif name.begins_with("portrait-"):
		_portrait(tick)
		snapshot = tick in [22,82,102,105,123,155,191]
	elif name.begins_with("ui-meet-"):
		if tick >= start_at:
			commands += Scenario.token(game.last_command)
			while observations.size() < game.world.events.size():
				var event: Dictionary = game.world.events[observations.size()]
				observations.append({"event":event,"frame":tick,"sight":game.visibility_of(game.world.peer())})
		snapshot = tick-start_at in [-57,50,170,410,553,657,840,1080,1200,1510,1880,2011,2092,2166]
	elif name == "ui-reload":
		snapshot = tick in [19,87,181,287]
	elif name == "ui-pair":
		snapshot = tick in [35,84,150,210,290,330,413,466,541,650,697,765,837]
		frames.append(_pose(game.world.active))
	if snapshot:
		snapshots.append({"frame":tick,"world":game.world.snapshot(),"camera":game.orbit.snapshot(),
			"history":game.hud.history,"position":_vec(game.camera.global_position)})
		if shots and DisplayServer.get_name() != "headless":
			_photo(tick)


func _photo(tick: int) -> void:
	await RenderingServer.frame_post_draw
	var err: int = game.get_viewport().get_texture().get_image().save_png(
		game.store.directory.path_join("%s-%04d.png" % [name,tick]))
	if err != OK:
		_fail("Could not save an evidence frame")


func _finish() -> void:
	done = true
	var data := {"build":game.Build.ID,"mode":name,"initial":initial,"frames":frames,
		"snapshots":snapshots,"keys":keylog,"final":game.world.snapshot(),
		"metrics":game.metrics.report(),"characters":{}}
	if name.begins_with("ui-meet-"):
		data["selected_start"] = selected_start
		data["commands"] = commands
		data["observations"] = observations
	for who in game.actors:
		data.characters[who] = {"contacts":game.footsteps[who].strikes,
			"played":game.footsteps[who].played,"distance":game.actors[who].motion.distance_m}
	if not pose_files.is_empty():
		data["poses"] = {"ticks":counter, "bones":bone_order,"layout":"float32 LE, tick / bone / row / col, world 3x4"}
		for who in pose_files:
			pose_files[who].close()
	var f := FileAccess.open(game.store.directory.path_join(name+".json"),FileAccess.WRITE)
	if not f:
		_fail("Could not save motion log")
		return
	f.store_string(JSON.stringify(data,"",true,true))
	f.close()
	print("LIVS_CAPTURE ",name," ",game.Build.ID," final tick=",game.world.tick,
		" events=",game.world.events.size()," frames=",frames.size())
	_tap(KEY_ESCAPE)
