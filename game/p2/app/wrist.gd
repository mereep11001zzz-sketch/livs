extends RefCounted
# In-game input events. Grip and reach cameras use the same simulation.
static func sample(lab):
    lab.neutral()
    lab.who=0
    lab.pair=true
    lab.both(KEY_0)
    for i in 2:
        var tag=["M","F"][i]
        for lod in 2:
            var id=tag+str(lod)
            lab.tap(KEY_G)
            lab.tap(KEY_E)
            await lab.record(id+"-start",10)
            await lab.record(id+"-touch",19)
            lab.tap(KEY_M)
            await lab.record(id+"-axis",13)
            lab.tap(KEY_K)
            await lab.record(id+"-lift",25)
            lab.tap(KEY_M)
            await lab.record(id+"-arm",12)
            lab.tap(KEY_D)
            lab.tap(KEY_Z)
            await lab.record(id+"-elbow-base",15)
            lab.tap(KEY_Z)
            await lab.record(id+"-elbow-fit",17)
            lab.tap(KEY_E)
            lab.tap(KEY_Z)
            await lab.record(id+"-straight",12)
            lab.tap(KEY_Z)
            await lab.record(id+"-grip",15)
            lab.tap(KEY_G)
            await lab.record(id+"-drop",30)
            lab.tap(KEY_G)
            lab.tap(KEY_N)
        lab.tap(KEY_I)
        lab.tap(KEY_G)
        await lab.record(tag+"-slip",28)
        lab.tap(KEY_K)
        await lab.record(tag+"-refused",5)
        lab.tap(KEY_G)
        lab.tap(KEY_I)
        for p in ["broad","slim"]:
            lab.tap(KEY_0)
            var sign=1. if p=="broad" else -1.
            lab.change("Hand",sign*.75)
            lab.change("Digits",-sign*.75)
            lab.change("Wrist",sign*.5)
            lab.change("UpperArm",-sign*.25)
            lab.change("Forearm",sign*.5)
            lab.tap(KEY_G)
            await lab.record(tag+"-"+p+"-hold",28)
            lab.tap(KEY_K)
            await lab.record(tag+"-"+p+"-carry",26)
            lab.tap(KEY_G)
            await lab.record(tag+"-"+p+"-release",28)
            lab.tap(KEY_G)
        lab.tap(KEY_0)
        for field in ["UpperArm","Forearm","Shoulders"]:lab.change(field,-1.)
        lab.change("Height",1.)
        lab.tap(KEY_G)
        await lab.record(tag+"-outside",28)
        lab.tap(KEY_K)
        await lab.record(tag+"-blocked",6)
        lab.tap(KEY_G)
        lab.tap(KEY_0)
        lab.tap(KEY_TAB)
static func capture(lab,event,key):
    var a=lab.people[lab.who]
    var p={}
    var screen={}
    var world={}
    for n in ["ArmL","ForeL","RollL","HandL","Digit0L","Tip0L","Digit1L","Tip1L","Digit2L","Tip2L","Digit3L","Tip3L","Digit4L","Tip4L"]:
        p[n]=a.to_global(a.pivot(n).origin)
        world[n]=lab.triple(p[n])
        var pos=lab.cam.unproject_position(p[n])
        screen[n]=[pos.x,pos.y]
    var q=a.pivot("HandL").basis.get_rotation_quaternion()
    var r=a.pivot("RollL").basis.get_rotation_quaternion()
    event.elbow={"corrected":a.corrective,"close_up":lab.elbow_view,"coefficients":[a.elbow_amount.x,a.elbow_amount.y],"center":lab.triple(lab.cam.global_position)}
    event.arm={"joints":world,"projected":screen,"overlay":lab.markers.visible,"wide":lab.arm_view,"palm":[q.x,q.y,q.z,q.w],"roll":[r.x,r.y,r.z,r.w],
        "bend":rad_to_deg((p.HandL-p.ForeL).angle_to(p.Digit2L-p.HandL)),"residual":rad_to_deg(r.angle_to(q))}
    if key:preload("res://measure_run.gd").capture(lab,event)
