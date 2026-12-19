extends SceneTree
func _initialize():call_deferred("run")
func run():
    var log=FileAccess.open(OS.get_environment("LIVS_JOINT"),FileAccess.WRITE)
    for tag in ["M","F"]:
        var a=load("res://actor.gd").new()
        root.add_child(a)
        a.setup(tag)
        a.position.z=.08
        for shape in [0.,-.75,.75]:
            var opts={} if shape==0 else {"UpperArm":shape,"Forearm":-shape,"Shoulders":.5*shape,"Wrist":shape}
            a.update_body(opts)
            a.ensure_tissues()
            a.pose(0.,0.,0.,0.,0.,0.,0.,0.)
            var ar=a.meshes[2].mesh.surface_get_arrays(0)
            var first=int(a.meta.arm_paths.Structure[0][3])
            var last=int(a.meta.arm_paths.Structure[2][4])
            for i in 81:
                var target=Vector3(.255,1.07,.355)+Vector3(-.062,.095,.042)*maxf(0.,(i-50.)/30.)
                a.move_hand(target,minf(1.,i*.02))
                var fk=a.transforms()
                var p=PackedVector3Array()
                for j in range(first,last):
                    var point=Vector3.ZERO
                    for k in range(j*4,j*4+4):point+=(fk[a.idx[2][k]]*ar[0][j])*a.wts[2][k]
                    p.append(point)
                var axis=a.pivot("ForeL").origin
                var q=a.rig.get_bone_pose_rotation(a.rig.find_bone("ForeL"))
                var t=a.pivot("ArmL").basis.inverse()*a.pivot("ForeL").basis
                var row=[tag,shape,i,rad_to_deg(q.get_angle()),a.cannot_reach]
                for v in [axis,t.x,t.y,t.z]:row.append([v.x,v.y,v.z])
                row.append(Marshalls.raw_to_base64(p.to_byte_array()))
                log.store_line(JSON.stringify(row,"",true,true))
        a.free()
    log.close()
    quit()
