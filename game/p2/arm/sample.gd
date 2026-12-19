extends SceneTree
const CONTROLS=["Biceps","Triceps","Flexors","Extensors","Deltoid","Fat","ArmShare","UpperArm","Forearm","Shoulders","Wrist"]
func _initialize():call_deferred("run")
func run():
    var dest=OS.get_environment("LIVS_ARM")
    var log=FileAccess.open(dest.path_join("run.jsonl"),FileAccess.WRITE)
    var samples={"rest":{}}
    for n in CONTROLS:
        for j in [-4,-2,2,4]:
            var value={}
            value[n]=j*.25
            samples[n+str(j)]=value
    samples["max"]={"Biceps":1.,"Triceps":1.,"Deltoid":1.,"Flexors":1.,"Extensors":1.}
    samples["min"]={"Biceps":-1.,"Triceps":-1.,"Deltoid":-1.,"Flexors":-1.,"Extensors":-1.}
    samples["lean"]={"Fat":-1.,"ArmShare":-1.,"Biceps":.75,"Triceps":.5,"Deltoid":.25,"Shoulders":-.5}
    samples["stout"]={"Fat":1.,"ArmShare":1.,"Biceps":-.75,"Triceps":-.5,"Deltoid":-.25,"Shoulders":.5}
    samples["long"]={"UpperArm":1.,"Forearm":1.,"Shoulders":1.,"Wrist":.5,"Biceps":.75,"Triceps":-.5,"Flexors":.5,"Extensors":-.25}
    samples["short"]={"UpperArm":-1.,"Forearm":-1.,"Shoulders":-1.,"Wrist":-.5,"Biceps":-.75,"Triceps":.5,"Flexors":-.5,"Extensors":.25}
    samples["other"]={"UpperArm":.5,"Forearm":-.25,"Shoulders":.5,"Wrist":-.75,"Biceps":.25,"Flexors":.75,"Triceps":-.25,"Extensors":.5,"Fat":.5,"ArmShare":-.5}
    for tag in ["M","F"]:
        var a=load("res://actor.gd").new()
        root.add_child(a)
        a.setup(tag)
        var file=FileAccess.open(dest.path_join(tag+".raw"),FileAccess.WRITE)
        for name in samples:
            a.update_body(samples[name])
            a.ensure_tissues()
            var joints={}
            for point in a.rest:
                var v=a.rest[point]
                joints[point]=[v.x,v.y,v.z]
            var info={"tag":tag,"name":name,"options":a.options,"joints":joints}
            for i in 5:
                var array=a.meshes[i].mesh.surface_get_arrays(0)[0]
                file.store_buffer(array.to_byte_array())
            log.store_line(JSON.stringify(info,"",true,true))
        print(tag," ",samples.size())
        file.close()
        a.free()
    log.close()
    quit()
