extends RefCounted
## Orbit around a point on the chest. Keep input relative to the requested
## yaw even when a wall forces the camera to rise for a moment.

const DEFAULT_DISTANCE = 4.20
const DEFAULT_PITCH = 0.175
const OCCLUDERS = 4
const CAMERA_LIMITS = 8
const ZOOM_MIN = 1.60
const ZOOM_MAX = 6.15

var yaw := 0.0
var pitch := DEFAULT_PITCH
var distance := DEFAULT_DISTANCE
var _arm := DEFAULT_DISTANCE
var _camera: Camera3D


func bind(camera: Camera3D, view: Dictionary) -> void:
	_camera = camera
	for key in ["yaw", "pitch", "distance"]:
		if not (view.get(key) is float or view.get(key) is int) or not is_finite(view[key]):
			return
	yaw = wrapf(view.yaw, -PI, PI)
	pitch = clampf(view.pitch, -0.14, 1.10)
	distance = clampf(view.distance, ZOOM_MIN, ZOOM_MAX)
	_arm = distance


func snapshot() -> Dictionary:
	return {"yaw": yaw, "pitch": pitch, "distance": distance}


func reset() -> void:
	yaw = 0
	pitch = DEFAULT_PITCH
	distance = DEFAULT_DISTANCE


func zoom(factor: float) -> void:
	distance = clampf(distance * factor, ZOOM_MIN, ZOOM_MAX)


func rotate(angle: Vector2) -> void:
	yaw = wrapf(yaw + angle.x, -PI, PI)
	pitch = clampf(pitch + angle.y, -0.14, 1.10)


func world_input(direction: Vector2) -> Vector2:
	return direction.limit_length().rotated(-yaw)


func frame(origin: Vector3, change := false, waiting: Vector3 = Vector3.INF) -> void:
	var target := origin + Vector3.UP * remap(distance, ZOOM_MIN, ZOOM_MAX, 1.14, 0.86)
	var boom := Vector3(sin(yaw) * cos(pitch), sin(pitch), cos(yaw) * cos(pitch))
	# Let a returning player see the waiting Liv before the reunion message.
	# The shoulder framing falls away under manual zoom. It never turns input.
	var grouping := 0.0
	if waiting.is_finite():
		var offset := waiting-origin
		offset.y = 0.0
		grouping = (1.0-smoothstep(2.4,5.2,offset.length())) * smoothstep(2.7,4.2,distance)
		target += 0.15 * grouping * offset
	var space := _camera.get_world_3d().direct_space_state
	var across := Vector3(boom.z, 0.0, -boom.x).normalized()
	var safe := distance
	# The centre probe is a hard limit. Width probes ease into the obstruction
	# before passing a corner; without them the view jumps at the wall edge.
	for probe in [0.0, -0.22, 0.22, -0.46, 0.46, -0.72, 0.72, -1.0, 1.0]:
		var offset: Vector3 = across * probe
		var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(
			target + offset, target + offset + boom * distance, OCCLUDERS | CAMERA_LIMITS))
		if hit.is_empty():
			continue
		var limit := maxf(0.19, hit.position.distance_to(target+offset) - 0.24)
		safe = minf(safe, lerpf(limit, distance, absf(probe)*0.94))
	_arm = safe if safe < _arm or change else lerpf(_arm, safe, 0.15)
	var eye := target + boom * _arm
	eye.y = maxf(0.32, eye.y)
	# Near walls, look down over the active Liv, without losing the ground.
	var tight := smoothstep(0.0, minf(distance, 3.43), distance - _arm)
	eye.y += tight * 2.30
	_camera.fov = lerpf(39.0+6.4*grouping, 55.0, tight)
	_camera.global_position = eye
	_camera.look_at(target, Vector3.UP)


func title() -> void:
	_camera.fov = 36.9
	_camera.global_position = Vector3(0.0, 1.53, 7.50)
	_camera.look_at(Vector3(0, 0.90, 2.5), Vector3.UP)
