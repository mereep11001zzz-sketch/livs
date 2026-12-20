extends RefCounted
## The main slot and the command-line test slots never share a file.
## Validate the complete replacement before rotating the previous generation.

const World = preload("res://core/world.gd")
const FORMAT = 1
const FILENAME = "progress.json"
const NORMAL = "user://"

var directory := NORMAL
var error := ""
var recovered := false
var was_loaded := false
var camera := {}
var sound := true
var _read_hash := ""
var _writable := true


func _file(suffix := "") -> String:
	return directory.path_join(FILENAME + suffix)


func initialize(slot: String) -> bool:
	if slot.is_empty():
		return true
	if slot.length() > 64 or not ("s" + slot.replace("-", "_")).is_valid_identifier():
		error = "試験用の保存名を確認してください"
		return false
	directory = NORMAL.path_join("tests").path_join(slot)
	if DirAccess.make_dir_recursive_absolute(directory) != OK:
		error = "試験用フォルダを作成できません"
		return false
	return true


func _hash() -> String:
	return FileAccess.get_sha256(_file()) if FileAccess.file_exists(_file()) else ""


func _read(path: String) -> Dictionary:
	var file := FileAccess.open(path, FileAccess.READ)
	if not file or file.get_length() > 32 * 1024 * 1024:
		return {}
	var json := JSON.new()
	if json.parse(file.get_as_text()) != OK or not json.data is Dictionary:
		return {}
	var data: Dictionary = json.data
	if not (data.get("format") is int or data.get("format") is float):
		return {}
	if data.format != FORMAT or not data.get("world") is Dictionary:
		return {}
	return data


func load_into(world) -> bool:
	_read_hash = _hash()
	for ext in ["", ".bak", ".tmp"]:
		if not FileAccess.file_exists(_file(ext)):
			continue
		var data := _read(_file(ext))
		if not data.is_empty() and world.restore(data.world):
			was_loaded = true
			recovered = not ext.is_empty()
			if data.get("camera") is Dictionary:
				camera = data.camera
			if data.get("sound") is bool:
				sound = data.sound
			error = ""
			return true
		error = "保存データを復元できません。元のファイルを保護します"
	if not error.is_empty():
		_writable = false
	return false


func save(world, view: Dictionary, footsteps := true) -> bool:
	if not _writable:
		return false
	error = ""
	if _hash() != _read_hash:
		error = "別のウィンドウで保存されました。上書きを止めました"
		return false
	var pending := _file(".tmp")
	var previous := _file(".bak")
	var file := FileAccess.open(pending, FileAccess.WRITE)
	if not file:
		error = "保存ファイルを開けません"
		return false
	var data := {"format": FORMAT, "world": world.snapshot(), "camera": view, "sound": footsteps}
	file.store_string(JSON.stringify(data, "", true, true))
	file.flush()
	file.close()
	var loaded := _read(pending)
	if loaded.is_empty() or not World.new().restore(loaded.world):
		error = "保存内容を読み戻せません"
		return false

	if FileAccess.file_exists(_file()):
		var destination := previous
		if recovered:
			# Do not replace a good backup with the bad file we just recovered from.
			destination = _file(".rejected-%s" % Time.get_ticks_usec())
		if DirAccess.rename_absolute(_file(), destination) != OK:
			error = "以前の保存を退避できません"
			return false
	if DirAccess.rename_absolute(pending, _file()) != OK:
		if not FileAccess.file_exists(_file()) and FileAccess.file_exists(previous):
			DirAccess.copy_absolute(previous, _file())
		error = "保存を完了できません"
		return false
	_read_hash = _hash()
	recovered = false
	was_loaded = true
	camera = view.duplicate()
	sound = footsteps
	return true
