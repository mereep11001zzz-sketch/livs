extends SceneTree
func _initialize():call_deferred("run")
func run():
    var dest=OS.get_environment("LIVS_ARM")
    var f=FileAccess.open(dest.path_join("trace.jsonl"),FileAccess.WRITE)
    for tag in ["M","F"]:
        var a=load("res://actor.gd").new()
        root.add_child(a)
        a.setup(tag)
        a.update_body({})
        a.position.z=.08
        for lod in 2:
            a.far_view=bool(lod)
            a.set_layer(0)
            for mode in ["reach","carry","release"]:
                for i in range(1,26):
                    var u=minf(i*1.24/30.,1.)
                    var target=Vector3(.255,1.07,.355)
                    if mode!="reach":target+=Vector3(-.062,.095,.042)*(1. if mode=="release" else smoothstep(0.,1.,minf(i*1.35/30.,1.)))
                    a.move_hand(target,u if mode=="reach" else (1.-u if mode=="release" else 1.))
                    var matrices=[]
                    for t in a.transforms():
                        var fields=[]
                        for q in [t.basis.x,t.basis.y,t.basis.z,t.origin]:fields.append([q.x,q.y,q.z])
                        matrices.append(fields)
                    f.store_line(JSON.stringify([tag,lod,mode,i,matrices,a.elbow_amount.x,a.elbow_amount.y,a.strain().axilla],"",true,true))
        a.free()
    f.close()
    quit()
