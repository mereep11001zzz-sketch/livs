extends RefCounted
## Validation is side-effect free. The owner installs the result atomically.
const ROOT := ["version", "tick", "active", "nearby", "livs", "events"]
const RESIDENT := ["id", "x", "z", "yaw", "plan", "due", "moving", "blocked", "grounded"]
const EVENT := ["kind", "tick", "actor", "other"]
const MAX_TICK := 9007199254740991  # largest safe integer in JSON doubles
const VALID := "valid-v1"


static func _fields(value: Variant, keys: Array) -> bool:
	return value is Dictionary and value.size() == keys.size() and value.has_all(keys)


static func _number(value: Variant) -> bool:
	return (value is int or value is float) and is_finite(float(value))


static func _integer(value: Variant, lower: int, upper: int) -> bool:
	return (_number(value) and value >= lower and value <= upper
			and float(value) == floorf(float(value)))


static func on_road(x: float, z: float) -> bool:
	# Include the representable Vector2 endpoints of the two road sections.
	const EPS := 1.0e-6
	return ((x >= -2.7 - EPS and x <= 2.7 + EPS and z >= -8.7 - EPS and z <= 10.7 + EPS)
			or (x >= 2.7 - EPS and x <= 14.7 + EPS and z >= -8.7 - EPS and z <= -3.3 + EPS))


static func validate(data: Variant, ids: Array, delay: int, meet_m: float, part_m: float) -> String:
	if not _fields(data, ROOT):
		return "save structure"
	if not _integer(data.version, 1, 1):
		return "unsupported save version"
	if not (_integer(data.tick, 0, MAX_TICK - delay) and data.active is String and data.active in ids
			and data.nearby is bool and _fields(data.livs, ids) and data.events is Array):
		return "invalid world header"
	for id in ids:
		var a = data.livs[id]
		if not (_fields(a, RESIDENT) and a.id is String and a.id == id and _number(a.x) and _number(a.z)
				and _number(a.yaw) and absf(a.yaw) <= PI + 0.00001 and on_road(a.x, a.z)
				and _integer(a.due, -1, MAX_TICK) and a.moving is bool
				and a.blocked is bool and a.grounded is bool and a.plan is String):
			return "invalid resident " + id
	var a = data.livs[ids[0]]
	var b = data.livs[ids[1]]
	var gap := Vector2(a.x - b.x, a.z - b.z).length()
	# Preserve the contact hysteresis band across a JSON round trip.
	if (data.nearby and gap > part_m + 0.00001) or (not data.nearby and gap < meet_m - 0.00001):
		return "inconsistent proximity"
	return _history(data, ids, delay)


static func _history(data: Dictionary, ids: Array, delay: int) -> String:
	var near := false
	var last := 0
	var prior: Dictionary = {}
	var plan := {}
	var due := {}
	for id in ids:
		plan[id] = "idle"
		due[id] = -1
	for e in data.events:
		if not (_fields(e, EVENT) and _integer(e.tick, maxi(1, last), int(data.tick))
				and e.actor is String and e.other is String
				and e.actor in ids and e.other in ids and e.actor != e.other and e.kind is String):
			return "invalid history entry"
		# A tick may emit a proximity event followed by one response from the peer.
		if e.tick == last and (prior.kind not in ["meet", "part", "reunite"]
				or e.actor != prior.other or e.kind not in ["depart", "arrive"]):
			return "invalid simultaneous events"
		match e.kind:
			"meet", "reunite":
				if near or (e.kind == "meet") != (last == 0) or e.tick == last:
					return "invalid meeting sequence"
				near = true
			"part":
				if not near or e.tick == last:
					return "invalid separation sequence"
				near = false
				if plan[e.other] == "idle":
					plan[e.other] = "scheduled"
					due[e.other] = int(e.tick) + delay
			"depart":
				if plan[e.actor] != "scheduled" or e.tick < due[e.actor]:
					return "invalid departure"
				plan[e.actor] = "walking"
			"arrive":
				if plan[e.actor] != "walking":
					return "invalid arrival"
				plan[e.actor] = "arrived"
			_:
				return "unknown event"
		last = int(e.tick)
		prior = e
	if near != data.nearby:
		return "history and proximity disagree"
	for id in ids:
		if data.livs[id].plan != plan[id] or data.livs[id].due != due[id]:
			return "history and plan disagree for " + id
	return VALID
