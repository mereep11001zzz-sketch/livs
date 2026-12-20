extends SceneTree
## godot --headless --path game/reunion --script res://tests/world/run.gd -- --out=report.json
## The runner alone handles files and clocks. No scene or render callbacks.
const World := preload("res://core/world.gd")
const Scenario := preload("res://tests/world/scenario.gd")
const Reference := preload("res://tests/world/reference.gd")
const Compare := preload("res://tests/world/compare.gd")
const Soak := preload("res://tests/world/soak.gd")
const KINDS := ["meet", "part", "depart", "arrive", "reunite"]
const TIMES := [48, 261, 711, 925, 2066]
var errors: Array[String] = []
var checks := 0
var invalid_rejected := 0
var references := {}


func _check(condition: bool, note: String) -> bool:
	checks += 1
	if not condition:
		errors.append(note)
		printerr("FAIL ", note)
	return condition


func _at(id: String, tick: int):
	var w := World.new()
	for sample in references[id].samples:
		if sample.world.tick == tick:
			_check(w.restore(sample.world), "restore tick " + str(tick))
			return w
	_check(false, "missing tick " + str(tick))
	return w


func _advance(w, count: int, move: Vector2, blocked := "") -> bool:
	for _i in count:
		if not Reference.step(w, move, blocked):
			return _check(false, "step %d: %s" % [w.tick, w.error])
	return true


func _test_tape(id: String, result: Dictionary) -> void:
	var other := "F01" if id == "M01" else "M01"
	var final: Dictionary = result.world
	_check(final.tick == Scenario.TOTAL and final.active == id and final.nearby, id + " final")
	_check(final.livs[other].plan == "arrived" and final.livs[id].plan == "idle", id + " plans")
	_check(absf(final.livs[id].z - 7.0) <= 0.01, id + " player destination")
	_check(absf(final.livs[other].z - 7.5) <= 0.01, id + " peer destination")
	if _check(final.events.size() == KINDS.size(), id + " number of events"):
		for i in KINDS.size():
			var e: Dictionary = final.events[i]
			var actor := other if i in [2, 3] else id
			_check(e.kind == KINDS[i] and e.tick == TIMES[i] and e.actor == actor, id + " " + KINDS[i])
	for sample in result.samples:
		var w := World.new()
		var data = JSON.parse_string(Compare.canonical(sample.world))
		_check(w.restore(data), id + " JSON restore " + str(sample.world.tick))
		_check(Compare.canonical(w.snapshot()) == Compare.canonical(sample.world), id + " exact round trip")
	_check(_at(id, 840).livs[other].moving, id + " peer walking around bend")
	_check(_at(id, 1080).livs[other].plan == "arrived", id + " peer arrived around bend")
	_check(final.livs[other].yaw * final.livs[other].x < -0.25, id + " faces the lane on arrival")
	# Continue from a mid-journey checkpoint with irregular render groupings.
	var resumed = _at(id, 840)
	while resumed.tick < Scenario.TOTAL:
		for batch in [1, 0, 2, 7, 0, 3]:
			for _i in batch:
				if resumed.tick >= Scenario.TOTAL:
					break
				if not Reference.step(resumed, Scenario.move_at(resumed.tick, id)):
					_check(false, "resume failed")
					return
	_check(Compare.canonical(resumed.snapshot()) == Compare.canonical(final), id + " resumed timeline")


func _test_control() -> void:
	for id in World.IDS:
		var contact := World.new()
		contact.select(id)
		var old_yaw := contact.heading(id)
		var corrected := contact.position(id) + Vector2(0.001172, 0.0)
		contact.begin_step(Vector2.LEFT)
		var positions := {"M01": contact.position("M01"), "F01": contact.position("F01")}
		positions[id] = corrected
		_check(contact.end_step(positions, {id: true}), id + " wall correction")
		_check(contact.position(id) == corrected and contact.livs[id].blocked, id + " actual position")
		_check(not contact.livs[id].moving and contact.heading(id) == old_yaw, id + " avoid false turn")
	var w = _at("M01", 700)
	var start: Vector2 = w.position("F01")
	_check(w.select("F01"), "change active ID")
	_advance(w, 100, Vector2.ZERO)
	_check(w.position("F01") == start and w.livs.F01.due == 711, "retain deadline under control")
	w.select("M01")
	_advance(w, 1, Vector2.ZERO)
	_check(w.events.back().kind == "depart" and w.events.back().tick == 801, "delayed departure")
	_advance(w, 300, Vector2.ZERO, "F01")
	_check(w.position("F01") == start and w.livs.F01.blocked, "respect collision results")
	_check(w.livs.F01.plan == "walking" and not w.livs.F01.moving, "no fictitious arrival")
	_advance(w, 50, Vector2.ZERO)
	w.select("F01")
	_advance(w, 60, Vector2.LEFT)
	_check(w.position("F01").x < 0 and w.livs.F01.plan == "walking", "manual detour")
	w.select("M01")
	_advance(w, 320, Vector2.ZERO)
	_check(w.livs.F01.plan == "arrived" and w.events.size() == 4, "resume after control")
	_check(World.new().restore(w.snapshot()), "restorable after takeover")
	# Give control up inside the far branch. The return route must take the bend.
	w = _at("M01", 700)
	w.select("F01")
	_advance(w, 364, Vector2.UP)
	_advance(w, 343, Vector2.RIGHT)
	_check(w.position("F01").x > 9, "side road")
	w.select("M01")
	_advance(w, 1300, Vector2.ZERO)
	_check(w.livs.F01.plan == "arrived", "autonomous route stays on road")
	_check(World.new().restore(w.snapshot()), "restorable after side road")


func _test_validation() -> void:
	var w := World.new()
	var clean: String = Compare.canonical(w.snapshot())
	_check(not w.select("NPC"), "reject transient ID")
	_check(not w.end_step({}), "no double commit")
	_check(w.begin_step(Vector2(NAN, 1)).is_empty(), "reject NaN input")
	var intent := w.begin_step(Vector2(1, 1))
	_check(is_equal_approx(intent.M01.length(), World.SPEED), "bounded diagonal speed")
	_check(not w.select("F01") and not w.restore(w.snapshot()), "no change during step")
	_check(w.begin_step(Vector2.UP).is_empty(), "no double begin")
	_check(not w.end_step({"M01": Vector2.ZERO}), "reject incomplete contacts")
	_check(Compare.canonical(w.snapshot()) == clean, "contact rejection has no side effects")
	var origin: Dictionary = references.M01.world
	var bad: Array = [null, [], {}, {"version": 2}]
	for field in ["version", "tick", "livs", "events", "active", "nearby"]:
		var missing := origin.duplicate(true)
		missing.erase(field)
		bad.append(missing)
	for edit in [["version", 2], ["tick", 1.25], ["tick", -6], ["tick", INF],
			["active", "new-id"], ["events", []], ["nearby", false]]:
		var corrupt := origin.duplicate(true)
		corrupt[edit[0]] = edit[1]
		bad.append(corrupt)
	for edit in [["id", "M01"], ["id", []], ["id", 1], ["x", NAN], ["x", 77], ["z", -85], ["yaw", INF],
			["due", 6], ["plan", "scheduled"], ["grounded", 1], ["moving", null]]:
		var corrupt := origin.duplicate(true)
		corrupt.livs.F01[edit[0]] = edit[1]
		bad.append(corrupt)
	for edit in [[1, "tick", 0], [2, "tick", 500], [3, "tick", 711], [3, "kind", "part"], [3, "actor", "M01"],
			[2, "actor", "M02"], [2, "kind", "unknown"], [4, "tick", 5000]]:
		var corrupt := origin.duplicate(true)
		corrupt.events[edit[0]][edit[1]] = edit[2]
		bad.append(corrupt)
	for i in bad.size():
		if _check(not w.restore(bad[i]) and not w.error.is_empty(), "reject malformed save %d" % i):
			invalid_rejected += 1
		_check(Compare.canonical(w.snapshot()) == clean, "atomic rejection %d" % i)
	var cloned := origin.duplicate(true)
	_check(w.restore(cloned), "restore valid after rejections")
	cloned.livs.F01.x = 20
	w.snapshot().events.clear()
	_check(Compare.canonical(w.snapshot()) == Compare.canonical(origin), "no shared ownership")
	var late: Dictionary = references.M01.initial.duplicate(true)
	late.tick = 2147483646
	_check(w.restore(late) and _advance(w, 10, Vector2.ZERO) and w.tick == 2147483656, "64-bit clock")


func _read(path: String) -> Dictionary:
	var file := FileAccess.open(path, FileAccess.READ)
	if not _check(file != null, "open " + path):
		return {}
	var result = JSON.parse_string(file.get_as_text())
	if not _check(result is Dictionary, "JSON object " + path):
		return {}
	return result


func _initialize() -> void:
	var args := {}
	for arg in OS.get_cmdline_user_args():
		var pair := arg.split("=", true, 1)
		if arg in ["--expect-models", "--soak"]:
			args[arg] = true
		elif pair.size() == 2 and pair[0] in ["--out", "--trace", "--restore", "--expect-build"]:
			args[pair[0]] = pair[1]
		else:
			_check(false, "usage: --out=... [--soak] [--trace=... --restore=... --expect-build=... --expect-models]")
	var elapsed := {}
	for id in World.IDS:
		var start := Time.get_ticks_usec()
		var ref := Reference.play(id)
		elapsed[id] = Time.get_ticks_usec() - start
		if not _check(not ref.has("error"), str(ref.get("error", ""))):
			quit(1)
			return
		references[id] = ref
		_test_tape(id, ref)
	_test_control()
	_test_validation()
	var soak := {}
	if args.has("--soak"):
		for id in World.IDS:
			soak[id] = Soak.run(references[id].world)
			_check(soak[id].pass, id + " soak: " + str(soak[id]))
	var comparison := {}
	if args.has("--trace") or args.has("--restore") or args.has("--expect-build") or args.has("--expect-models"):
		var trace := _read(args.get("--trace", ""))
		var restored := _read(args.get("--restore", ""))
		if _check(trace.get("start_id") in World.IDS, "host start ID"):
			comparison = Compare.new().check(references[trace.start_id], trace, restored,
					args.get("--expect-build", ""), args.has("--expect-models"))
			_check(comparison.pass, "host: " + str(comparison.issues))
	var summary := {
		"pass": errors.is_empty(), "checks": checks, "issues": errors,
		"invalid_rejected": invalid_rejected, "headless_tape_us": elapsed,
		"host_comparison": comparison, "soak": soak
	}
	if args.has("--out"):
		var file := FileAccess.open(args["--out"], FileAccess.WRITE)
		if not _check(file != null, "write report"):
			quit(1)
			return
		file.store_string(JSON.stringify({"summary": summary, "reference": references}, "\t", true, true))
		file.close()
	print(Compare.canonical(summary))
	quit(0 if errors.is_empty() else 1)
