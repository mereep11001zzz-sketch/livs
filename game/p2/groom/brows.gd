extends SceneTree
func _initialize():call_deferred("go")
func go():
    for sex in ["M","F","MX","FX"]:
        var a=load("res://actor.gd").new()
        root.add_child(a)
        a.setup(sex)
        var done=0
        for b in range(-4,5):
            for l in [-1.,0.,1.]:
                a.update_body({"Lid":l,"Brow":b*.25})
                for lod in 2:
                    if a.brow_meshes[lod]!=null:done+=1
        assert(done==54)
        print(sex," ",done,"/54")
        a.free()
    quit()
