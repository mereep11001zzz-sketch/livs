extends SceneTree
# 30 Hz, matching the test room, with temporal oversampling during approach.
const PROFILES=[{},{"Hand":1.0},{"Digits":1.0},{"Hand":.75,"Digits":-.75},{"Wrist":-1.,"UpperArm":-.75,"Forearm":-.75,"Hand":-.75,"Digits":.5},{"Wrist":1.,"Shoulders":1.,"UpperArm":1.,"Forearm":1.,"Hand":-.5},{"Wrist":.5,"Forearm":-.25,"Shin":.25,"Digits":-.25,"Hand":-.5,"UpperArm":.75},{"Wrist":-.5,"Forearm":.5,"UpperArm":-.25,"Hand":-.25,"Digits":.75,"Shoulders":-.5},{"UpperArm":-1.,"Forearm":-1.,"Shoulders":-1.,"Height":1.}]
func _initialize():call_deferred("run")
func run():
    var quick=OS.get_environment("LIVS_WRIST_QUICK")=="1"
    var dest=OS.get_environment("LIVS_WRIST")
    var f=FileAccess.open(dest.path_join("landmarks.csv"),FileAccess.WRITE)
    f.store_line("model,lod,profile,step,sx,sy,sz,ex,ey,ez,wx,wy,wz,bx,by,bz")
    for tag in ["M","F"]:
        var a=load("res://actor.gd").new()
        root.add_child(a)
        a.setup(tag)
        a.position.z=.08
        for lod in (1 if quick else 2):
            a.far_view=bool(lod)
            a.set_layer(0)
            for profile in ([0,4,5] if quick else range(PROFILES.size())):
                a.update_body(PROFILES[profile])
                a.pose(0,0,0,0,0,0,0,0)
                for step in range(75):
                    if step%5 and not step in [16,18,19,21,22,23,24,43,48,49,74]:continue
                    var object=Vector3(.255,1.07,.355)+Vector3(-.062,.095,.042)*smoothstep(0.,1.,(step-50.)/24.)
                    a.move_hand(object,minf(1.,step*.02))
                    var row=[tag,lod,profile,step]
                    for n in ["ArmL","ForeL","HandL"]:
                        var v=a.to_global(a.pivot(n).origin)
                        row.append_array([v.x,v.y,v.z])
                    row.append_array([object.x,object.y,object.z])
                    f.store_csv_line(PackedStringArray(row))
        a.free()
    f.close()
    quit()
