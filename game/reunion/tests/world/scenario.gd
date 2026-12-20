extends RefCounted
## Canonical commands in world space. The first command consumes tick 0.
## Hosts must integrate the returned velocity, then sample the *new* world tick.

const TOTAL := 2190
const SAMPLES := [1, 30, 60, 90, 180, 300, 454, 640, 700, 780, 840, 900,
	960, 1080, 1200, 1500, 1800, 2087, TOTAL]
const POS_TOL := 0.08
const TIME_TOL := 0.12
const FLOOR_TOL := 0.015

static func move_at(tick: int, start_id: String) -> Vector2:
	if tick >= 30 and tick < 60:
		return Vector2.RIGHT if start_id == "M01" else Vector2.LEFT
	if tick >= 90 and tick < 454:
		return Vector2.UP     # -Z to the bend
	if tick >= 484 and tick < 827:
		return Vector2.RIGHT  # +X behind the wall
	if tick >= 1157 and tick < 1500:
		return Vector2.LEFT
	if tick >= 1530 and tick < 2087:
		return Vector2.DOWN   # +Z to the far end
	return Vector2.ZERO


static func token(v: Vector2) -> String:
	# Capture the command actually submitted by the host, before integration.
	if v == Vector2.ZERO:
		return "."
	if v == Vector2.LEFT:
		return "<"
	if v == Vector2.RIGHT:
		return ">"
	if v == Vector2.UP:
		return "^"
	if v == Vector2.DOWN:
		return "v"
	return "?"
