extends SceneTree
# Standalone skin regression used with a P2.47 or P2.48 staged game.
func _initialize():call_deferred("go")
func go():
    var output=OS.get_environment("LIVS_THIGH")
    var log=FileAccess.open(output.path_join("models.jsonl"),FileAccess.WRITE)
    var profiles=[{},{"Quadriceps":.5,"Pelvis":.75,"Shin":-.5,"Fat":.25,"PelvisDepth":-.25},{"Quadriceps":-.5,"Femur":.75,"Pelvis":-.25,"Fat":-.5,"Glute":.5,"Distribution":.25}]
    for sex in ["M","F","MX","FX"]:
        var a=load("res://actor.gd").new()
        root.add_child(a)
        a.setup(sex)
        for i in profiles.size():
            a.update_body(profiles[i])
            for lod in 2:
                a.far_view=bool(lod)
                a.set_layer(0)
                var tag={"M":"M","F":"F","MX":"A","FX":"B"}[sex]+str(lod)
                var topo=FileAccess.open(output.path_join(tag+str(lod)+".topo"),FileAccess.WRITE)
                store(topo,a.library[sex][lod+1][0][Mesh.ARRAY_INDEX])
                topo.close()
                var gait=load("res://stride.gd").new()
                for n in 40:
                    var bend=minf(1.,float(n)/10.) if n<=10 else (.5 if n>=29 else 0.)
                    gait.tick(1./30.,n>10,false)
                    if n>10 and n%2==0:continue
                    a.pose(gait.signal_arm,bend,0.,0.,0.,0.,0.,0.,null,0.,0.,gait if n>0 else null)
                    var stem=tag+"-"+str(i)+"-"+str(n)
                    var profile=str(i)+"-base" if n==0 else "move-"+str(i)+("-bend" if n<=10 else "-walk" if n<29 else "-mix")
                    var f=FileAccess.open(output.path_join(stem+".sample"),FileAccess.WRITE)
                    var ref=PackedVector3Array()
                    for d in ["L","R"]:
                        for part in ["Thigh","Shin"]:ref.append(a.pivot(part+d).origin)
                        ref.append(a.pivot("Thigh"+d).basis.z)
                    store(f,ref)
                    var tr=a.transforms()
                    var skin=PackedVector3Array()
                    skin.resize(a.orig[lod].size())
                    for j in skin.size():skin[j]=a.deform(j,tr)
                    store(f,skin)
                    f.close()
                    log.store_line(JSON.stringify({"rig":tag,"sex":sex,"stem":stem,"profile":profile,"step":n,"form":profiles[i]}))
                log.flush()
        print("finished ",sex)
        a.free()
    quit()
func store(f,a):
    var b=a.to_byte_array()
    f.store_32(b.size())
    f.store_buffer(b)
