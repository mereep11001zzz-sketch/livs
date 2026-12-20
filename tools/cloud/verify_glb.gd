extends SceneTree

func _initialize() -> void:
    var packed := load("res://sample.glb") as PackedScene
    if packed == null:
        quit(2)
        return
    var asset := packed.instantiate()
    var body := asset.find_child("HollowCup", true, false) as MeshInstance3D
    var handle := asset.find_child("Handle", true, false) as MeshInstance3D
    if body == null or handle == null or body.mesh == null or handle.mesh == null:
        asset.free()
        quit(3)
        return
    var bounds := body.get_aabb()
    if absf(bounds.size.y - 0.16) > 0.001 or absf(bounds.position.y) > 0.001:
        push_error("Cup scale or floor origin is incorrect: %s" % bounds)
        asset.free()
        quit(4)
        return
    asset.free()
    print("LIVS_FIXTURE_PASS")
    quit(0)
