extends RefCounted
## Measurements are in microseconds per simulation step and milliseconds per
## viewport render. A zero GPU timer is reported as unsupported, never as free.

var _view: RID
var _steps := 0
var _frames := 0
var _world := 0
var _physics := 0
var _pose := 0
var _render_cpu := 0.0
var _render_gpu := 0.0
var _render_count := 0
var _gpu_count := 0
var _is_headless := false


func bind(view: Viewport) -> void:
	_view = view.get_viewport_rid()
	_is_headless = DisplayServer.get_name() == "headless"
	if not _is_headless:
		RenderingServer.viewport_set_measure_render_time(_view, true)


func step(domain: int, physics: int, pose: int) -> void:
	_steps += 1
	_world += domain
	_physics += physics
	_pose += pose


func frame() -> void:
	_frames += 1
	if _is_headless:
		return
	var cpu := RenderingServer.viewport_get_measured_render_time_cpu(_view)
	var gpu := RenderingServer.viewport_get_measured_render_time_gpu(_view)
	if cpu > 0:
		_render_count += 1
		_render_cpu += cpu
	if gpu > 0:
		_gpu_count += 1
		_render_gpu += gpu


func report() -> Dictionary:
	var count := float(maxi(1, _steps))
	return {
		"headless": _is_headless, "steps": _steps, "process_frames": _frames,
		"world_us_mean": _world / count,
		"contact_us_mean": _physics / count, "pose_us_mean": _pose / count,
		"viewport_cpu_samples": _render_count, "viewport_gpu_samples": _gpu_count,
		"viewport_cpu_ms_mean": _render_cpu / _render_count if _render_count else null,
		"viewport_gpu_ms_mean": _render_gpu / _gpu_count if _gpu_count else null,
		"draw_calls": Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME),
		"primitives": Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME),
		"renderer": "headless" if _is_headless else RenderingServer.get_video_adapter_name()
	}
