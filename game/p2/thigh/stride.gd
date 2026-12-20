extends SceneTree
func _initialize():call_deferred("go")
func go():
    var folder=OS.get_environment("LIVS_THIGH")
    var dump=load("res://thigh_probe.gd")
    var profiles=[{},{"Quadriceps":1},{"Quadriceps":-1},{"Fat":1},{"Fat":-1},{"Distribution":1,"Fat":-0.75},{"Pelvis":-1},{"Pelvis":1},{"Femur":1},{"Femur":-1},{"Quadriceps":1,"Fat":1,"Femur":1,"Pelvis":0.5},{"Quadriceps":-1,"Fat":-1,"Distribution":1,"Pelvis":-0.75,"Femur":-1},{"Fat":-0.5,"ArmShare":1,"Distribution":0.75,"Quadriceps":0.75},{"Glute":1,"Fat":0.25,"Quadriceps":0.25,"PelvisDepth":0.75,"Shin":1}]
    var log=FileAccess.open(folder.path_join("models.jsonl"),FileAccess.WRITE)
    for sex in ["M","F"]:
        var a=load("res://actor.gd").new()
        root.add_child(a)
        a.setup(sex)
        for i in [0,10,11]:
            a.update_body(profiles[i])
            for lod in 2:
                a.far_view=bool(lod)
                a.set_layer(3)
                var stride=load("res://stride.gd").new()
                for step in 74:
                    stride.tick(1./30.,step<38,false)
                    if step%3!=0 and step<64:continue
                    a.pose(stride.signal_arm,clampf((step-63)*.1,0.,1.),0.,0.,0.,0.,0.,0.,null,0.,0.,stride)
                    var tag=sex+str(lod)
                    var stem=tag+"-"+str(i)+"-"+str(step)
                    dump.produce(a,folder,stem)
                    log.store_line(JSON.stringify({"stem":stem,"rig":tag,"profile":i,"step":step,"allocation":a.allocation[lod]}))
                    log.flush()
        print("finished ",sex)
        a.free()
    quit()
