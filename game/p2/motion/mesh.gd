extends SceneTree
func _initialize():
    call_deferred("go")
func go():
    var samples=10
    for sex in ["M","F"]:
        var a=load("res://actor.gd").new()
        root.add_child(a)
        a.setup(sex)
        a.position.z=.08
        a.pose(0,0,0,0,0,0,0,0)
        for lod in 2:
            a.far_view=bool(lod)
            a.set_layer(0)
            var f=FileAccess.open(OS.get_environment("LIVS_MESH_OUT").path_join(sex+str(lod)+".raw"),FileAccess.WRITE)
            var faces=a.library[sex][1+lod][0][Mesh.ARRAY_INDEX]
            f.store_32(faces.size())
            f.store_buffer(faces.to_byte_array())
            f.store_32(a.orig[lod].size())
            for step in range(1+6*samples):
                var v0=[0.,0.,0.,0.,0.,0.,0.,0.]
                if step>0:
                    var op=floori((step-1)/float(samples))
                    var value=float(1+(step-1)%samples)/samples
                    if op==5:v0[0]=-value
                    else:v0[op]=value
                a.callv("pose",v0)
                var tr=a.transforms()
                var v=PackedVector3Array()
                for j in a.orig[lod].size():v.append(a.to_global(a.deform(j,tr)))
                f.store_32(step)
                f.store_buffer(v.to_byte_array())
            f.close()
        a.free()
    quit()
