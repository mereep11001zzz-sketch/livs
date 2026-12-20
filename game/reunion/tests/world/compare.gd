extends RefCounted
## Compare a reference tape with a host trace and a second-process restore.
## The physics comparison uses tolerances. Save -> load uses the whole state.
const World := preload("res://core/world.gd")
const Scenario := preload("res://tests/world/scenario.gd")

var issues: Array[String] = []
var max_position_m := 0.0
var max_event_s := 0.0
var max_floor_m := 0.0
var _prior_events := []


static func canonical(value: Variant) -> String:
	return JSON.stringify(value, "", true, true)


func _compare_world(expected: Dictionary, actual: Variant, context: String) -> void:
	var w := World.new()
	if not w.restore(actual):
		issues.append(context + " invalid: " + w.error)
		return
	# Tolerances apply across hosts only. During one run, a recorded event
	# cannot change its participants, order or timestamp.
	if w.events.slice(0, _prior_events.size()) != _prior_events:
		issues.append(context + " history rewritten")
	_prior_events = w.events
	if w.tick != expected.tick or w.nearby != expected.nearby or w.active != expected.active:
		issues.append(context + " tick, proximity or active ID differs")
	for id in World.IDS:
		var a: Dictionary = w.livs[id]
		var b: Dictionary = expected.livs[id]
		var gap := w.position(id).distance_to(Vector2(b.x, b.z))
		max_position_m = maxf(max_position_m, gap)
		if gap > Scenario.POS_TOL:
			issues.append(context + " " + id + " position exceeds tolerance")
		if a.plan != b.plan or absf(float(a.due - b.due)) > Scenario.TIME_TOL * World.HZ:
			issues.append(context + " " + id + " different plan or deadline")
		if a.blocked != b.blocked or a.grounded != b.grounded or a.moving != b.moving:
			issues.append(context + " " + id + " contact or movement differs")
	if w.events.size() != expected.events.size():
		issues.append(context + " number of events differs")
		return
	for i in w.events.size():
		var e: Dictionary = w.events[i]
		var ref: Dictionary = expected.events[i]
		var seconds := absf(float(e.tick - ref.tick)) / World.HZ
		max_event_s = maxf(max_event_s, seconds)
		if e.actor != ref.actor or e.other != ref.other or e.kind != ref.kind or seconds > Scenario.TIME_TOL:
			issues.append("%s event %d differs" % [context, i])


func _compare_sample(expected: Dictionary, sample: Variant) -> void:
	var context := "tick %d" % expected.tick
	if not (sample is Dictionary and sample.get("floor") is Dictionary):
		issues.append(context + " missing floor results")
		return
	_compare_world(expected, sample.get("world"), context)
	for id in World.IDS:
		var y = sample.floor.get(id)
		if not ((y is float or y is int) and is_finite(y)):
			issues.append(context + " missing floor for " + id)
			continue
		max_floor_m = maxf(max_floor_m, absf(y))
		if absf(y) > Scenario.FLOOR_TOL:
			issues.append(context + " floor error for " + id)
	if expected.tick in [840, 1080]:
		var sight = sample.get("sight")
		if not (sample.get("hidden") == true and sight is Dictionary
				and sight.get("wall") == true and sight.get("visible") == false):
			issues.append(context + " no confirmed occlusion")


func check(reference: Dictionary, trace: Dictionary, restored: Dictionary,
		expect_build := "", expect_models := false) -> Dictionary:
	issues.clear()
	_prior_events = []
	max_position_m = 0.0
	max_event_s = 0.0
	max_floor_m = 0.0
	if trace.get("start_id") != reference.start_id or restored.get("start_id") != reference.start_id:
		issues.append("different initial selection")
	if not (trace.get("build") is String and not trace.build.is_empty() and trace.build == restored.get("build")):
		issues.append("missing or mismatched build")
	if not expect_build.is_empty() and trace.get("build") != expect_build:
		issues.append("unexpected build ID")
	if not (trace.get("dummy") is bool and trace.dummy == restored.get("dummy")):
		issues.append("missing or mismatched model status")
	if expect_models and trace.get("dummy") != false:
		issues.append("non-proxy build required")
	if restored.get("restored") != true or restored.get("recovered") != false:
		issues.append("primary save was not restored")
	if not (trace.get("errors") is Array and trace.errors.is_empty()):
		issues.append("host errors")
	var floor_stats = trace.get("contact")
	if not (floor_stats is Dictionary and floor_stats.get("checks") == Scenario.TOTAL*World.IDS.size()
			and floor_stats.get("off_floor") == 0 and (floor_stats.get("max_abs_m") is float
			or floor_stats.get("max_abs_m") is int) and floor_stats.max_abs_m >= 0.0
			and floor_stats.max_abs_m <= Scenario.FLOOR_TOL):
		issues.append("incomplete or invalid contact trace")
	else:
		max_floor_m = floor_stats.max_abs_m
	if trace.get("commands") != reference.commands:
		issues.append("command tape differs")
	_compare_world(reference.initial, trace.get("initial"), "initial")
	var start := World.new()
	var same_initial := (start.restore(trace.get("initial"))
			and canonical(start.snapshot()) == canonical(reference.initial))
	if not same_initial:
		issues.append("initial state differs")
	var samples = trace.get("samples")
	if not (samples is Array and samples.size() == reference.samples.size()):
		issues.append("wrong sample count")
	else:
		for i in samples.size():
			_compare_sample(reference.samples[i].world, samples[i])
		if not (samples.back() is Dictionary and canonical(samples.back().get("world")) == canonical(trace.get("world"))):
			issues.append("final sample differs from save")
	_compare_world(reference.world, trace.get("world"), "save")
	_compare_world(reference.world, restored.get("world"), "restore")
	var equal := canonical(trace.get("world")) == canonical(restored.get("world"))
	if not equal:
		issues.append("restored snapshot differs from save")
	return {
		"pass": issues.is_empty(), "issues": issues.duplicate(),
		"build": trace.get("build"), "start_id": reference.start_id,
		"dummy": trace.get("dummy"), "same_initial": same_initial,
		"same_commands": trace.get("commands") == reference.commands, "contact":floor_stats,
		"max_position_m": max_position_m, "max_event_s": max_event_s,
		"max_floor_m": max_floor_m, "same_saved_world": equal
	}
