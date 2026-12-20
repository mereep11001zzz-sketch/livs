extends RefCounted
## An empty floor is sufficient for this tape. No collision engine, nodes,
## assets or wall-clock time are needed to advance the independent reference.
const World := preload("res://core/world.gd")
const Scenario := preload("res://tests/world/scenario.gd")


static func step(w, move: Vector2, freeze := "") -> bool:
	var v: Dictionary = w.begin_step(move)
	if v.is_empty():
		return false
	var positions := {}
	var blocked := {}
	for id in World.IDS:
		var p: Vector2 = w.position(id)
		blocked[id] = id == freeze
		positions[id] = p if blocked[id] else p + v[id] / World.HZ
	return w.end_step(positions, blocked)


static func play(start_id: String) -> Dictionary:
	var w := World.new()
	if not w.select(start_id):
		return {"error": w.error}
	var result := {"start_id": start_id, "initial": w.snapshot(), "samples": [], "commands": ""}
	while w.tick < Scenario.TOTAL:
		var dir := Scenario.move_at(w.tick, start_id)
		result.commands += Scenario.token(dir)
		if not step(w, dir):
			return {"error": w.error}
		if w.tick in Scenario.SAMPLES:
			result.samples.append({"world": w.snapshot()})
	result["world"] = w.snapshot()
	return result
