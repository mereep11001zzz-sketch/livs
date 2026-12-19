extends SceneTree

func _initialize():
    call_deferred("test")

func test():
    for name in ["pip","bend","vase"]:
        var item = load("res://"+name+".glb").instantiate()
        root.add_child(item)
        item.print_tree_pretty()
        var anim = item.find_children("*","AnimationPlayer")
        if anim:
            print(anim[0].get_animation_list())
        for sk in item.find_children("*","Skeleton3D"):
            for i in sk.get_bone_count():
                print(i,sk.get_bone_name(i),sk.get_bone_pose(i))
        for mesh in item.find_children("*","MeshInstance3D"):
            print(mesh.get_aabb(),mesh.skeleton,mesh.skin)
    quit()
