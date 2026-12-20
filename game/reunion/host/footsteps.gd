extends Node3D
## Contact-driven stone footsteps. Short, aperiodic noise transients only.
## No samples, score, global audio bus edits or simulation timing of our own.

const RATE = 24000
const SAMPLES = 3960
const VARIANTS = 6

var enabled := true
var strikes := {"L":0, "R":0}
var played := 0
var _stream: Array[AudioStreamWAV] = []
var _source: AudioStreamPlayer3D
var _rng := RandomNumberGenerator.new()
var _last := -1
var _last_sound_ms := -1000


static func make_stream(seed_value: int) -> AudioStreamWAV:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value
	var pcm := PackedByteArray()
	pcm.resize(SAMPLES * 2)
	var filtered := 0.0
	var soft := 0.0
	var last := 0.0
	var heel := rng.randf_range(0.93,1.07)
	var scuff := rng.randf_range(0.013,0.026)
	var falloff := rng.randf_range(30.0,37.0)
	for i in SAMPLES:
		var t := i / float(RATE)
		var n := rng.randf_range(-1.0,1.0)
		filtered = lerpf(filtered, n, 0.21)
		soft = lerpf(soft, filtered, 0.092)
		var contact := (1.0-exp(-t*1640.0)) * exp(-t*falloff)
		var dt := maxf(0.0,t-scuff)
		var sole := (1.0-exp(-dt*495.0)) * exp(-dt*42.0)
		var low := soft * heel * 2.15
		var grain := (filtered-soft)*0.36 + (n-last)*0.057
		var amp := (low + grain) * contact + (soft*0.63 + grain*0.86) * sole
		amp *= 1.0 - smoothstep(0.12,0.16,t)
		pcm.encode_s16(2*i, roundi(clampf(amp,-0.85,0.85)*32767.0))
		last = n
	var wav := AudioStreamWAV.new()
	wav.format = AudioStreamWAV.FORMAT_16_BITS
	wav.mix_rate = RATE
	wav.stereo = false
	wav.data = pcm
	return wav


func setup(actor: Node3D, id: String, audible: bool) -> void:
	enabled = audible
	position.y = 0.075
	_rng.seed = id.hash()
	for i in VARIANTS:
		_stream.append(make_stream(22647 + i * 637 + id.hash()))
	_source = AudioStreamPlayer3D.new()
	_source.attenuation_model = AudioStreamPlayer3D.ATTENUATION_INVERSE_DISTANCE
	_source.unit_size = 4.0
	_source.max_distance = 15.0
	_source.max_db = -8.0
	_source.volume_db = -10.0
	_source.attenuation_filter_cutoff_hz = 4600.0
	add_child(_source)
	if actor.has_signal("footfall"):
		actor.connect("footfall", _contact)


func set_enabled(audible: bool) -> void:
	enabled = audible
	if not enabled:
		_source.stop()


# Stop both playing and pending sounds before the scene releases its players.
# Playback may still be present on the audio thread just after a strike.
func release_audio() -> bool:
	enabled = false
	var pending := _source.playing or Time.get_ticks_msec() - _last_sound_ms < 250
	_source.stop()
	_source.stream = null
	_stream.clear()
	return pending


func _contact(side: String) -> void:
	if side not in strikes:
		return
	strikes[side] += 1
	if not enabled or DisplayServer.get_name() == "headless":
		return
	var index := _rng.randi_range(0, VARIANTS-2)
	if index >= _last:
		index += 1
	_last = index
	_source.stream = _stream[index]
	_source.volume_db = _rng.randf_range(-11.0,-9.0)
	_source.play()
	_last_sound_ms = Time.get_ticks_msec()
	played += 1
