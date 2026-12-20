extends RefCounted
## One surface per district of the road. All stone, wood, leaf and fabric
## details are vertex colours and procedural shading, with no external art.

enum { STONE, PLASTER, WOOD, CLOTH, LEAF, METAL, FLAT }

const UP = Vector3.UP
const X = Vector3.RIGHT
const Z = Vector3.BACK
const Finish = preload("res://lane/surface.gdshader")

var rng := RandomNumberGenerator.new()
var _mat := ShaderMaterial.new()
var _tool := SurfaceTool.new()
var _vertices := 0


func _init() -> void:
	rng.seed = 345615
	_mat.shader = Finish
	_tool.begin(Mesh.PRIMITIVE_TRIANGLES)


func rand(a: float, b: float) -> float:
	return rng.randf_range(a, b)


func shade(colour: Color, amount: float) -> Color:
	return Color(colour.r * amount, colour.g * amount, colour.b * amount, 1)


func _vertex(p: Vector3, n: Vector3, c: Color, uv: Vector2, kind: int, light: float) -> void:
	_tool.set_color(c)
	_tool.set_normal(n)
	_tool.set_uv(uv)
	_tool.set_uv2(Vector2(kind, light))
	_tool.add_vertex(p)
	_vertices += 1


func tri(a: Vector3, b: Vector3, c: Vector3, colour: Color, kind: int,
		s1 := 1.0, s2 := 1.0, s3 := 1.0) -> void:
	var n := (b - a).cross(c - a).normalized()
	_vertex(a, n, colour, Vector2(a.x, a.z), kind, s1)
	_vertex(c, n, colour, Vector2(c.x, c.z), kind, s3)
	_vertex(b, n, colour, Vector2(b.x, b.z), kind, s2)


func foliage(a: Vector3, b: Vector3, c: Vector3, centre: Vector3, span: Vector3,
		colour: Color, low: float, mid: float, high: float) -> void:
	var normal := (b - a).cross(c - a).normalized()
	for point in [a, c, b]:
		var outward: Vector3 = ((point - centre) / span).normalized()
		var n := (normal * 0.27 + outward * 0.73 + UP * 0.27).normalized()
		var shade_factor := low if point == a else (mid if point == b else high)
		_vertex(point, n, colour, Vector2(point.x, point.z), LEAF, shade_factor)


func quad(a: Vector3, b: Vector3, c: Vector3, d: Vector3, colour: Color,
		kind := STONE, contrast := 0.0) -> void:
	var u := b - a
	var v := d - a
	var n := u.cross(v).normalized()
	var wide := u.length()
	var high := v.length()
	var p := Vector2(a.x + a.y, a.z - a.y) + Vector2(10.31, 6.24) * rand(1, 6)
	var x := Vector2(wide, 0)
	var y := Vector2(0, high)
	if kind == WOOD and high > wide:
		x = Vector2(0, wide)
		y = Vector2(high, 0)
	_vertex(a, n, colour, p, kind, 1.0 - contrast)
	_vertex(c, n, colour, p + x + y, kind, 1.0)
	_vertex(b, n, colour, p + x, kind, 1.0 - contrast)
	_vertex(a, n, colour, p, kind, 1.0 - contrast)
	_vertex(d, n, colour, p + y, kind, 1.0)
	_vertex(c, n, colour, p + x + y, kind, 1.0)


func block(at: Vector3, size: Vector3, colour: Color, kind := STONE,
		rotate := 0.0, contrast := 0.04) -> void:
	var u := X.rotated(UP, rotate) * size.x * 0.5
	var v := UP * size.y * 0.5
	var w := Z.rotated(UP, rotate) * size.z * 0.5
	var a := at - u - v - w
	var b := at + u - v - w
	var c := at + u - v + w
	var d := at - u - v + w
	var rise := 2 * v
	quad(b, a, a + rise, b + rise, colour, kind, contrast)
	quad(c, b, b + rise, c + rise, colour, kind, contrast)
	quad(d, c, c + rise, d + rise, colour, kind, contrast)
	quad(a, d, d + rise, a + rise, colour, kind, contrast)
	quad(a + rise, d + rise, c + rise, b + rise, colour, kind)
	quad(a, b, c, d, colour, kind)


func beam(a: Vector3, b: Vector3, half_width: float, end_width: float,
		colour: Color, sides := 7, kind := WOOD) -> void:
	var axis := (b - a).normalized()
	var first := axis.cross(UP if absf(axis.y) < 0.9 else X).normalized()
	for i in sides:
		var n := first.rotated(axis, i * TAU / sides)
		var m := first.rotated(axis, (i + 1) * TAU / sides)
		quad(a + n * half_width, a + m * half_width, b + m * end_width,
			b + n * end_width, colour, kind, 0.09)
		if end_width > 0.01:
			tri(b, b + n * end_width, b + m * end_width, colour, kind)


func finish(parent: Node3D, label: String, shadow := true) -> void:
	if not _vertices:
		return
	var view := MeshInstance3D.new()
	view.name = label
	view.mesh = _tool.commit()
	view.material_override = _mat
	if not shadow:
		view.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(view)
	_vertices = 0
	_tool.clear()
	_tool.begin(Mesh.PRIMITIVE_TRIANGLES)
