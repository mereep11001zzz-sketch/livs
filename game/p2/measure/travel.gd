extends SceneTree
# Body positions after final transforms, saved separately from the image tests.
func _initialize():call_deferred("go")
func go():
    var out=OS.get_environment("LIVS_TRAVEL")
    var trace=FileAccess.open(out.path_join("events.jsonl"),FileAccess.WRITE)
    var profiles=[
        {"UpperArm":.75,"Forearm":-.5,"TrunkLength":.5,"Femur":.5,"Shin":-.25,"Shoulders":.5,"Pelvis":.25,"Ankle":.5,"Wrist":-.5,"PelvisDepth":.25,"SkullDepth":-.25,"NeckLength":.5,"HeadHeight":-.25,"ThoraxLength":.25,"PelvicHeight":.25},
        {"UpperArm":-1.,"Forearm":-1.,"Shoulders":-1.,"Pelvis":-1.,"Ankle":-1.,"Wrist":-1.,"Shin":-1.,"Femur":-1.,"TrunkLength":-1.,"PelvicHeight":-1.,"NeckLength":-1.,"HeadHeight":-1.,"ThoraxLength":-1.,"PelvisDepth":-1.},
        {"UpperArm":1.,"Forearm":1.,"Shoulders":1.,"Pelvis":1.,"Ankle":1.,"Wrist":1.,"Shin":1.,"Femur":1.,"TrunkLength":1.,"PelvicHeight":1.,"NeckLength":1.,"HeadHeight":1.,"ThoraxLength":1.,"PelvisDepth":1.}]
    for tag in ["M","F"]:
        var a=load("res://actor.gd").new()
        root.add_child(a)
        a.setup(tag)
        a.position.z=.08
        for lod in 2:
            a.far_view=bool(lod)
            a.set_layer(0)
            var raw=FileAccess.open(out.path_join(tag+str(lod)+".raw"),FileAccess.WRITE)
            for profile in profiles.size():
                a.update_body(profiles[profile])
                for step in 49:
                    var phase="rest"
                    var pose=[0.,0.,0.,0.,0.,0.,0.,0.]
                    var object=Vector3(.255,1.07,.355)
                    if step in range(1,11):
                        phase="stride"
                        pose[0]=sin(step*PI/5.)
                    if step in range(11,21):
                        phase="squat"
                        pose[1]=(step-10)*.1
                    if step in range(21,31):
                        phase="raise"
                        pose[2]=(step-20)*.1
                        pose[3]=pose[2]
                    if step<=30:a.callv("pose",pose)
                    else:
                        phase="reach" if step<=40 else "carry"
                        object+=Vector3(-.062,.095,.042)*maxf(0.,(step-40.)/8.)
                        a.move_hand(object,minf(1.,(step-30)*.1))
                    var tr=a.transforms()
                    var verts=PackedVector3Array()
                    for j in a.orig[lod].size():verts.append(a.to_global(a.deform(j,tr)))
                    raw.store_buffer(verts.to_byte_array())
                    var record={"sex":tag,"lod":lod,"profile":profile,"step":step,"phase":phase,"sole":a.support,"heel":minf(a.support[0],a.support[1])}
                    if step>30:
                        var c=a.contacts(object,Vector3(.016,.018,.0425))
                        record.merge({"hits":c[1],"pads":a.patch,"held":a.opposition_ok})
                    trace.store_line(JSON.stringify(record,"",true,true))
            raw.close()
            trace.flush()
            print(tag,lod," recorded")
        a.free()
    trace.close()
    quit()
