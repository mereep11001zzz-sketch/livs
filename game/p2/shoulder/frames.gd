extends SceneTree
func _initialize():call_deferred("run")
func run():
    var dest=OS.get_environment("LIVS_ARM")
    var log=FileAccess.open(dest.path_join("transforms.jsonl"),FileAccess.WRITE)
    for tag in ["M","F"]:
        var a=load("res://actor.gd").new()
        root.add_child(a)
        a.setup(tag)
        for opts in [{}]:
            a.update_body(opts)
            a.ensure_tissues()
            for lod in 2:
                a.far_view=bool(lod)
                a.set_layer(0)
                for state in ["rest","stride","reverse","half","raise","twist","both","reach","hold","carry"]:
                    a.position.z=.08
                    var up=1. if state in ["raise","both"] else (.5 if state=="half" else 0.)
                    a.pose(1. if state=="stride" else (-1. if state=="reverse" else 0.),0.,up,1. if state in ["twist","both"] else 0.,0.,0.,0.,0.)
                    if state in ["reach","hold","carry"]:
                        a.move_hand(Vector3(.193,1.165,.397) if state=="carry" else Vector3(.255,1.07,.355),.6 if state=="reach" else 1.)
                    var fk=a.transforms()
                    var matrices=[]
                    for f in fk:
                        var fields=[]
                        for q in [f.basis.x,f.basis.y,f.basis.z,f.origin]:fields.append([q.x,q.y,q.z])
                        matrices.append(fields)
                    log.store_line(JSON.stringify([tag,lod,state,matrices,a.elbow_amount.x,a.elbow_amount.y,a.strain().axilla],"",true,true))
        a.free()
    log.close()
    quit()
