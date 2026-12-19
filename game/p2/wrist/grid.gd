extends SceneTree
func _initialize():call_deferred("go")
func go():
    var f=FileAccess.open(OS.get_environment("LIVS_WRIST").path_join("grid.csv"),FileAccess.WRITE)
    f.store_line("model,yaw,proximal,distal,width,area0,area1,hits,depth,capacity,bend,height")
    for sex in ["M","F"]:
        var a=load("res://actor.gd").new()
        root.add_child(a)
        a.setup(sex)
        a.position.z=.08
        for y in [.0,.08,.12,.16,.2,.24,.28,.32,.36,.40]:
            for base in [-.25,0.,.25,.5,.75,1.]:
                for tip in [0.,.25,.5,.75,1.]:
                    if base+tip>1.2:continue
                    if y==0. and (base!=0 or tip!=0):continue
                    a.yaw=y
                    a.proximal=base
                    a.distal=tip
                    a.update_body({})
                    for w in [0]:
                        var obj=Vector3(.255,1.07,.355)
                        a.move_hand(obj,1.)
                        var c=a.contacts(obj,Vector3(.016,.018,.0425))
                        var hand=a.pivot("HandL")
                        var bend=rad_to_deg((hand.origin-a.pivot("ForeL").origin).angle_to(a.pivot("Digit2L").origin-hand.origin))
                        f.store_csv_line(PackedStringArray([sex,y,base,tip,w,a.patch[0],a.patch[1],c[1],maxf(a.compression[0],a.compression[1]),a.friction_capacity(.45),bend,hand.origin.y]))
            f.flush()
        a.free()
    f.close()
    quit()
