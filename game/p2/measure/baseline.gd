extends SceneTree
func _initialize():call_deferred("go")
func go():
    var names=["HeadHeight","NeckLength","ThoraxLength","TrunkLength","PelvicHeight","UpperArm","Forearm","Femur","Shin","Wrist","Ankle","PelvisDepth","SkullDepth","Shoulders","Pelvis","Height"]
    for sex in ["M","F"]:
        var a=load("res://actor.gd").new()
        root.add_child(a)
        a.setup(sex)
        a.position.z=.08
        var baseline=[]
        for name in ["rest"]+names:
            var opt={}
            if name!="rest":opt[name]=1.
            a.update_body(opt)
            a.pose(0,0,0,0,0,0,0,0)
            var joints=[]
            for n in ["ArmL","ForeL","HandL","ThighL","ShinL","FootL","Head"]:joints.append(a.to_global(a.pivot(n).origin))
            var tr=a.transforms()
            var change=0.
            var crown=0.
            for j in a.orig[0].size():
                var p=a.to_global(a.deform(j,tr))
                crown=maxf(crown,p.y)
                if name=="rest":baseline.append(p)
                else:change=maxf(change,p.distance_to(baseline[j]))
            print(sex,",",name,",",snappedf(crown*1000,.001),",",snappedf(change*1000,.001),",",snappedf(joints[0].distance_to(joints[1])*1000,.001),",",snappedf(joints[1].distance_to(joints[2])*1000,.001),",",snappedf(joints[4].y*1000,.001),",",snappedf(joints[5].y*1000,.001))
        a.free()
    quit()
