extends SceneTree
func _initialize():
    call_deferred("go")
func go():
    var half=Vector3(.016,.018,.0425)
    var home=Vector3(.255,1.07,.355)
    for sex in ["M","F","MX","FX"]:
        var a=load("res://actor.gd").new()
        root.add_child(a)
        a.setup(sex)
        a.position.z=.08
        a.pose(0,0,0,0,0,0,0,0)
        for opt in [{},{"Hand":1.},{"Digits":1.},{"Hand":-1.,"Digits":-1.},{"Hand":1.,"Digits":1.},{"Height":1.},{"Height":-1.},{"Hand":.75,"Digits":-.75}]:
            a.update_body(opt)
            for lod in 2:
                a.far_view=bool(lod)
                a.set_layer(0)
                var failed=[]
                var log=[]
                for step in range(0,81):
                    var t=minf(1.,step*.02)
                    var target=home+Vector3(-.062,.095,.042)*maxf(0.,(step-50.)/30.)
                    a.move_hand(target,t)
                    var c=a.contacts(target,half)
                    if c[1] or (t==1 and (not a.opposition_ok or a.friction_capacity(.45)<.3924)):failed.append(step)
                    if step==50:log=[c.slice(0,2),a.patch,a.compression]
                print(sex,lod,opt," area ",log[1]," bad ",failed)
        a.free()
    quit()
