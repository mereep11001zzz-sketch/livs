extends SceneTree
func _initialize():call_deferred('go')
func save(a,out,tag):
    a.pose(0.,0.,0.,0.,0.,0.,0.,0.)
    var p={}
    for n in a.rest:p[n]=str(a.pivot(n))
    if not a.special:
        var muscle=a.meshes[3].mesh.surface_get_arrays(0)[0]
        var before=a.library[a.sex][4][0][0]
        for k in 68:
            for j in 10:
                assert(muscle[70*k+j]==before[70*k+j] and muscle[70*k+60+j]==before[70*k+60+j])
        var support=a.meshes[4].mesh.surface_get_arrays(0)[0]
        var original=a.library[a.sex][5][0][0]
        if a.val("ArmShare")!=0 or a.val("Fat")!=0 or a.val("Distribution")!=0:assert(support!=original)
    for i in 2:
        var info={"test":tag,"config":a.options,"model":a.sex,"lod":i,"ml":a.volume_target,"weights":a.allocation[i],"pivots":hash(p)}
        out.store_line(JSON.stringify(info,"",true,true))
        var buf=a.orig[i].to_byte_array()
        out.store_32(buf.size())
        out.store_buffer(buf)

func go():
    var out=FileAccess.open(OS.get_environment('LIVS_VOLUME_OUT'),FileAccess.WRITE)
    var actors=[]
    for name in ["M","F","MX","FX"]:
        var a=load("res://actor.gd").new()
        root.add_child(a)
        a.setup(name)
        actors.append(a)
    for a in actors:
        var other=actors[(actors.find(a)+1)%4]
        var stamp=other.orig[0].to_byte_array()
        for opt in [{},{"Biceps":1.},{"Biceps":-1.},{"Quadriceps":1.},{"Quadriceps":-1.},{"Biceps":.75,"Quadriceps":.5,"Abdominal":.75},{"Biceps":-1.,"Quadriceps":-1.,"Abdominal":-1.},{"Biceps":1.,"Quadriceps":1.,"Abdominal":1.}]:
            a.update_body(opt)
            save(a,out,"origin")
            var values=[-1.,-.5,0.,.5,1.] if opt.is_empty() else [-1.,1.]
            for total in values:
                for belly in values:
                    for arm in values:
                        var mix=opt.duplicate()
                        mix.merge({"Fat":total,"Distribution":belly,"ArmShare":arm})
                        a.update_body(mix)
                        save(a,out,"sample")
            assert(stamp==other.orig[0].to_byte_array())
        print("measured ",a.sex)
    out.close()
    quit()
