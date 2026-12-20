extends RefCounted
## Seeded silhouettes, branch structure and small foliage made for this lane.

const Geometry = preload("res://lane/geometry.gd")
var g: Geometry


func build(geometry, parent: Node3D) -> void:
	g = geometry
	var trees := [
		[Vector3(-4.1,0,-6.8), 1.1, "808c49"], [Vector3(-6.0,0,1.3), 1.0, "709361"],
		[Vector3(-5.6,0,8.8), 1.08, "637f53"], [Vector3(2.6,0,12.7), 1.03, "89994f"],
		[Vector3(-1.8,0,-12.4), 1.28, "638851"], [Vector3(8.2,0,-10.5), 0.92, "7c994d"],
		[Vector3(16.5,0,-5.2), 1.25, "678756"]]
	for data in trees:
		_tree(data[0], data[1], Color(data[2]))
		g.finish(parent, "Crown%02d" % trees.find(data))
	for i in 54:
		var p: Vector3
		if i < 22:
			p = Vector3(-4.08, 0, -9 + i * 0.96)
		elif i < 44:
			p = Vector3(-3 + (i - 22) * 0.88, 0, -10.18)
		else:
			p = Vector3(16.02, 0, -9 + (i - 44) * 0.70)
		if i % 5 == 3:
			continue
		_clump(p + Vector3.UP * g.rand(0.1,0.8), Vector3(0.89,0.76,0.89),
			g.shade(Color("57774a"),g.rand(0.82,1.16)), 9)
	g.finish(parent, "Hedge")
	for i in 150:
		var at: Vector3
		if i < 58:
			at = Vector3(-2.67, 0, g.rand(-8.6, 10.6))
		elif i < 95:
			at = Vector3(g.rand(-2.68,14.52), 0, -8.66)
		elif i < 117:
			at = Vector3(g.rand(-2.66,2.66), 0, 10.65)
		elif i < 134:
			at = Vector3(g.rand(2.8,14.62), 0, -3.34)
		else:
			at = Vector3(2.675, 0, g.rand(-3.25,10.6))
		_tuft(at, g.rand(0.055, 0.19))
	g.finish(parent, "Sprouts")
	for i in 26:
		var p := Vector3(-2.92, 0.54, g.rand(-8.60, 10.6)) if i < 13 else Vector3(
			g.rand(-2.68, 14.52), 0.54, -8.93)
		_flowering(p, Color("efb049") if i%3 else Color("e5d0ec"))
	g.finish(parent, "Garden")
	_tree_line(parent)


func _tree_line(parent: Node3D) -> void:
	# Keep sight lines open; the far woodland breaks the valley silhouette.
	for i in 99:
		var a := i * TAU / 99.0 + g.rand(-0.016,0.016)
		if sin(a*6+0.7) < -0.55:
			continue
		var distance := g.rand(18.0,27.0)
		var at := Vector3(sin(a)*distance,-2.1,cos(a)*distance)
		var tint: Color = g.shade(Color("3d5a45"),g.rand(0.63,1.03))
		var size := g.rand(0.52,1.13)
		if i%4 == 0:
			_clump(at + Vector3.UP * (2.5*size),Vector3(0.88,2.50,0.78)*size,tint,8)
		else:
			_clump(at + Vector3.UP * (2.0*size),Vector3(1.9,1.9,1.8)*size,tint,8)
			_clump(at + Vector3(1.43,1.3,0.3)*size,Vector3(1.3,1.33,1.51)*size,tint,6)
	g.finish(parent, "DistantTrees", false)


func _tree(at: Vector3, scale: float, tone: Color) -> void:
	const BARK = Color("73503a")
	var knot := at + Vector3(g.rand(-0.25, 0.21), 1.85, g.rand(-0.3,0.32)) * scale
	g.beam(at + Vector3.DOWN * 0.10, knot, 0.26 * scale, 0.175 * scale, BARK, 10)
	for i in 7:
		var angle := i * TAU / 7 + g.rand(-0.28, 0.28)
		var direction := Vector3(sin(angle), 0, cos(angle))
		var elbow := knot + (direction * g.rand(0.46, 0.89) + Vector3.UP * g.rand(0.44, 1.15)) * scale
		var crown := elbow + (direction * g.rand(0.55, 1.2) + Vector3.UP * g.rand(0.38,1.07)) * scale
		g.beam(knot, elbow, 0.119 * scale, 0.089 * scale, BARK)
		g.beam(elbow, crown, 0.094 * scale, 0.052 * scale, BARK)
		for j in 3:
			var twig := direction.rotated(Vector3.UP, j * 2.2)
			var c := crown + (twig * 0.68 + Vector3.UP * g.rand(0.06, 0.56)) * scale
			g.beam(crown, c, 0.05 * scale, 0.013 * scale, BARK, 5)
			var tint: Color = g.shade(tone, g.rand(0.82,1.12))
			_clump(c, Vector3(0.98,0.73,1.07) * scale, tint, 7)
			for u in 10:
				var arm := direction.rotated(Vector3.UP, 0.88 * u) * scale
				_spray(c + arm * 0.83 + Vector3.UP * g.rand(-0.45,0.48), arm * 0.33, tint)
	_clump(knot + Vector3.UP * 2.79 * scale, Vector3(1.90,1.39,1.87)*scale,
		g.shade(tone,1.1), 11)


func _clump(at: Vector3, span: Vector3, tint: Color, n: int) -> void:
	var top := at + Vector3.UP * span.y
	var bottom := at + Vector3.DOWN * span.y
	var last: Array[Vector3] = []
	for j in 3:
		var ring: Array[Vector3] = []
		for i in n:
			var yaw := (i + 0.3 * j + g.rand(-0.14,0.14)) * TAU / n
			var radius: float = (1.0 if j == 1 else 0.74) * g.rand(0.84,1.13)
			ring.append(at + Vector3(sin(yaw) * radius, (j-1)*0.69 + g.rand(-0.2,0.2),
				cos(yaw) * radius) * span)
		for i in n:
			var k := (i + 1) % n
			var tone: Color = g.shade(tint, g.rand(0.94,1.07))
			if j == 0:
				g.foliage(bottom, ring[k], ring[i], at, span, tone, 0.51, 0.70, 0.70)
			else:
				g.foliage(last[i], last[k], ring[k], at, span, tone, 0.64+0.11*j, 0.62+0.14*j, 0.74+0.16*j)
				g.foliage(last[i], ring[k], ring[i], at, span, tint, 0.64+0.11*j, 0.74+0.16*j, 0.74+0.17*j)
			if j == 2:
				g.foliage(top, ring[i], ring[k], at, span, tone, 1.22, 1.05, 1.04)
		last = ring


func _spray(root: Vector3, axis: Vector3, tone: Color) -> void:
	for i in 5:
		var step := axis.rotated(Vector3.UP, (i-2)*0.42)
		var tip := root + step + Vector3.UP * (g.rand(-0.55,0.60)*step.length())
		var base := root - 0.55 * step
		var flank := root + 0.39 * step + step.cross(Vector3.UP) * 0.19
		var tint: Color = g.shade(tone, g.rand(0.77,1.29))
		g.tri(base, tip, flank, tint, g.LEAF, 0.79,1.11,0.98)
		g.tri(base, flank, tip, tint, g.LEAF, 0.78,0.91,1.03)


func _tuft(at: Vector3, size: float) -> void:
	for i in 12:
		var axis := Vector3.RIGHT.rotated(Vector3.UP, g.rand(0, TAU))
		var width := axis.cross(Vector3.UP) * 0.012
		var base := at + axis * g.rand(0.005, 0.07)
		var tip := base + (axis * g.rand(0.18,0.7) + Vector3.UP * g.rand(0.62,1.36)) * size
		var leaf: Color = g.shade(Color("738047"), g.rand(0.74,1.1))
		g.tri(base - width, base + width, tip, leaf, g.LEAF, 0.6,0.6,1.24)
		g.tri(base + width, base - width, tip, leaf, g.LEAF, 0.6,0.6,1.24)


func _flowering(at: Vector3, colour: Color) -> void:
	for i in 5:
		var p := at + Vector3(g.rand(-0.18,0.18), g.rand(0.03,0.19), g.rand(-0.20,0.20))
		_clump(p, Vector3(0.19,0.145,0.18), g.shade(Color("506f48"),g.rand(0.87,1.18)),6)
		for j in 4:
			var bloom := p + Vector3(g.rand(-0.13,0.13),g.rand(0.20,0.37),g.rand(-0.12,0.12))
			g.beam(p,bloom,0.007,0.004,Color("75824f"),3,g.LEAF)
			_flower(bloom, colour, g.rand(0.038,0.065))
		for j in 7:
			var direction := Vector3.RIGHT.rotated(Vector3.UP, j*TAU/7)
			var axis := direction * g.rand(0.06,0.135)
			var tip := p + direction * 0.14 + Vector3.UP * g.rand(-0.02,0.09)
			_spray(tip, axis, g.shade(Color("678752"),g.rand(0.72,1.03)))


func _flower(at: Vector3, tint: Color, size: float) -> void:
	var up := Vector3(g.rand(-1.2,1.2),1.0,g.rand(-1.2,1.2)).normalized()
	var across := up.cross(Vector3.RIGHT).normalized()
	var colour := g.shade(tint, g.rand(0.85,1.05))
	for i in 6:
		var unit := across.rotated(up, TAU/6*i)
		var lateral := unit.cross(up)
		var tip := at + (unit + up*0.27)*size
		var a := at + (unit*0.76 + lateral * 0.39 + up*0.13)*size
		var b := at + (unit*0.76 - lateral * 0.39 + up*0.13)*size
		g.tri(at, a, tip,colour, g.LEAF,0.81,1.0,1.07)
		g.tri(at, tip, b,colour, g.LEAF,0.81,1.07,1.0)
		g.tri(at, tip, a,colour, g.LEAF,0.62,0.92,0.95)
		g.tri(at, b, tip,colour, g.LEAF,0.62,0.95,0.92)
	g.beam(at, at+up*(size*0.25), size*0.26, size*0.18,Color("d58b37"),5,g.LEAF)
