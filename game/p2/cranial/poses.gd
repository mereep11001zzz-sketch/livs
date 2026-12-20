extends SceneTree
func _initialize():call_deferred("go")
func go():
    var folder=OS.get_environment("LIVS_THIGH")
    var probe=load("res://thigh_probe.gd")
    var profiles=[{},{"Skull":-1},{"Skull":1},{"SkullDepth":-1},{"SkullDepth":1},{"Jaw":-1},{"Jaw":1},{"Cheek":-1},{"Lid":1},{"Age":1},{"NeckLength":-1},{"NeckWidth":-1},{"HeadHeight":1},{"HeadHeight":-1},{"Skull":-1,"HeadHeight":1,"NeckWidth":-0.5,"Jaw":0.5,"Age":0.5},{"Jaw":-0.75,"NeckLength":1,"SkullDepth":1,"NeckWidth":-1,"Skull":0.75},{"HeadHeight":-1,"Skull":1,"SkullDepth":-1,"Lid":-1,"Nose":1,"Lip":-1,"Cheek":-1},{"Skull":0.25,"Jaw":0.5,"Age":0.25,"Lid":0.75,"Cheek":-0.25,"Ear":0.5,"Posture":0.5}]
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
                # Yaw in radians, open jaw, blink, squat and arm raise.
                var actions=[[0,0,0,0,0],[1,1,1,0,0]]
                if i==0 or i>=14:
                    actions+=[[-1,0,0,0,0],[1,0,0,0,0],[0,0.5,0.5,0,0],[0,1,0,0,0],[-0.5,1,0,1,1],[-1,1,1,0,0],[0.5,0.5,1,0.5,0.75],[0,0,0,0,0]]
                for j in actions.size():
                    var step=actions[j]
                    actor.pose(0.,step[3],step[4],0.,0.,step[2],step[1],step[0])
                    var upper=actor.pivot("Cervical") if actor.rest.has("Cervical") else actor.pivot("Neck")
                    var head=actor.pivot("Head")
                    var head_axis=(actor.pivot("Neck").basis.inverse()*head.basis.z).normalized()
                    var upper_axis=(actor.pivot("Neck").basis.inverse()*upper.basis.z).normalized()
                    var yaw=[atan2(head_axis.x,head_axis.z),atan2(upper_axis.x,upper_axis.z)]
                    var mandible=(head.affine_inverse()*actor.pivot("Mandible")).basis.get_euler().x
                    var tag=sex+str(lod)
                    var stem=tag+"-"+str(i)+"-"+str(j)
                    var digest=probe.produce(actor,folder,stem)
                    log.store_line(JSON.stringify({"rig":tag,"profile":i,"parameters":profiles[i],"step":j,"action":step,"yaw":yaw,"opening":mandible,"stem":stem,"digest":digest}))
                    log.flush()
        print("finished ",sex)
        actor.free()
    quit()
