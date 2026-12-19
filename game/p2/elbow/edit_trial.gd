extends SceneTree
func _initialize():call_deferred("test")
func test():
    for tag in ["M","F"]:
        var a=load("res://actor.gd").new()
        root.add_child(a)
        a.setup(tag)
        a.position.z=.08
        for lod in 2:
            a.far_view=bool(lod)
            a.set_layer(0)
            var dest=OS.get_environment("LIVS_ELBOW_TEST")
            var f=FileAccess.open(dest.path_join(tag+str(lod)+".raw"),FileAccess.WRITE)
            for step in [0,25,74]:
                var object=Vector3(.255,1.07,.355)
                if step==74:object+=Vector3(-.062,.095,.042)
                a.move_hand(object,minf(1.,step*.02))
                var tr=a.transforms()
                var points=PackedVector3Array()
                for j in a.orig[lod].size():points.append(a.to_global(a.deform(j,tr)))
                f.store_buffer(points.to_byte_array())
            f.close()
        a.free()
    quit()
