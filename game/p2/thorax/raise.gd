extends SceneTree
func _initialize():call_deferred("go")
func go():
    var dest=OS.get_environment("LIVS_THORAX_OUT")
    for tag in ["M","F"]:
        var a=load("res://actor.gd").new()
        root.add_child(a)
        a.setup(tag)
        for lod in 2:
            a.far_view=bool(lod)
            a.set_layer(0)
            var f=FileAccess.open(dest.path_join(tag+str(lod)+".raw"),FileAccess.WRITE)
            for config in [{},{"RibDepth":-.25,"RibWidth":.5,"Pectoral":.75,"Chest":.5,"ChestWidth":-.75,"ChestHeight":.25,"ChestSet":.5,"ChestProfile":-.25,"Abdominal":.75,"Waist":-.25}]:
                a.update_body(config)
                var paths=[a.meshes[2].mesh.surface_get_arrays(0)[0],a.meshes[3].mesh.surface_get_arrays(0)[0],a.meshes[4].mesh.surface_get_arrays(0)[0]]
                for j in 11:
                    a.pose(0.,0.,j/10.,0.,0.,0.,0.,0.)
                    var tr=a.transforms()
                    var verts=PackedVector3Array()
                    for k in a.orig[lod].size():verts.append(a.deform(k,tr))
                    f.store_buffer(verts.to_byte_array())
                    for i in [2,3,4]:
                        var points=PackedVector3Array()
                        for k in paths[i-2].size():
                            var q=Vector3.ZERO
                            for n in range(4*k,4*k+4):
                                q+=(tr[a.idx[i][n]]*paths[i-2][k])*a.wts[i][n]
                            points.append(q)
                        f.store_buffer(points.to_byte_array())
            f.close()
        a.free()
    quit()
