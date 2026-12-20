extends SceneTree
## Extract the actual solver's *local* deformation for editable Blender clips.
## The walk is in place in the DCC. The game uses collision-resolved movement.

const Stride = preload("res://motion/stride.gd")
const SPEED := 1.4
const FORWARD := Vector3.BACK
const LABELS := ["Hips", "Spine", "Chest", "Neck", "Head", "UpperArm.L", "UpperArm.R",
	"Forearm.L","Forearm.R","Hand.L","Hand.R","Thigh.L","Shin.L","Foot.L","Toe.L",
	"Thigh.R","Shin.R","Foot.R","Toe.R"]
var actor: Node3D
var rig: Skeleton3D
var motion
var indices := {}
var inverse := {}


func _initialize() -> void:
	call_deferred("_run")


func _run() -> void:
	var opt := OS.get_cmdline_user_args()
	if opt.size() != 1 or not opt[0].is_absolute_path():
		printerr("Supply a separate absolute output directory after --")
		quit(2)
		return
	if DirAccess.make_dir_recursive_absolute(opt[0]) != OK:
		quit(3)
		return
	for id in ["M01","F01"]:
		if not _sample(id,opt[0]):
			quit(4)
			return
	quit()


func _tr(x: Transform3D) -> Array:
	var rows := []
	for v in [x.basis.x,x.basis.y,x.basis.z,x.origin]:
		rows.append([v.x,v.y,v.z])
	return rows


func _capture() -> Dictionary:
	var poses := {}
	for label in LABELS:
		poses[label] = _tr(rig.get_bone_global_pose(indices[label])*inverse[label])
	return {"bones":poses,"phase":motion.phase,"swing":motion.swing,"distance":motion.distance_m,
		"state":motion.state,"support":[motion.legs[0].planted,motion.legs[1].planted]}


func _step(dt: float, moving: bool) -> Dictionary:
	var travel := FORWARD * (SPEED*dt) if moving else Vector3.ZERO
	actor.position += travel
	motion.advance(dt,travel,FORWARD,true)
	return _capture()


func _sample(id: String, out: String) -> bool:
	actor = load("res://assets/"+id+".glb").instantiate()
	root.add_child(actor)
	rig = actor.find_child("Skeleton3D",true,false)
	motion = Stride.new()
	if not motion.bind(rig):
		return false
	for label in LABELS:
		var n := rig.find_bone(label)
		indices[label] = n
		inverse[label] = rig.get_bone_global_rest(n).affine_inverse()

	var length := float(motion.step_m)
	var count := roundi(length*60.0/SPEED)
	var dt := length / (SPEED*count)
	# Capture a full breath. Match the first and last idle samples by
	# easing the very small, slower glance back to neutral at the join.
	var idle := []
	for n in 203:
		idle.append(_step(1.0/60.0,false))
	var start := [idle.back()]
	while motion.half_steps < 3 and start.size() < count*4:
		start.append(_step(dt,true))
	if motion.half_steps != 3:
		return false
	var walk := [start.back()]
	for n in count*2:
		walk.append(_step(dt,true))
	var stop := [walk.back()]
	for n in 42:
		stop.append(_step(1.0/60.0,false))
	var record := {"id":id,"solver":"res://motion/stride.gd","space":"Godot-local delta Y up +Z forward",
		"frames_per_second":60,"half_cycle_frames":count,"walk_step_s":dt,"stride_m":length*2,
		"speed":SPEED,"clips":{"Idle":idle,"Start":start,"Walk":walk,"Stop":stop}}
	var file := FileAccess.open(out.path_join(id+".json"),FileAccess.WRITE)
	if not file:
		return false
	file.store_string(JSON.stringify(record,"",true,true))
	file.close()
	print("LIVS_CLIPS ",id," frames ",[idle.size(),start.size(),walk.size(),stop.size()]," step s ",dt)
	actor.free()
	return true
