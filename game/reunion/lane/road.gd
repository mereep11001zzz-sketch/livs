extends Node3D
## The road and the high corner wall are the geometric test fixture.
## All other architecture is placed around that same fixture.

const Geo = preload("res://lane/geometry.gd")
const Paving = preload("res://lane/paving.gd")
const Facade = preload("res://lane/facade.gd")
const Garden = preload("res://lane/garden.gd")
const SOLID = 1
const OCCLUDER = 4
const CAMERA_ONLY = 8
const WOOD = Color("885738")
const PALE = Color("e7d4a0")

var g := Geo.new()
var sun_direction: Vector3


func _ready() -> void:
	# Keep the collision floor perfectly planar under the entire enclosed L.
	# Large finite floor boxes gave occasional 13 mm penetrations near the bend.
	var ground := StaticBody3D.new()
	ground.collision_layer = SOLID
	var ground_shape := CollisionShape3D.new()
	var plane := WorldBoundaryShape3D.new()
	plane.plane = Plane(Vector3.UP, 0.0)
	ground_shape.shape = plane
	ground.add_child(ground_shape)
	add_child(ground)
	_fixture(Vector3(0.60, 1, 20), Vector3(-3, 0.5, 1))
	_fixture(Vector3(18, 1, 0.60), Vector3(6, 0.5, -9))
	_fixture(Vector3(0.60, 1, 6), Vector3(15, 0.5, -6))
	_fixture(Vector3(6, 1, 0.60), Vector3(0, 0.5, 11))
	_fixture(Vector3(12, 4.8, 14.3), Vector3(8.7, 2.4, 3.85), true)
	# Decorative trees and markers stand beyond the low wall. Keep the
	# orbit in front of them, without extending the actual walking surface.
	_camera_edge(Vector3(-3.17,2.5,1.0), Vector3(0.12,8,21))
	_camera_edge(Vector3(15.14,2.5,1.0), Vector3(0.12,8,21))
	_camera_edge(Vector3(14.9,2.5,-3.24), Vector3(0.55,8,0.12))
	_camera_edge(Vector3(6,2.5,-9.18), Vector3(19,8,0.12))
	_camera_edge(Vector3(6,2.5,11.18), Vector3(19,8,0.12))
	_light()
	_paint()


func _camera_edge(at: Vector3, dimensions: Vector3) -> void:
	var body := StaticBody3D.new()
	body.collision_layer = CAMERA_ONLY
	body.collision_mask = 0
	body.position = at
	var hit := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = dimensions
	hit.shape = box
	body.add_child(hit)
	add_child(body)


func _fixture(dimensions: Vector3, at: Vector3, high := false) -> void:
	var body := StaticBody3D.new()
	body.collision_layer = SOLID | (OCCLUDER if high else 0)
	body.position = at
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = dimensions
	shape.shape = box
	body.add_child(shape)
	add_child(body)


func _light() -> void:
	var setup := WorldEnvironment.new()
	var env := Environment.new()
	var sky_texture := Sky.new()
	var sky_material := ShaderMaterial.new()
	sky_material.shader = preload("res://lane/sky.gdshader")
	sky_texture.sky_material = sky_material
	env.sky = sky_texture
	env.background_mode = Environment.BG_SKY
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("d9e5ed")
	env.ambient_light_energy = 0.54
	env.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	env.fog_enabled = true
	env.fog_density = 0.0055
	env.fog_light_color = Color("d7e5e2")
	env.fog_sky_affect = 0.0
	setup.environment = env
	add_child(setup)
	var light := DirectionalLight3D.new()
	light.light_color = Color("ffe7cc")
	light.light_energy = 0.61
	light.rotation_degrees = Vector3(-51, -18, 0)
	light.shadow_enabled = true
	light.shadow_bias = 0.08
	light.shadow_normal_bias = 0.92
	light.shadow_opacity = 0.85
	light.directional_shadow_blend_splits = true
	light.directional_shadow_max_distance = 25
	add_child(light)
	sun_direction = light.global_basis.z
	var fill := DirectionalLight3D.new()
	fill.light_color = Color("c6deff")
	fill.light_energy = 0.21
	fill.rotation_degrees = Vector3(-22, 152, 0)
	add_child(fill)


func _paint() -> void:
	_horizon()
	Paving.new().build(g)
	g.finish(self, "Paving")
	Facade.new().build(g, Vector3(2.925,0,3.78), -PI/2, 13.67, false)
	Facade.new().build(g, Vector3(8.85,0,-3.075), PI, 11.88, true)
	g.block(Vector3(3.18,2.24,-2.87), Vector3(0.72,4.48,0.72), Color("dfb582"), g.PLASTER)
	g.finish(self, "Facades")
	_bank(Vector2(-2.91,-8.89), Vector2(-2.91,10.91))
	_bank(Vector2(-2.89,-8.91), Vector2(14.91,-8.91))
	_bank(Vector2(14.91,-8.91), Vector2(14.91,-3.08))
	_bank(Vector2(-2.91,10.91), Vector2(2.91,10.91))
	g.finish(self, "Parapet")
	_marker(Vector3(0.05,0,-9.40), 0, Color("ca7933"))
	_marker(Vector3(-0.52,0,11.43), PI, Color("357c79"))
	_marker(Vector3(15.28,0,-6.20), -PI/2, Color("9c5d39"))
	g.finish(self, "Banners")
	Garden.new().build(g, self)


func _horizon() -> void:
	preload("res://lane/ridges.gd").new().build(self)
	g.block(Vector3(0,-2.3,0), Vector3(132,0.4,132), Color("47593a"),g.FLAT)
	g.finish(self, "Meadow", false)


func _bank(start: Vector2, end: Vector2) -> void:
	var distance := start.distance_to(end)
	var forward := (end-start).normalized()
	var yaw := -forward.angle()
	var base := Vector3(start.x,0,start.y)
	var axis := Vector3(forward.x,0,forward.y)
	var count := ceili(distance / 2.4)
	var width := distance / count
	g.block(base + axis * distance/2 + Vector3.UP * 0.22,
		Vector3(distance,0.47,0.32), Color("7c6c56"),g.STONE,yaw)
	for j in 2:
		var x := 0.0
		while x < distance - 0.02:
			var stride := g.rand(0.40,0.80)
			if distance - x - stride < 0.26:
				stride = distance - x
			var c := base + axis * (x + stride * 0.5) + Vector3.UP * (0.11 + 0.227*j)
			g.block(c,Vector3(stride-0.01,0.217,g.rand(0.34,0.38)),
				g.shade(Color("af9b80"),g.rand(0.87,1.08)), g.STONE,yaw,0.19)
			x += stride
	for i in count + 1:
		var p := base + axis * (i * width)
		g.block(p + Vector3.UP * 0.68,Vector3(0.135,0.84,0.15),WOOD,g.WOOD,yaw)
		g.block(p + Vector3.UP * 1.06,Vector3(0.17,0.08,0.18),Color("664630"),g.WOOD,yaw)
		if i == count:
			continue
		for j in 3:
			g.block(p + axis * width * (j + 0.5) / 3 + Vector3.UP * 0.49,
				Vector3(width/3 - 0.01,0.095,0.41),Color("c1ad8c"),g.STONE,yaw)
		g.block(p + axis * width * 0.5 + Vector3.UP * 0.92,Vector3(width,0.104,0.115),
			WOOD, g.WOOD,yaw)


func _marker(at: Vector3, yaw: float, cloth: Color) -> void:
	var x := Vector3.RIGHT.rotated(Vector3.UP, yaw)
	var z := Vector3.BACK.rotated(Vector3.UP, yaw)
	var y := Vector3.UP
	for side in [-1,1]:
		g.block(at + 0.72 * side * x + 1.56*y,Vector3(0.115,3.12,0.115),WOOD,g.WOOD,yaw)
		g.block(at + 0.72 * side * x + 0.63*y,Vector3(0.28,1.26,0.28),Color("ad9a77"),g.STONE,yaw)
	g.block(at + y * 2.98,Vector3(1.98,0.13,0.12), WOOD,g.WOOD,yaw)
	for k in 20:
		for j in 10:
			var ring := []
			for corner in [Vector2i(0,0),Vector2i(1,0),Vector2i(1,1),Vector2i(0,1)]:
				var u: float = (k + corner.x) / 20.0
				var v: float = (j + corner.y) / 10.0
				var wave := 0.045*sin(20.0*u+v*0.8) + 0.064*cos(4*u + 1.4*v)
				ring.append(at + (u - 0.5) * 1.16 * x + (2.93 - 1.69*v) * y
					+ z * (0.09 + wave * (v + 0.15)))
			var dye := PALE if k == 1 or k == 18 or j == 8 else cloth
			g.quad(ring[0],ring[3],ring[2],ring[1],dye,g.CLOTH)
			g.quad(ring[0],ring[1],ring[2],ring[3],dye,g.CLOTH)
