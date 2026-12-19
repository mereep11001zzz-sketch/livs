extends SceneTree
var failed = false

func check(ok, message):
    if not ok:
        printerr("FAIL ", message)
        failed = true

func _initialize():
    call_deferred("test")

# Measure the same weighted vertex set on the moving limb, excluding revised ears.
func hand(mesh, sk, idx):
    var average = Vector3.ZERO
    var n = 0
    var skin = mesh.skin
    var bind = -1
    for i in skin.get_bind_count():
        if skin.get_bind_name(i) == sk.get_bone_name(idx) or skin.get_bind_bone(i) == idx:
            bind = i
    check(bind >= 0, "binding")
    for i in mesh.mesh.get_surface_count():
        var arr = mesh.mesh.surface_get_arrays(i)
        for j in arr[Mesh.ARRAY_VERTEX].size():
            var weight = 0.0
            for k in range(4*j,4*j+4):
                weight += arr[Mesh.ARRAY_WEIGHTS][k]
                if arr[Mesh.ARRAY_BONES][k] == bind and arr[Mesh.ARRAY_WEIGHTS][k] > 0.99:
                    average += arr[Mesh.ARRAY_VERTEX][j]
                    n += 1
            check(abs(weight-1) < 0.001, "weights")
    check(n > 0, "hand")
    return sk.get_bone_global_pose(idx) * (skin.get_bind_pose(bind) * (average/maxi(n,1)))

func test():
    for name in ["pip","bend"]:
        var item = load("res://"+name+".glb").instantiate()
        root.add_child(item)
        var sk = item.find_children("*","Skeleton3D")[0]
        var mesh = item.find_children("*","MeshInstance3D")[0]
        var idx = sk.find_bone("Arm2")
        var size = mesh.get_aabb().size
        check(sk.get_bone_count()==6 and idx>=0 and mesh.get_node(mesh.skeleton)==sk,"rig")
        check(abs(size.y-1.779)<.001, "scale")
        var rest = hand(mesh,sk,idx)
        var anim = item.find_children("*","AnimationPlayer")
        var mid
        if name == "pip":
            check(anim.is_empty(),"control must be unanimated")
            var q = sk.get_bone_pose_rotation(idx)
            sk.set_bone_pose_rotation(idx,q*Quaternion(Vector3.RIGHT,.7))
            mid = hand(mesh,sk,idx)
            sk.set_bone_pose_rotation(idx,q)
        else:
            var player = anim[0]
            check(abs(player.get_animation("Bend").length-2)<.001,"length")
            player.play("Bend")
            player.advance(0)
            check(hand(mesh,sk,idx).distance_to(rest)<.001,"start")
            player.advance(1.0)
            mid = hand(mesh,sk,idx)
            player.advance(1.0)
        var end = hand(mesh,sk,idx)
        check(mid.distance_to(rest)>.1 and end.distance_to(rest)<.001,"deform and reset")
        print("SAMPLE ", name," size=",size," start=",rest," mid=",mid," end=",end)
        item.free()
    var vase = load("res://vase.glb").instantiate()
    check(abs(vase.get_child(0).get_aabb().size.y-.815)<.001,"prop")
    vase.free()
    quit(int(failed))
