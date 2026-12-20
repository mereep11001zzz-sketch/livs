extends SceneTree
func _initialize():call_deferred("run")
func buf(f,vec):
    var b=vec.to_byte_array()
    f.store_32(b.size())
    f.store_buffer(b)
func run():
    var base=OS.get_environment("LIVS_ENDS")
    var cases=load("res://flexor_run.gd").PROFILES.duplicate()
    cases.append_array([{"UpperArm":.75,"Forearm":-.75,"Shoulders":.375,"Wrist":.75},{"UpperArm":-.75,"Forearm":.75,"Shoulders":-.375,"Wrist":-.75},{"UpperArm":1.,"Forearm":-1.},{"UpperArm":-1.,"Forearm":1.}])
    for sex in ["M","F"]:
        var a=load("res://actor.gd").new()
        root.add_child(a)
        a.setup(sex)
        a.position.z=.08
        var path=FileAccess.open(base.path_join(sex+".sample"),FileAccess.WRITE)
        for id in cases.size():
            a.update_body(cases[id])
            a.ensure_tissues()
            a.pose(0.,0.,0.,0.,0.,0.,0.,0.)
            var bone=a.meshes[2].mesh.surface_get_arrays(0)
            var flex=a.meshes[3].mesh.surface_get_arrays(0)
            var joint=int(a.meta.arm_paths.Structure[0][3])
            var end=int(a.meta.arm_paths.Structure[2][4])
            var lo=int(a.meta.arm_paths.Muscle[1][3])
            var hi=lo+720
            var part=a.meta.arm_paths.Muscle[-1]
            assert(part[0]=="BrachialisDeep")
            var deep=int(part[3])
            var stop_deep=int(part[4])
            var points=range(lo,hi)+range(deep,stop_deep)
            var u=a.rig.find_bone("ForeL")
            for mesh in [bone,flex]:
                var start=joint if mesh==bone else lo
                var stop=end if mesh==bone else hi
                var t=PackedInt32Array()
                for j in range(0,mesh[Mesh.ARRAY_INDEX].size(),3):
                    var first=mesh[Mesh.ARRAY_INDEX][j]
                    if first>=start and first<stop:
                        for k in 3:t.append(mesh[Mesh.ARRAY_INDEX][j+k]-start)
                    elif mesh==flex and first>=deep and first<stop_deep:
                        for k in 3:t.append(720+mesh[Mesh.ARRAY_INDEX][j+k]-deep)
                buf(path,t)
            var seq=[]
            for i in 41:seq.append(Vector2(i/40.,0.))
            for i in 16:seq.append(Vector2(1.,(i+1)/16.))
            for i in 51:seq.append(Vector2(1.-i/50.,1.))
            for i in 26:seq.append(Vector2(maxf(0.,1.-(i+1)*1.24/30.),1.))
            for x in seq:
                a.move_hand(Vector3(.255,1.07,.355)+Vector3(-.062,.095,.042)*x.y,x.x)
                var fk=a.transforms()
                var p=PackedVector3Array()
                for v in range(joint,end):
                    var pt=Vector3.ZERO
                    for k in range(4*v,4*v+4):pt+=(fk[a.idx[2][k]]*bone[0][v])*a.wts[2][k]
                    p.append(pt)
                buf(path,p)
                var q=PackedVector3Array()
                for v in points:
                    var pt=Vector3.ZERO
                    var input=flex[0][v]+a.muscle_offset(v)
                    for k in range(4*v,4*v+4):pt+=(fk[a.idx[3][k]]*input)*a.wts[3][k]
                    q.append(pt)
                buf(path,q)
                var hum=fk[a.rig.find_bone("ArmL")].basis
                var fore=fk[u].basis
                buf(path,PackedVector3Array([hum.x,hum.y,hum.z,fore.x,fore.y,fore.z]))
            print(sex,id," done")
        path.close()
        a.free()
    quit()
