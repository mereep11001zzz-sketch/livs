extends Node3D
## Only visible during an explicitly requested --dummy engineering run.


func setup(id: String) -> void:
	var body := MeshInstance3D.new()
	var capsule := CapsuleMesh.new()
	capsule.radius = 0.265
	capsule.height = 1.68
	body.mesh = capsule
	body.position.y = 0.84
	var paint := StandardMaterial3D.new()
	paint.albedo_color = Color("45696f") if id == "M01" else Color("b3613f")
	body.material_override = paint
	add_child(body)

	var mark := MeshInstance3D.new()
	var wedge := PrismMesh.new()
	wedge.size = Vector3(0.19, 0.21, 0.105)
	mark.mesh = wedge
	mark.rotation.x = PI / 2
	mark.position = Vector3(0, 1.30, 0.28)
	add_child(mark)


func animate_step(_delta: float, _travel: Vector3, _facing: Vector3, _grounded: bool) -> void:
	pass
