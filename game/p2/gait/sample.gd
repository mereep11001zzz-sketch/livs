extends SceneTree

var folder=OS.get_environment("LIVS_GAIT")
var event_file
var n=0
var driver
var check
var a
func _initialize():call_deferred("run")
func sample(name,frames,on,hz=30.,bend=0.):
    for j in frames:
        var dt=1./hz
        driver.tick(dt,on,a.sex=="Growth")
        a.speed=dt
        a.position.z=driver.travel
        a.pose(driver.signal_arm,bend,0,0,0,0,0,0,null,0.,0.,driver if driver.state!=0 or a.val("WeightShift")!=0. or bend>0 else null)
        var ev={"n":n,"stage":name,"event":"frame","hz":hz,"on":on}
        check.save([a],driver,folder.path_join("%04d.surface"%n),ev)
        event_file.store_line(JSON.stringify(ev,"",true,true))
        n+=1
    event_file.flush()
func run():
    assert(folder!="")
    event_file=FileAccess.open(folder.path_join("run.jsonl"),FileAccess.WRITE)
    check=load("res://gait_run.gd").new()
    driver=load("res://stride.gd").new()
    var extra=OS.get_environment("LIVS_GAIT_EXTRA")
    for tag in (["M","F"] if extra!="variant" else ["MX","FX","Growth"]):
        a=load("res://actor.gd").new()
        root.add_child(a)
        a.setup(tag)
        a.measure_feet=true
        for i in 2:
            a.far_view=bool(i)
            a.set_layer(0)
            if extra=="timing":
                for hz in [24.,60.,120.]:
                    driver.reset()
                    a.update_body(check.PROPORTION if i else {})
                    var k=str(int(hz))+"hz"
                    sample(k+"-ready",1,false,hz)
                    sample(k+"-walk",roundi(1.18*hz),true,hz)
                    sample(k+"-stop",roundi(1.21*hz),false,hz)
                print(tag,i," timing ",n)
                continue
            if extra=="bend":
                driver.reset()
                a.update_body(check.MIX)
                sample("bent-ready",1,false,30.,1.)
                sample("bent-walk",42,true,30.,1.)
                sample("bent-stop",36,false,30.,1.)
                print(tag,i," crouch ",n)
                continue
            var cases={"bare":{},"mix":check.MIX,"ratio":check.PROPORTION}
            if extra=="variant":cases={"variant":{} if tag=="Growth" else check.MIX}
            if extra=="bounds":cases={"short":{"Femur":-1.,"Shin":-1.,"Pelvis":-1.,"Height":-1.,"WeightShift":-1.},"long":{"Femur":1.,"Shin":1.,"Pelvis":1.,"Height":1.,"WeightShift":1.}}
            for key in cases:
                driver.reset()
                a.update_body(cases[key])
                sample(key+"-ready",1,false)
                sample(key+"-walk",42,true)
                sample(key+"-stop",36,false)
            print(tag,i," captured ",n)
        a.free()
    event_file.close()
    quit()
