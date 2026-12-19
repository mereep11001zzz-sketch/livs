extends SceneTree
# 30 Hz, matching the test room, with temporal oversampling during approach.
const PROFILES=[{},{"Hand":1.0},{"Digits":1.0},{"Hand":.75,"Digits":-.75},{"Wrist":-1.,"UpperArm":-.75,"Forearm":-.75,"Hand":-.75,"Digits":.5},{"Wrist":1.,"Shoulders":1.,"UpperArm":1.,"Forearm":1.,"Hand":-.5},{"Wrist":.5,"Forearm":-.25,"Shin":.25,"Digits":-.25,"Hand":-.5,"UpperArm":.75},{"Wrist":-.5,"Forearm":.5,"UpperArm":-.25,"Hand":-.25,"Digits":.75,"Shoulders":-.5},{"UpperArm":-1.,"Forearm":-1.,"Shoulders":-1.,"Height":1.}]
func _initialize():call_deferred("run")
func run():
    for tag in ["M","F"]:
        var a=load("res://actor.gd").new()
        root.add_child(a)
        a.setup(tag)
        a.position.z=.08
        for k in [0,4,5,7,8]:
            a.update_body(PROFILES[k])
            a.pose(0,0,0,0,0,0,0,0)
            for step in [5,10,15,20,25,30,35,40,50,60,74]:
                var obj=Vector3(.255,1.07,.355)+Vector3(-.062,.095,.042)*smoothstep(0.,1.,(step-50.)/24.)
                a.move_hand(obj,minf(1.,step*.02))
                var q=a.rig.get_bone_pose_rotation(a.rig.find_bone("ForeL"))
                var r=a.rig.get_bone_pose_rotation(a.rig.find_bone("RollL"))
                var b=a.rig.get_bone_pose_rotation(a.rig.find_bone("ArmL"))
                print(JSON.stringify([tag,k,step,[q.x,q.y,q.z,q.w],[r.x,r.y,r.z,r.w],[b.x,b.y,b.z,b.w]],"",true,true))
        a.free()
    quit()
