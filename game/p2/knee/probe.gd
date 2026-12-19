extends SceneTree
var out=OS.get_environment("KNEE_PROBE")
var actor
var rig
var log_file
var cycle
var frame=0
var lists={}

func _initialize():call_deferred("run")

func sample(tag,amount,walking=false):
    var a=actor
    a.speed=1./30.
    if walking:cycle.tick(a.speed,true)
    a.pose(cycle.signal_arm,amount,0.,0.,0.,0.,0.,0.,null,0.,0.,cycle if walking or amount>0. else null)
    var trans=a.transforms()
    var lod=int(a.far_view)
    var subject=a.sex+str(lod)
    if not lists.has(subject):
        var ids=PackedInt32Array()
        var ref=a.library[a.sex][lod+1][0][0]
        for j in ref.size():
            if absf(ref[j].y-a.standard.ShinL.y)<.218:ids.append(j)
        lists[subject]=ids
    var raw=PackedVector3Array()
    for j in lists[subject]:raw.append(a.deform(j,trans))
    for joint in trans:raw.append_array([joint.basis.x,joint.basis.y,joint.basis.z,joint.origin])
    var file=FileAccess.open(out.path_join("%04d.bin"%frame),FileAccess.WRITE)
    file.store_buffer(raw.to_byte_array())
    file.close()
    var data={"subject":subject,"n":frame,"stage":tag,"amount":amount,"options":a.options,"count":lists[subject].size(),"bodies":trans.size(),"gait":cycle.signal_arm,"effective":a.crouched}
    log_file.store_line(JSON.stringify(data,"",true,true))
    frame+=1

func run():
    log_file=FileAccess.open(out.path_join("steps.jsonl"),FileAccess.WRITE)
    for s in ["M","F"]:
        actor=load("res://actor.gd").new()
        root.add_child(actor)
        actor.setup(s)
        for lod in 2:
            actor.far_view=bool(lod)
            actor.set_layer(0)
            cycle=load("res://stride.gd").new()
            for k in 11:sample("squat",k*.1)
            for k in 36:sample("walk",0.,true)
            cycle.reset()
            for k in 36:sample("low",1.,true)
        actor.free()
    log_file.close()
    print("legs ",frame)
    quit()
