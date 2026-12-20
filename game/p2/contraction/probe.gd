extends SceneTree
func _initialize():call_deferred("go")
func go():
    var v=load("res://flex_section.gd").new()
    var probe=load("res://flexor_run.gd")
    var dest=OS.get_environment("LIVS_FLEX")
    var log=FileAccess.open(dest.path_join("run.jsonl"),FileAccess.WRITE)
    var step=0
    for sex in ["M","F"]:
        var a=load("res://actor.gd").new()
        root.add_child(a)
        a.setup(sex)
        a.position.z=.08
        for lod in 2:
            a.far_view=bool(lod)
            for group in [0,1,3,5,6]:
                a.update_body(probe.PROFILES[group])
                a.set_layer(0)
                for phase in [0.,.27,.55,1.,2.]:
                    a.move_hand(Vector3(.193,1.165,.397) if phase>1 else Vector3(.255,1.07,.355),minf(1.,phase))
                    v.collect(a)
                    var sha=probe.write_pose(v,dest.path_join("%04d.flex"%step))
                    var state={"n":step,"event":"frame","stage":sex+str(lod)+"-"+str(group)+"-"+str(phase),"flexor":{"angle":a.belly.angle,"factor":a.belly.factor,"peak":v.peak,"depth":v.depth,"axis":[v.org,v.side,v.anterior,v.along].map(func(x):return [x.x,x.y,x.z]),"hash":sha}}
                    log.store_line(JSON.stringify(state))
                    step+=1
                print(sex,lod," ",group," ",step)
        a.free()
    log.close()
    v.free()
    quit()
