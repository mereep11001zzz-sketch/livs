extends RefCounted
## Facades are described in local metres, facing positive local Z. All trim
## below head level stays outside the independently defined walking envelope.

const WOOD = Color("87553a")
const DARK = Color("68402b")
const OFF_WHITE = Color("e9d8ad")
const BRONZE = Color("614328")
const SUN = Color("da893e")
const TEAL = Color("407a76")

const Geometry = preload("res://lane/geometry.gd")
var g: Geometry
var origin: Vector3
var angle: float


func _at(x: float, y: float, z: float) -> Vector3:
	return origin + Vector3(x, y, z).rotated(Vector3.UP, angle)


func _part(x: float, y: float, z: float, width: float, height: float, depth: float,
		tone: Color, kind := 2, contrast := 0.05) -> void:
	g.block(_at(x, y, z), Vector3(width, height, depth), tone, kind, angle, contrast)


func build(geometry, at: Vector3, facing: float, length: float, side: bool) -> void:
	g = geometry
	origin = at
	angle = facing
	var tone := Color("dfb582") if not side else Color("dfcda9")
	_part(0, 2.25, -0.31, length, 4.6, 0.61, tone, g.PLASTER, 0.21)
	_part(0, 0.24, 0.017, length, 0.52, 0.11, Color("80684f"), g.STONE)
	for j in 2:
		var offset := -length * 0.5
		while offset < length * 0.5 - 0.01:
			var step: float = g.rand(0.52, 0.85)
			if offset + step > length * 0.5 - 0.27:
				step = length * 0.5 - offset
			_part(offset + step / 2, 0.117 + 0.242 * j, 0.070, step - 0.011, 0.233,
				g.rand(0.08, 0.14), g.shade(Color("bba585"), g.rand(0.85, 1.07)), g.STONE, 0.20)
			offset += step
	_part(0, 0.50, 0.08, length, 0.072, 0.15, Color("c5ad88"), g.STONE)
	_part(0, 3.37, 0.06, length, 0.15, 0.18, DARK)
	_part(0, 4.40, 0.14, length + 0.24, 0.16, 0.62, WOOD)
	_part(0, 4.50, 0.18, length + 0.35, 0.15, 0.72, Color("975234"), g.PLASTER)
	for i in range(ceili(length / 0.7)):
		_part(-length / 2 + 0.19 + i * 0.7, 4.24, 0.18, 0.11, 0.18, 0.48, DARK)
	var columns := 4 if side else 5
	for i in columns + 1:
		var x := length * (float(i) / columns - 0.5)
		_part(x, 2.22, 0.07, 0.17, 4.40, 0.18, WOOD)
		_part(x, 0.35, 0.08, 0.28, 0.70, 0.23, Color("b5a17f"), g.STONE)
	for i in columns:
		var x := length * ((i + 0.5) / columns - 0.5)
		if i == 1 or (i == 3 and not side):
			_door(x, TEAL if i == 1 else WOOD)
		else:
			_window(x, TEAL if (i == 0 or i == 3) else Color("965532"))
		for j in 4:
			_part(x + (j - 1.5) * 0.21, 3.81, 0.005, 0.15, 0.44, 0.05, DARK)
			_part(x + (j - 1.5) * 0.21, 3.80, 0.034, 0.117, 0.37, 0.027, Color("4c4338"))
		if i == 0 or (not side and i == 3):
			_awning(x, SUN if i == 0 else TEAL)


func _door(x: float, tint: Color) -> void:
	_part(x, 1.24, 0.097, 1.62, 2.48, 0.13, DARK)
	for i in 10:
		_part(x + (i - 4.5) * 0.138, 1.20, 0.155, 0.132, 2.28, 0.045,
			g.shade(tint, g.rand(0.94, 1.10)), g.WOOD, 0.28)
	for dx in [-0.36, 0.36]:
		for y in [0.28, 1.82, 2.15]:
			_part(x + dx, y, 0.174, 0.65, 0.095, 0.040, g.shade(tint, 0.8))
			for edge in [-0.26, 0.26]:
				_part(x + dx + edge, y, 0.201, 0.026, 0.026, 0.015, BRONZE, g.METAL)
		_part(x + dx * 0.4, 1.10, 0.182, 0.038, 0.203, 0.068, BRONZE, g.METAL)
	_part(x, 2.52, 0.121, 1.90, 0.14, 0.19, WOOD)
	_part(x, 0.045, 0.135, 1.70, 0.09, 0.20, Color("af9374"), g.STONE)


func _window(x: float, tint: Color) -> void:
	_part(x, 1.785, 0.02, 1.56, 1.64, 0.12, DARK)
	_part(x, 1.785, 0.085, 1.38, 1.48, 0.033, Color("374749"), g.METAL)
	for dx in [-0.49, 0.49]:
		_part(x + dx, 1.81, 0.106, 0.50, 1.47, 0.078, g.shade(tint, 0.76))
		for j in 13:
			_part(x + dx, 1.24 + j * 0.095, 0.14, 0.414, 0.074, 0.051,
				g.shade(tint, g.rand(0.9, 1.08)))
		_part(x + dx * 1.52, 1.80, 0.127, 0.077, 1.55, 0.106, tint)
	_part(x, 1.79, 0.102, 0.049, 1.46, 0.03, DARK)
	_part(x, 1.81, 0.113, 0.60, 0.048, 0.034, WOOD)
	_part(x, 0.965, 0.105, 1.79, 0.123, 0.157, WOOD)
	_part(x, 2.65, 0.074, 1.79, 0.110, 0.150, WOOD)


func _awning(x: float, colour: Color) -> void:
	const HALF = 1.01
	for dx in [-HALF, HALF]:
		g.beam(_at(x + dx, 2.25, 0.08), _at(x + dx, 2.69, 0.88), 0.032, 0.026, DARK)
	g.beam(_at(x - HALF - 0.05, 2.69, 0.88), _at(x + HALF + 0.05, 2.69, 0.88),
		0.036, 0.036, DARK)
	for i in 32:
		for band in 9:
			var a := _fold(x, i, band)
			var b := _fold(x, i + 1, band)
			var c := _fold(x, i + 1, band + 1)
			var d := _fold(x, i, band + 1)
			var dye := OFF_WHITE if i in [1, 30] or band == 8 else colour
			g.quad(a, d, c, b, dye, g.CLOTH)
			g.quad(a, b, c, d, g.shade(dye, 0.88), g.CLOTH)


func _fold(x: float, i: int, band: int) -> Vector3:
	var u := i / 32.0
	var v := mini(band, 6) / 6.0
	var sag := sin(v * PI) * 0.065 + sin(u * PI) * 0.044
	var ripple := sin(u * TAU * 5) * 0.016 + cos(u * TAU * 9) * 0.008
	var drop := maxf(0, band - 6) / 3.0
	return _at(x + 2.02 * (u - 0.5), 3.12 - 0.39*v - sag + ripple - drop*0.245,
		0.02 + 0.91*v + drop*(ripple*2+0.038))
