extends SceneTree

func _find(node: Node, type_name: String) -> Node:
    if node.is_class(type_name):
        return node
    for child in node.get_children():
        var match_node := _find(child, type_name)
        if match_node != null:
            return match_node
    return null

func _initialize() -> void:
    var scene := load("res://asset.glb") as PackedScene
    if scene == null:
        quit(2)
        return
    var fixture := scene.instantiate()
    var skeleton := _find(fixture, "Skeleton3D") as Skeleton3D
    var player := _find(fixture, "AnimationPlayer") as AnimationPlayer
    var surface := _find(fixture, "MeshInstance3D") as MeshInstance3D
    var valid := false
    if skeleton != null and player != null and surface != null:
        var base := skeleton.find_bone("Base")
        var tip := skeleton.find_bone("Tip")
        var mat := surface.get_active_material(0) as StandardMaterial3D
        valid = base >= 0 and tip >= 0 and skeleton.get_bone_parent(tip) == base
        valid = valid and not player.get_animation_list().is_empty()
        valid = valid and mat != null and absf(mat.roughness - 0.42) < 0.001 and absf(mat.metallic) < 0.001
        valid = valid and mat.albedo_color.is_equal_approx(Color.html("#6295ac"))
    fixture.free()
    if valid:
        print("LIVS_MCP_GODOT_PASS")
    quit(0 if valid else 3)
