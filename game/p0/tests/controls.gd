extends SceneTree
func _initialize():
    call_deferred("test")

func test():
    for name in ["SimpleSkin","AnimatedTriangle"]:
        var item = load("res://"+name+".gltf").instantiate()
        root.add_child(item)
        var skins = item.find_children("*","Skeleton3D")
        var player = item.find_children("*","AnimationPlayer")[0]
        var anim = player.get_animation_list()[0]
        print(name," skeletons=",skins.size()," clip=",anim)
        if name == "SimpleSkin":
            var obj = item.find_children("*","MeshInstance3D")[0]
            if skins.size()!=1 or obj.skin==null or skins[0].get_bone_count()!=2:
                quit(1)
                return
            print("SKIN_OK joints=2 binds=",obj.skin.get_bind_count())
        else:
            var mesh = item.find_children("*","MeshInstance3D")[0]
            player.play(anim)
            player.advance(0)
            var start = mesh.global_transform.basis
            player.advance(player.get_animation(anim).length*.5)
            var mid = mesh.global_transform.basis
            if not skins.is_empty() or start.is_equal_approx(mid):
                quit(1)
                return
            print("ANIMATION_OK ",start," -> ",mid)
        item.free()
    quit()
