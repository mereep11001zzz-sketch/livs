extends SceneTree
const FIELDS=["HeadHeight","NeckLength","ThoraxLength","TrunkLength","PelvicHeight","UpperArm","Forearm","Femur","Shin","Wrist","Ankle","PelvisDepth","SkullDepth","Shoulders","Pelvis","Height","Skull","RibDepth","RibWidth"]
func _initialize():call_deferred("go")
func point(v):return [v.x,v.y,v.z]
func go():
    var folder=OS.get_environment('LIVS_MEASURE')
    var file=FileAccess.open(folder.path_join("sample.jsonl"),FileAccess.WRITE)
    var quick=OS.get_environment('LIVS_MEASURE_QUICK')=='1'
    var options={"base":{}}
    for name in FIELDS:
        for s in ([-1.,1.] if quick else [-1.,-.5,.5,1.]):
            var entry={}
            entry[name]=s
            options[name+str(roundi(s*4))]=entry
    for j in 6:
        var entry={}
        for i in FIELDS.size():
            var key=FIELDS[i]
            if key=="Height":continue
            entry[key]=[1.,-1.,1. if i%2==0 else -1.,-1. if i%2==0 else 1.,.5 if i%3==1 else -.75,.75 if i%4<2 else -.25][j]
        options['mixed'+str(j)]=entry
    options['short-reach']={"UpperArm":-1.,"Forearm":-1.,"Height":1.,"Shoulders":-1.}
    options['long-reach']={"UpperArm":1.,"Forearm":1.,"Height":-1.,"Shoulders":1.}
    var actors=[]
    for tag in (["M","F"] if quick else ["M","F","MX","FX"]):
        var actor=load("res://actor.gd").new()
        root.add_child(actor)
        actor.setup(tag)
        actors.append(actor)
    for a in actors:
        var raw=FileAccess.open(folder.path_join(a.sex+".raw"),FileAccess.WRITE)
        var other=actors[(actors.find(a)+1)%actors.size()]
        var ref=other.orig[0].to_byte_array()
        var rest=other.rest.duplicate(true)
        for name in options:
            a.update_body(options[name])
            for lod in 2:
                a.far_view=bool(lod)
                a.set_layer(0)
                a.position.z=.08
                a.pose(0,0,0,0,0,0,0,0)
                var tr=a.transforms()
                var state={"name":name,"model":a.sex,"lod":lod,"value":a.options,"points":{},"support":a.support,"scale":a.scale.y}
                for bone in a.rest:
                    if bone.begins_with("Tip") or bone.begins_with("Digit"):continue
                    state.points[bone]=point(a.to_global(a.pivot(bone).origin))
                var p=PackedVector3Array()
                for k in a.orig[lod].size():p.append(a.to_global(a.deform(k,tr)))
                raw.store_buffer(p.to_byte_array())
                var mismatch=0.
                var bound=a.body.skin
                for k in a.rig.get_bone_count():
                    var external=a.rig.get_bone_global_pose(k)*bound.get_bind_pose(k)
                    mismatch=maxf(mismatch,external.origin.distance_to(tr[k].origin))
                state.bind_error=mismatch
                var area=1e9
                var gap=0.
                var hit=0
                var min_slack=1000.
                var bad=false
                var wrist_error=0.
                var taken=0
                for step in ([0,28,41,48,50,58,68,80] if quick else [0,8,16,24,27,33,38,40,43,45,46,47,48,49,50,55,60,65,70,75,80]):
                    var target=Vector3(.255,1.07,.355)+Vector3(-.062,.095,.042)*maxf(0.,(step-50.)/30.)
                    a.move_hand(target,minf(1.,step*.02))
                    var c=a.contacts(target,Vector3(.016,.018,.0425))
                    hit+=c[1]
                    if step>=50:
                        var shoulder=a.pivot("ArmL").origin
                        var intended=a.to_local(target)+a.wrist_offset
                        var length=a.rest.ArmL.distance_to(a.rest.ForeL)+a.rest.ForeL.distance_to(a.rest.HandL)
                        min_slack=minf(min_slack,length-shoulder.distance_to(intended))
                        wrist_error=maxf(wrist_error,a.pivot("HandL").origin.distance_to(intended))
                        gap=maxf(gap,maxf(absf(c[0][0]),absf(c[0][1])))
                        area=minf(area,minf(a.patch[0],a.patch[1]))
                        if not a.opposition_ok or a.friction_capacity(.45)<.3924:bad=true
                        else:taken+=1
                state.merge({"area":area,"hit":hit,"gap":gap*1000,"unheld":bad,"held":taken,"reach_mm":min_slack*1000,"wrist_mm":wrist_error*1000})
                file.store_line(JSON.stringify(state,"",true,true))
            assert(other.orig[0].to_byte_array()==ref and other.rest==rest)
            file.flush()
        raw.close()
        print(a.sex," ",options.size()," x 2")
    file.close()
    quit()
