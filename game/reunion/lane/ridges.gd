extends RefCounted
## Distant terrain. Several overlapping ridgelines keep the horizon readable
## without adding a second traversable route or a setting beyond the trial.

const SEGMENTS = 220
const ROWS = 7
const TONES = [Color("819ba8"), Color("60868a"), Color("668160")]

var _mesh := SurfaceTool.new()
var _noise := FastNoiseLite.new()


func build(parent: Node3D) -> void:
	_mesh.begin(Mesh.PRIMITIVE_TRIANGLES)
	_noise.seed = 7381
	_noise.frequency = 0.54
	_noise.fractal_octaves = 4
	_noise.fractal_gain = 0.48
	for i in 3:
		_strip(i, [89.0, 60.0, 36.0][i])
	var hills := MeshInstance3D.new()
	var shader := ShaderMaterial.new()
	shader.shader = preload("res://lane/ridges.gdshader")
	hills.name = "Ridges"
	hills.mesh = _mesh.commit()
	hills.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	hills.material_override = shader
	parent.add_child(hills)


func _strip(index: int, radius: float) -> void:
	var previous: Array[Vector3] = []
	for j in ROWS+1:
		var t := j/float(ROWS)
		var row: Array[Vector3] = []
		for k in SEGMENTS:
			var a := k*TAU / SEGMENTS
			var dir := Vector2(sin(a),cos(a))
			var n := dir * 5.0 + Vector2(14 * index, 0)
			var ridge := 0.062 + 0.029*cos(5*a+index) + 0.015*sin(8*a-index*2)
			ridge += _noise.get_noise_2dv(n) * 0.063 + _noise.get_noise_2dv(n*4) * 0.014
			var summit := radius * ridge - index*0.66 + 0.85
			var terrain := _noise.get_noise_2dv(n*1.70 + dir*t*1.8)
			var d := radius * lerpf(1.0,0.60,t) + terrain * 2.46
			var h := lerpf(summit,-6.5,t) + sin(PI*t) * terrain * 2.6
			row.append(Vector3(dir.x*d,h,dir.y*d))
		if j > 0:
			for k in SEGMENTS:
				var q := (k+1) % SEGMENTS
				_face(previous[k], previous[q], row[q], index, t)
				_face(previous[k], row[q], row[k], index, t)
		previous = row


func _face(a: Vector3, b: Vector3, c: Vector3, layer: int, t: float) -> void:
	var normal := (b-a).cross(c-a).normalized()
	if normal.y < 0.0:
		normal = -normal
	_mesh.set_normal(normal)
	_mesh.set_color(TONES[layer])
	_mesh.set_uv(Vector2(layer,t))
	_mesh.add_vertex(a)
	_mesh.add_vertex(b)
	_mesh.add_vertex(c)
