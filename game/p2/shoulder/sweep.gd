extends SceneTree
func _initialize():call_deferred("run")
func run():
    var dest=OS.get_environment("LIVS_ARM")
    var log=FileAccess.open(dest.path_join("motion.jsonl"),FileAccess.WRITE)
    var ratios=FileAccess.open(dest.path_join("strain.jsonl"),FileAccess.WRITE)
    for tag in ["M","F"]:
        var a=load("res://actor.gd").new()
        root.add_child(a)
        a.setup(tag)
        var file=FileAccess.open(dest.path_join(tag+".pose"),FileAccess.WRITE)
        for opts in [{},{"Biceps":.5,"Triceps":-.25,"Deltoid":.25,"Flexors":.25,"Extensors":.75,"Fat":.25,"ArmShare":-.25}]:
            a.update_body(opts)
            a.ensure_tissues()
            for lod in 2:
                a.far_view=bool(lod)
                a.set_layer(3)
                for motion in ["walk","raise","reach","carry","return","approach"]:
                    var end=24 if motion in ["return","approach"] else 20 if motion=="reach" else 10
                    for sample in range(end+1):
                        var u=float(sample)/end
                        var state=motion+"%02d"%sample
                        a.position.z=.08
                        a.pose(2.*u-1. if motion=="walk" else 0.,0.,u if motion=="raise" else 0.,0.,0.,0.,0.,0.)
                        if motion=="reach" or motion=="carry":
                            var target=Vector3(.255,1.07,.355)
                            if motion=="carry":target+=Vector3(-.062,.095,.042)*u
                            a.move_hand(target,u if motion=="reach" else 1.)
                        if motion in ["return","approach"]:
                            var stroke=minf((sample+1)*1.24/30.,1.)
                            var returning=motion=="return"
                            var target=Vector3(.193,1.165,.397) if returning else Vector3(.255,1.07,.355)
                            a.move_hand(target,1.-stroke if returning else stroke)
                        ratios.store_line(JSON.stringify([tag,lod,int(not opts.is_empty()),state,a.strain().axilla],"",true,true))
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
    ratios.close()
    quit()
