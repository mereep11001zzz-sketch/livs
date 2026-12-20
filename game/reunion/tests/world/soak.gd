extends RefCounted
## One simulated hour after the first reunion. Every ten seconds the player
## leaves, returns and changes control twice. Every minute the runner creates
## a new world from JSON, without carrying over any live references.
const World := preload("res://core/world.gd")
const Ref := preload("res://tests/world/reference.gd")
const Compare := preload("res://tests/world/compare.gd")


static func run(initial: Dictionary) -> Dictionary:
	var w := World.new()
	if not w.restore(initial):
		return {"pass": false, "reason": w.error}
	var player := w.active
	var partner := w.peer()
	var parked := w.position(partner)
	var saved := 0
	for cycle in range(1, 361):
		var a: Dictionary = w.livs[player]
		var b: Dictionary = w.livs[partner]
		for i in 600:
			var command := Vector2.ZERO
			if i < 270:
				command = Vector2.UP
			elif i >= 300 and i < 570:
				command = Vector2.DOWN
			elif i == 570:
				w.select(partner)
			if not Ref.step(w, command):
				return {"pass": false, "tick": w.tick, "reason": w.error}
		w.select(player)
		if not (is_same(w.livs[player], a) and is_same(w.livs[partner], b)
				and w.position(partner) == parked and w.nearby
				and w.livs[partner].plan == "arrived" and w.events.size() == 5 + 2 * cycle
				and w.events[-2].kind == "part" and w.events[-1].kind == "reunite"):
			return {"pass": false, "tick": w.tick, "reason": "identity, history or schedule changed"}
		if cycle % 6 == 0:
			var wire := Compare.canonical(w.snapshot())
			w = World.new()
			if not w.restore(JSON.parse_string(wire)) or Compare.canonical(w.snapshot()) != wire:
				return {"pass": false, "cycle": cycle, "reason": "round trip"}
			saved += 1
	return {
		"pass": w.tick == initial.tick + 216000, "ticks": w.tick - initial.tick,
		"events": w.events.size(), "round_trips": saved, "selections": 720,
		"final_sha256": Compare.canonical(w.snapshot()).sha256_text()
	}
