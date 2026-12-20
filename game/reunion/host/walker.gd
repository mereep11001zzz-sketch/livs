extends CharacterBody3D
## One collision body per persistent Liv. The visual child receives only the
## measured motion, never an input speed or an unconstrained translation.

const LIV_LAYER = 2
const WALKABLE = 1
const TURN_SPEED = 6.30

var visual: Node3D
var travel := Vector3.ZERO
var blocked := false
var _fill := DirectionalLight3D.new()


func setup(id: String, position_xz: Vector2, heading: float, actor_script) -> void:
	name = "Body_" + id
	position = Vector3(position_xz.x, 0.0, position_xz.y)
	floor_snap_length = 0.06
	safe_margin = 0.0003
	collision_layer = LIV_LAYER
	collision_mask = WALKABLE | LIV_LAYER
	var shape := CollisionShape3D.new()
	var capsule := CapsuleShape3D.new()
	capsule.radius = 0.33
	capsule.height = 1.68
	shape.shape = capsule
	shape.position.y = capsule.height / 2
	add_child(shape)
	visual = actor_script.new()
	visual.rotation.y = heading
	add_child(visual)
	visual.setup(id)
	_setup_bounce(id)


func _setup_bounce(id: String) -> void:
	var mask := 2 if id == "M01" else 4
	for geometry in visual.find_children("*", "GeometryInstance3D", true, false):
		geometry.layers |= mask
	_fill.light_cull_mask = mask
	_fill.light_color = Color("f7f0e4")
	_fill.light_energy = 0.085
	add_child(_fill)
	var occlusion := MeshInstance3D.new()
	occlusion.name = "GroundOcclusion"
	var plane := PlaneMesh.new()
	plane.size = Vector2(0.98,0.86)
	occlusion.mesh = plane
	var shader := ShaderMaterial.new()
	shader.shader = preload("res://host/occlusion.gdshader")
	occlusion.material_override = shader
	occlusion.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	occlusion.position.y = 0.001
	add_child(occlusion)


func adjust_fill(camera: Camera3D, sun: Vector3) -> void:
	var direction := camera.global_basis.z
	var centre := global_position + Vector3.UP * 1.1
	var shade := get_world_3d().direct_space_state.intersect_ray(
		PhysicsRayQueryParameters3D.create(centre, centre + sun * 12.0, 4))
	var target := 0.085 + 0.17 * maxf(0.0,-direction.dot(sun))
	if not shade.is_empty():
		target += 0.18
	_fill.light_energy = lerpf(_fill.light_energy, target, 0.14)
	_fill.rotation = Vector3(-0.30,atan2(direction.x,direction.z) + 0.37,0)


func move_step(speed: Vector2, delta: float) -> Vector2:
	var start := position
	velocity = Vector3(speed.x, -0.8, speed.y)
	move_and_slide()
	travel = position - start
	blocked = (Vector2(travel.x, travel.z) - speed * delta).length() > 0.001
	return Vector2(position.x, position.z)


func pose(delta: float, heading: float, moving: bool) -> void:
	visual.rotation.y = rotate_toward(visual.rotation.y, heading, TURN_SPEED * delta)
	var motion := travel if moving else Vector3.ZERO
	visual.animate_step(delta, motion, visual.global_basis.z, is_on_floor())
