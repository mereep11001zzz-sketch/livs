extends SceneTree
func _initialize():call_deferred("run")
func run():
    var dest=OS.get_environment("LIVS_ARM")
    var log=FileAccess.open(dest.path_join("motion.jsonl"),FileAccess.WRITE)
    for tag in ["M","F"]:
        var a=load("res://actor.gd").new()
        root.add_child(a)
        a.setup(tag)
        var file=FileAccess.open(dest.path_join(tag+".pose"),FileAccess.WRITE)
        for opts in [{},{"Biceps":1.,"Triceps":1.,"Flexors":1.,"Extensors":1.,"Fat":1.,"ArmShare":1.}]:
            a.update_body(opts)
            a.ensure_tissues()
            for lod in 2:
                a.far_view=bool(lod)
                a.set_layer(0)
                for state in ["rest","stride","half","raise","twist","both","reach","hold","carry"]:
                    a.position.z=.08
                    var up=1. if state in ["raise","both"] else (.5 if state=="half" else 0.)
                    a.pose(1. if state=="stride" else 0.,0.,up,1. if state in ["twist","both"] else 0.,0.,0.,0.,0.)
                    if state in ["reach","hold","carry"]:
                        a.move_hand(Vector3(.193,1.165,.397) if state=="carry" else Vector3(.255,1.07,.355),.6 if state=="reach" else 1.)
                    var fk=a.transforms()
                    for i in [lod,2,3,4]:
                        var pos=a.meshes[i].mesh.surface_get_arrays(0)[0]
                        for j in pos.size():
                            if i<2:pos[j]=a.deform(j,fk)
                            else:
                                if i==3:pos[j]+=a.muscle_offset(j)
                                if i==4:
                                    pos[j]+=a.support_offsets[0][j]*a.lifted+a.support_offsets[1][j]*a.elbow_amount.x+a.support_offsets[2][j]*a.elbow_amount.y+a.support_offsets[3][j]*maxf(0.,a.gait)+a.support_offsets[4][j]*maxf(0.,-a.gait)+a.support_offsets[5][j]*a.advance
                                var p=Vector3.ZERO
                                for k in range(j*4,j*4+4):p+=(fk[a.idx[i][k]]*pos[j])*a.wts[i][k]
                                pos[j]=p
                        file.store_buffer(pos.to_byte_array())
                    log.store_line(JSON.stringify([tag,lod,opts,state]))
        file.close()
        a.free()
    log.close()
    quit()
