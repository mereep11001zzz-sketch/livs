extends Node3D
## One display instance per resident. The world owns identity and movement.
signal footfall(side: String)

const Stepper = preload("res://motion/stride.gd")
const SkinShader = preload("res://actors/skin.gdshader")

var liv_id: String
var rig: Skeleton3D
var motion
var ready_to_play := false
var _eyelids := []
var _blink_in := 0.0
var _blink_delay := RandomNumberGenerator.new()

func setup(id: String) -> void:
	liv_id = id
	_blink_in = 1.62 if id == "M01" else 2.51
	_blink_delay.seed = 8137 + id.hash()
	var file := "res://assets/" + id + ".glb"
	if id not in ["M01", "F01"] or not ResourceLoader.exists(file):
		_fail("Missing resident " + id)
		return
	var model = load(file).instantiate()
	add_child(model)
	rig = model.find_child("Skeleton3D", true, false) as Skeleton3D
	if rig == null:
		_fail("No skeleton for " + id)
		return
	var layers := {}
	var cache := {}
	for node in model.find_children("*", "MeshInstance3D", true, false):
		var part := node as MeshInstance3D
		var label := String(part.name)
		layers[label] = true
		if label == "Body" or label.begins_with("Lash"):
			var half_open := part.find_blend_shape_by_name("HalfLid")
			var closed := part.find_blend_shape_by_name("Blink")
			if half_open < 0 or closed < 0:
				_fail("Missing eyelid deformation on " + id + "/" + label)
				return
			_eyelids.append([part, half_open, closed])
		part.lod_bias = 32.0
		part.extra_cull_margin = 0.8
		if label.begins_with("Under"):
			part.visible = false
			continue
		for i in part.mesh.get_surface_count():
			var mat := part.get_active_material(i) as StandardMaterial3D
			if not mat or not mat.vertex_color_use_as_albedo:
				continue
			var key := mat.resource_name
			if not cache.has(key):
				cache[key] = _shade(mat, label)
			part.set_surface_override_material(i, cache[key])
	for name_needed in ["Body", "Top", "Shorts", "UnderShorts"]:
		if not layers.has(name_needed):
			_fail("Incomplete wardrobe " + id + " / " + name_needed)
			return
	if id == "F01" and not layers.has("UnderBra"):
		_fail("Incomplete wardrobe F01")
		return
	motion = Stepper.new()
	ready_to_play = motion.bind(rig)
	if not ready_to_play:
		_fail("Invalid motion rig " + id)
		return
	motion.landed.connect(_on_step)
	print("LIVS_ACTOR ", id, " ", rig.get_bone_count(), " bones, parts ", layers.keys())

# Expression time is visual only. It cannot schedule an errand, modify
# movement or advance the saved clock while the title screen is open.
func _physics_process(delta: float) -> void:
	if not ready_to_play:
		return
	_blink_in -= delta
	if _blink_in > 0.0:
		return
	var t := -_blink_in
	var weight := smoothstep(0.0, 0.080, t) * (1.0 - smoothstep(0.11, 0.244, t))
	for item in _eyelids:
		var mesh: MeshInstance3D = item[0]
		mesh.set_blend_shape_value(item[1], minf(weight / 0.52, (1.0 - weight) / 0.48))
		mesh.set_blend_shape_value(item[2], maxf(0.0, (weight - 0.52) / 0.48))
	if t >= 0.244:
		_blink_in = _blink_delay.randf_range(2.95, 5.2)


func _shade(mat: StandardMaterial3D, label: String) -> Material:
	var shader := ShaderMaterial.new()
	shader.shader = SkinShader
	if label.begins_with("Hair"):
		shader.set_shader_parameter("response", 0.74)
		shader.set_shader_parameter("surface_roughness", 0.51)
		shader.set_shader_parameter("sheen", 0.26)
		if mat.albedo_texture:
			shader.set_shader_parameter("fiber", true)
			shader.set_shader_parameter("grain", mat.albedo_texture)
	elif label.begins_with("Globe"):
		shader.set_shader_parameter("response", 0.84)
		shader.set_shader_parameter("surface_roughness", 0.34)
		shader.set_shader_parameter("sheen", 0.29)
	elif label.begins_with("Supercilium"):
		shader.set_shader_parameter("response", 0.67)
	return shader

func _fail(message: String) -> void:
	push_error(message)
	get_tree().quit(3)

func _on_step(side: String) -> void:
	footfall.emit(side)

func animate_step(delta: float, travel: Vector3, facing: Vector3, grounded: bool) -> void:
	if ready_to_play:
		motion.advance(delta, travel, facing, grounded)
