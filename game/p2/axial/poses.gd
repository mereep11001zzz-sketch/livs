extends SceneTree
func _initialize():call_deferred("go")
func go():
    var folder=OS.get_environment("LIVS_THIGH")
    var probe=load("res://thigh_probe.gd")
    var profiles=[{},{"RibWidth":-1},{"RibWidth":1},{"RibDepth":-1},{"RibDepth":1},{"Shoulders":-1},{"Shoulders":1},{"NeckLength":-1},{"NeckLength":1},{"NeckWidth":-1},{"TrunkLength":1},{"ThoraxLength":-1},{"ThoraxLength":1},{"Fat":-1},{"Pectoral":1},{"Posture":1},{"HeadHeight":-1},{"PelvicHeight":1},{"RibWidth":-0.75,"RibDepth":-0.5,"TrunkLength":-0.75,"Fat":-1,"NeckWidth":-0.75},{"RibWidth":1,"RibDepth":1,"Shoulders":-1,"ThoraxLength":1,"HeadHeight":-0.75},{"Posture":0.75,"Shoulders":0.5,"NeckLength":1,"RibWidth":0.5,"PelvicHeight":-1}]
    var log=FileAccess.open(folder.path_join("models.jsonl"),FileAccess.WRITE)
    for sex in ["M","F"]:
        var actor=load("res://actor.gd").new()
        root.add_child(actor)
        actor.setup(sex)
        for i in profiles.size():
            actor.update_body(profiles[i])
            for lod in 2:
                actor.far_view=bool(lod)
                actor.set_layer(1)
                var actions=[[0,0,0,0]]
                if i==0 or i>=18:
                    actions+=[[0,0.5,0,0],[0,1,0,0],[1,0,0,0],[-1,0,0,0],[0,0,1,0],[0,0,0,1],[0,0,0,-1],[0,0.55,0.75,0.75]]
                for j in actions.size():
                    var step=actions[j]
                    actor.pose(step[0],step[1],step[2],0.,0.,0.,0.,step[3])
                    var tag=sex+str(lod)
                    var stem=tag+"-"+str(i)+"-"+str(j)
                    var digest=probe.produce(actor,folder,stem)
                    log.store_line(JSON.stringify({"rig":tag,"profile":i,"parameters":profiles[i],"step":j,"action":step,"stem":stem,"digest":digest}))
                    log.flush()
        print("finished ",sex)
        actor.free()
    quit()
