extends RefCounted

const Geometry = preload("res://lane/geometry.gd")
var g: Geometry


func build(geometry) -> void:
	g = geometry
	# Continuous mortar below two fields of chamfered, staggered paving stones.
	g.block(Vector3(0, -0.086, 1), Vector3(5.5, 0.14, 19.6), Color("82715d"))
	g.block(Vector3(8.7, -0.086, -6), Vector3(12.1, 0.14, 5.55), Color("82715d"))
	_field(-2.45, 2.45, -8.45, 10.45, 28)
	_field(2.45, 14.45, -8.45, -3.55, 7)

	for edge in [
		[Vector2(-2.58, -8.45), Vector2(-2.58, 10.45)],
		[Vector2(2.58, -3.55), Vector2(2.58, 10.45)],
		[Vector2(-2.7, 10.58), Vector2(2.7, 10.58)],
		[Vector2(-2.7, -8.58), Vector2(14.70, -8.58)],
		[Vector2(2.45, -3.42), Vector2(14.70, -3.42)],
		[Vector2(14.58, -8.45), Vector2(14.58, -3.55)]]:
		var start: Vector2 = edge[0]
		var end: Vector2 = edge[1]
		var count := roundi(start.distance_to(end) / 0.43)
		var step := (end - start) / count
		for i in count:
			var p := start + (i + 0.5) * step
			_paver(p.x, p.y, 0.248 if step.x == 0 else step.x - 0.011,
				0.248 if step.y == 0 else step.y - 0.011,
				g.shade(Color("a59076"), g.rand(0.92, 1.03)))


func _field(left: float, right: float, back: float, front: float, rows: int) -> void:
	const COLOURS = ["c3af90", "bfad94", "b9a589", "c9b699", "b9a98f", "c4b198"]
	var width := (front - back) / rows
	for row in rows:
		var x := left
		while x < right - 0.02:
			var length: float = g.rand(0.83, 1.45)
			if is_equal_approx(x, left) and row % 2:
				length *= 0.59
			if right - x - length < 0.51:
				length = right - x
			var colour := Color(COLOURS[g.rng.randi_range(0, COLOURS.size() - 1)])
			_paver(x + length / 2.0, back + (row + 0.5) * width,
				length - 0.009, width - 0.010, colour)
			x += length


func _paver(x: float, z: float, length: float, width: float, colour: Color) -> void:
	var c := Vector3(x, g.rand(-0.003, -0.0005), z)
	var u := Vector3(length / 2, 0, 0)
	var v := Vector3(0, 0, width / 2)
	var cut := Vector3(0.008, 0, 0.008)
	var a := c - u - v + cut
	var b := c - u + v + Vector3(cut.x, 0, -cut.z)
	var d := c + u - v + Vector3(-cut.x, 0, cut.z)
	var e := c + u + v - cut
	g.quad(a, b, e, d, colour)
	var outer := [c - u - v, c - u + v, c + u + v, c + u - v]
	var inner := [a, b, e, d]
	for i in 4:
		var j := (i + 1) % 4
		g.quad(outer[i] + Vector3.DOWN * 0.018, outer[j] + Vector3.DOWN * 0.018,
			inner[j], inner[i], g.shade(colour, 0.91), g.STONE, 0.24)
