extends SceneTree
func _initialize():call_deferred("go")
func go():
    var folder=OS.get_environment("LIVS_THIGH")
    var dump=load("res://thigh_probe.gd")
    var profiles=[{},{"Quadriceps":1},{"Quadriceps":-1},{"Fat":1},{"Fat":-1},{"Distribution":1,"Fat":-0.75},{"Pelvis":-1},{"Pelvis":1},{"Femur":1},{"Femur":-1},{"Quadriceps":1,"Fat":1,"Femur":1,"Pelvis":0.5},{"Quadriceps":-1,"Fat":-1,"Distribution":1,"Pelvis":-0.75,"Femur":-1},{"Fat":-0.5,"ArmShare":1,"Distribution":0.75,"Quadriceps":0.75},{"Glute":1,"Fat":0.25,"Quadriceps":0.25,"PelvisDepth":0.75,"Shin":1},{"PelvisDepth":-1,"PelvicHeight":1,"Quadriceps":1},{"PelvisDepth":1,"PelvicHeight":-1,"Pelvis":1},{"Pelvis":-1,"PelvisDepth":1,"PelvicHeight":1,"Femur":-1,"Fat":-1,"Distribution":1,"ArmShare":1}]
    var log=FileAccess.open(folder.path_join("models.jsonl"),FileAccess.WRITE)
    for sex in ["M","F"]:
        var a=load("res://actor.gd").new()
        root.add_child(a)
        a.setup(sex)
        for i in profiles.size():
            a.update_body(profiles[i])
            for lod in 2:
                a.far_view=bool(lod)
                a.set_layer(3)
                var steps=[[0,0]]
                if i in [0,1,2,4,10,11,14,15,16]:
                    steps+=[[0,.5],[0,1],[1,0],[-1,0]]
                for step in steps.size():
                    a.pose(steps[step][0],steps[step][1],0.,0.,0.,0.,0.,0.)
                    var tag=sex+str(lod)
                    var stem=tag+"-"+str(i)+"-"+str(step)
                    dump.produce(a,folder,stem)
                    log.store_line(JSON.stringify({"stem":stem,"rig":tag,"profile":i,"step":step,"allocation":a.allocation[lod]}))
                    log.flush()
        print("finished ",sex)
        a.free()
    quit()
