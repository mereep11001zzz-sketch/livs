extends SceneTree
# 30 Hz, matching the test room, with temporal oversampling during approach.
const PROFILES=[{},{"Hand":1.0},{"Digits":1.0},{"Hand":.75,"Digits":-.75},{"Wrist":-1.,"UpperArm":-.75,"Forearm":-.75,"Hand":-.75,"Digits":.5},{"Wrist":1.,"Shoulders":1.,"UpperArm":1.,"Forearm":1.,"Hand":-.5},{"Wrist":.5,"Forearm":-.25,"Shin":.25,"Digits":-.25,"Hand":-.5,"UpperArm":.75},{"Wrist":-.5,"Forearm":.5,"UpperArm":-.25,"Hand":-.25,"Digits":.75,"Shoulders":-.5},{"UpperArm":-1.,"Forearm":-1.,"Shoulders":-1.,"Height":1.}]
func _initialize():call_deferred("run")
func run():
    var quick=OS.get_environment("LIVS_WRIST_QUICK")=="1"
    var dest=OS.get_environment("LIVS_WRIST")
    var f=FileAccess.open(dest.path_join("path.csv"),FileAccess.WRITE)
    f.store_line("model,lod,profile,step,phase,bend,residual,speed,swivel,humerus,reach_change,elbow_length,fore_length,w05,w95,wmin,wmax,e05,e95,emin,emax,gap,area,hit,ok,rejected,floor")
    for tag in ["M","F"]:
        var a=load("res://actor.gd").new()
        root.add_child(a)
        a.setup(tag)
        a.position.z=.08
        for lod in (1 if quick else 2):
            a.far_view=bool(lod)
            a.set_layer(0)
            for profile in ([0,4,5] if quick else range(PROFILES.size())):
                a.update_body(PROFILES[profile])
                a.pose(0,0,0,0,0,0,0,0)
                var last=a.pivot("HandL").basis.get_rotation_quaternion()
                var last_r=a.pivot("RollL").basis.get_rotation_quaternion()
                var prev=a.pivot("HandL").origin
                var raw=FileAccess.open(dest.path_join(tag+str(lod)+"-"+str(profile)+".raw"),FileAccess.WRITE) if not quick else null
                for step in 75:
                    var phase="reach" if step<50 else "hold" if step==50 else "carry"
                    var object=Vector3(.255,1.07,.355)+Vector3(-.062,.095,.042)*smoothstep(0.,1.,(step-50.)/24.)
                    a.move_hand(object,minf(1.,step*.02))
                    var c=a.contacts(object,Vector3(.016,.018,.0425))
                    var strain=a.strain()
                    var w=strain.wrist
                    var e=strain.elbow
                    var shoulder=a.pivot("ArmL")
                    var elbow=a.pivot("ForeL")
                    var hand=a.pivot("HandL")
                    var finger=a.pivot("Digit2L")
                    var r=a.pivot("RollL").basis.get_rotation_quaternion()
                    var q=hand.basis.get_rotation_quaternion()
                    var bend=rad_to_deg((hand.origin-elbow.origin).angle_to(finger.origin-hand.origin))
                    var du=absf(shoulder.origin.distance_to(elbow.origin)-a.rest.ArmL.distance_to(a.rest.ForeL))
                    var dl=absf(elbow.origin.distance_to(hand.origin)-a.rest.ForeL.distance_to(a.rest.HandL))
                    var gap=maxf(absf(c[0][0]),absf(c[0][1]))*1000.
                    f.store_csv_line(PackedStringArray([tag,lod,profile,step,phase,bend,rad_to_deg(q.angle_to(r)),rad_to_deg(last.angle_to(q)),rad_to_deg(last_r.angle_to(r)),rad_to_deg(shoulder.basis.get_rotation_quaternion().get_angle()),prev.distance_to(hand.origin)*1000.,du*1000.,dl*1000.,w[2],w[3],w[1],w[4],e[2],e[3],e[1],e[4],gap,minf(a.patch[0],a.patch[1]),c[1],int(a.opposition_ok),int(a.cannot_reach),minf(a.support[0],a.support[1])*1000.]))
                    last=q
                    last_r=r
                    prev=hand.origin
                    if raw and (step%5==0 or step in [16,18,19,21,22,23,24,43,48,49,74]):
                        var tr=a.transforms()
                        var verts=PackedVector3Array()
                        for j in a.orig[lod].size():verts.append(a.to_global(a.deform(j,tr)))
                        raw.store_buffer(verts.to_byte_array())
                if raw:raw.close()
                f.flush()
                print(tag,lod," ",profile)
        a.free()
    f.close()
    quit()
