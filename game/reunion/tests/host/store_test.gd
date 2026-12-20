extends SceneTree
## Read/write only newly created isolated test slots. No production save is
## opened. Run with --headless --script res://tests/host/store_test.gd.

const World = preload("res://core/world.gd")
const Store = preload("res://host/store.gd")
const Footsteps = preload("res://host/footsteps.gd")
const VIEW = {"yaw": 0.08, "pitch": 0.16, "distance": 3.4}
var checks := 0
var failures := []
var _slot := ""


func _verify(criterion: bool, message: String) -> void:
	checks += 1
	if not criterion:
		failures.append(message)
		printerr("LIVS_CHECK ", message)


func _store(suffix := ""):
	var instance := Store.new()
	if not instance.initialize(_slot + suffix):
		_verify(false, "isolated folder")
		return null
	return instance


func _step(w) -> void:
	var v: Dictionary = w.begin_step(Vector2.UP)
	var p := {}
	for id in World.IDS:
		p[id] = w.position(id) + v[id] / 60
	_verify(w.end_step(p), "test step")


func _replace(path: String, text: String) -> void:
	var file := FileAccess.open(path, FileAccess.WRITE)
	if not file:
		_verify(false, "test fixture file")
		return
	file.store_string(text)
	file.close()


func _store_tests() -> void:
	for invalid in ["../", ".", "x:y", "a/b", "..", "a\\b", "x".repeat(70)]:
		_verify(not Store.new().initialize(invalid), "reject invalid slot identifier")
	var w := World.new()
	var io = _store()
	var root: String = io.directory
	var path := root.path_join("progress.json")
	_verify(not io.load_into(w), "fresh start")
	for i in 4:
		_step(w)
		_verify(io.save(w, VIEW, false), "rotate valid generations %d" % i)
	var restored := World.new()
	var later = _store()
	_verify(later.load_into(restored), "read new process")
	_verify(not later.recovered and restored.tick == 4, "latest generation")
	_verify(not later.sound and later.camera == VIEW, "settings")
	_verify(w.snapshot() == restored.snapshot(), "exact world data")
	_step(w)
	_verify(io.save(w, VIEW), "first instance writes new progress")
	var good := FileAccess.get_sha256(path)
	_verify(not later.save(restored, VIEW), "second instance must not clobber active progress")
	_verify(FileAccess.get_sha256(path) == good, "second instance preserved the newer file")

	var backup_hash := FileAccess.get_sha256(path + ".bak")
	_replace(path, "{\"format\": [], \"world\": 4}")
	var backup = _store()
	_verify(backup.load_into(restored) and backup.recovered, "malformed primary fallback")
	_verify(restored.tick == 4, "previous tick recovered")
	_verify(backup.save(restored, VIEW), "save after recovery")
	_verify(FileAccess.get_sha256(path + ".bak") == backup_hash, "retained working backup")
	_verify(_store().load_into(restored) and restored.tick == 4, "reopened repaired save")

	var broken = _store("-broken")
	var broken_path: String = broken.directory.path_join("progress.json")
	_replace(broken_path, "{\"format\": 1, \"world\": {\"version\": -1}}")
	var damaged := FileAccess.get_sha256(broken_path)
	_verify(not broken.load_into(restored) and not broken.error.is_empty(), "reject all malformed generations")
	_verify(not broken.save(restored, VIEW), "refuse to overwrite the only invalid save")
	_verify(FileAccess.get_sha256(broken_path) == damaged, "invalid save preserved for inspection")
	var pending = _store("-tmp")
	var file: String = pending.directory.path_join("progress.json.tmp")
	DirAccess.copy_absolute(path, file)
	_verify(pending.load_into(restored) and pending.recovered, "recover interrupted replacement")


func _effects() -> Dictionary:
	var maximum := 0
	var low := INF
	var high := 0.0
	for id in World.IDS:
		for i in Footsteps.VARIANTS:
			var wav := Footsteps.make_stream(22647 + i * 637 + id.hash())
			var bytes := wav.data
			_verify(not wav.stereo and wav.mix_rate == 24000 and bytes.size() == 7920, "mono footstep")
			_verify(bytes.decode_s16(0) == 0 and bytes.decode_s16(bytes.size()-2) == 0, "clean endpoints")
			var power := 0.0
			for j in Footsteps.SAMPLES:
				var value := bytes.decode_s16(j*2)
				maximum = maxi(maximum, absi(value))
				power += float(value)*value
			var rms := sqrt(power/Footsteps.SAMPLES) / 32768.0
			_verify(rms > 0.008 and rms < 0.3, "reasonable effect level")
			low = minf(low, rms)
			high = maxf(high, rms)
	_verify(maximum < 31000, "no clipped sample")
	return {"peak": maximum/32768.0, "rms_low": low, "rms_high": high}


func _initialize() -> void:
	_slot = "store-%s-%s" % [Time.get_unix_time_from_system() as int, OS.get_process_id()]
	if DirAccess.dir_exists_absolute("user://tests/" + _slot):
		printerr("slot collision")
		quit(1)
		return
	_store_tests()
	var sound := _effects()
	print(JSON.stringify({"slot": _slot, "checks": checks, "issues": failures, "footsteps": sound}))
	quit(0 if failures.is_empty() else 1)
