extends RefCounted
## The simulation owns time, intent, residents and history. No scene, frame
## callback, clock, physics or storage. One begin_step/end_step pair = 1/60 s.
## Positions and velocities use (x, z) in metres and metres/second.
const V1 := preload("res://core/save_v1.gd")
const IDS := ["M01", "F01"]
const HZ := 60
const SPEED := 1.4
const MEET_M := 1.8
const PART_M := 4.25
const DELAY := 450
const DEST_Z := 7.5
const ARRIVAL_M := 0.01

var tick := 0
var active := "M01"
var nearby := false
var livs := {}
var events := []
var error := ""
var _stepping := false
var _intent := {}


func _init() -> void:
	for id in IDS:
		var start := Vector2(_lane(id), 2.5)
		livs[id] = {
			"id": id, "x": start.x, "z": start.y,
			"yaw": _yaw(PI / 4 if id == "M01" else -PI / 4),
			"plan": "idle", "due": -1, "moving": false,
			"blocked": false, "grounded": true
		}


func peer() -> String:
	return "F01" if active == "M01" else "M01"


func select(id: String) -> bool:
	if _stepping or id not in IDS:
		error = "selection during step or unknown resident"
		return false
	active = id
	error = ""
	return true


func position(id: String) -> Vector2:
	return Vector2(livs[id].x, livs[id].z)


func heading(id: String) -> float:
	return livs[id].yaw


func _yaw(radians: float) -> float:
	# Match the precision of Vector2 position for JSON round trips.
	return Vector2(radians, 0.0).x


func _lane(id: String) -> float:
	return -1.10 if id == "M01" else 1.10


func destination(id: String) -> Vector2:
	return Vector2(_lane(id), DEST_Z)


func _autonomous(id: String) -> Vector2:
	if livs[id].plan != "walking":
		return Vector2.ZERO
	var p := position(id)
	var target := destination(id)
	# When control was given up in the side street, return through the bend.
	if p.x > 2.10 and p.y < -3.0:
		target = Vector2(_lane(id), -6.0)
	var delta := target - p
	return (delta * HZ).limit_length(SPEED)


func begin_step(move_xz: Vector2) -> Dictionary:
	if _stepping or not move_xz.is_finite():
		error = "duplicate step or non-finite direction"
		return {}
	_stepping = true
	error = ""
	var intent := {}
	intent[active] = move_xz.limit_length(1.0) * SPEED
	intent[peer()] = _autonomous(peer())
	_intent = intent.duplicate()
	return intent


func end_step(positions: Dictionary, blocked: Dictionary = {}, grounded: Dictionary = {}) -> bool:
	if not _stepping:
		error = "end_step without begin_step"
		return false
	_stepping = false
	# Validate the entire response before changing either resident.
	for id in IDS:
		var p = positions.get(id)
		if not (p is Vector2 and p.is_finite() and V1.on_road(p.x, p.y)
				and blocked.get(id, false) is bool and grounded.get(id, true) is bool):
			error = "invalid contact for " + id
			return false
	tick += 1
	for id in IDS:
		var a: Dictionary = livs[id]
		var p: Vector2 = positions[id]
		var delta := p - position(id)
		# A contact correction can be larger than the wall margin and oppose the command.
		a.moving = delta.length_squared() > 1.0e-6 and delta.dot(_intent[id]) > 0.0
		if a.moving:
			a.yaw = _yaw(atan2(delta.x, delta.y))
		a.x = p.x
		a.z = p.y
		a.blocked = blocked.get(id, false)
		a.grounded = grounded.get(id, true)

	var other := peer()
	var gap := position(active).distance_to(position(other))
	if not nearby and gap <= MEET_M:
		nearby = true
		_record("meet" if events.is_empty() else "reunite", active, other)
	elif nearby and gap >= PART_M:
		nearby = false
		_record("part", active, other)
		# One errand per resident. Changing control never replaces an errand.
		if livs[other].plan == "idle":
			livs[other].plan = "scheduled"
			livs[other].due = tick + DELAY

	# The appointment keeps its absolute time during manual control. Once
	# released, a late departure is recorded at the actual departure tick.
	var a: Dictionary = livs[other]
	if a.plan == "scheduled" and tick >= a.due:
		a.plan = "walking"
		_record("depart", other, active)
	elif a.plan == "walking" and position(other).distance_to(destination(other)) <= ARRIVAL_M:
		a.plan = "arrived"
		# Both ends of the same errand finish facing into the lane.
		# Facing is a saved part of the resident, independent of the camera.
		a.yaw = _yaw(atan2(-_lane(other), 4.40))
		_record("arrive", other, active)
	error = ""
	return true


func _record(kind: String, actor: String, other: String) -> void:
	events.append({"kind": kind, "tick": tick, "actor": actor, "other": other})


func snapshot() -> Dictionary:
	# Always returns the last committed tick, even if the host is moving bodies.
	return {
		"version": 1, "tick": tick, "active": active, "nearby": nearby,
		"livs": livs.duplicate(true), "events": events.duplicate(true)
	}


func restore(data: Variant) -> bool:
	if _stepping:
		error = "cannot restore in the middle of a step"
		return false
	var result := V1.validate(data, IDS, DELAY, MEET_M, PART_M)
	if result != V1.VALID:
		error = result if not result.is_empty() else "validation failed"
		return false
	error = ""
	# JSON readers can return integral values as floats. Normalize only after
	# validation, and never retain references to the caller's data.
	tick = int(data.tick)
	active = data.active
	nearby = data.nearby
	livs = data.livs.duplicate(true)
	events = data.events.duplicate(true)
	for id in IDS:
		livs[id].due = int(livs[id].due)
		var p := position(id)
		livs[id].x = p.x
		livs[id].z = p.y
		livs[id].yaw = _yaw(livs[id].yaw)
	for event in events:
		event.tick = int(event.tick)
	return true
