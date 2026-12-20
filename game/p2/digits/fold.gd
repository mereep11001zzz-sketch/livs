extends SceneTree
# Exercise the same final deformed vertices and finger pads as the comparison room.
const HAND=["Hand","PalmDepth","Digits","FingerPad","Thenar"]
const FOOT=["FootWidth","Instep","Toes","ToePad","Heel"]
const PROP=Vector3(.255,1.07,.355)
const HALF=Vector3(.016,.018,.0425)
var folder=OS.get_environment("LIVS_DISTAL")
var output
var stream
var motion
var samples_count=0
func save_motion(a,tr,tag,stage):
    var scene=a.global_transform
    var transforms=PackedVector3Array()
    for t in tr:
        var world=scene*t
        transforms.append_array([world.basis.x,world.basis.y,world.basis.z,world.origin])
    motion.store_buffer(transforms.to_byte_array())
    samples_count+=1
var fast=OS.get_environment("LIVS_FAST")=="1"
func _initialize():call_deferred("run")
func array32(points):
    stream.store_32(points.size())
    stream.store_buffer(points.to_byte_array())
func header(a,lod):
    var v=a.library[a.sex][lod+1][0]
    var ids=PackedInt32Array()
    var map={}
    for j in v[0].size():
        var p=v[0][j]
        if p.y<.15 or (absf(p.x)>.217 and p.y<a.standard.HandL.y+.057):
            map[j]=ids.size()
            ids.append(j)
    var faces=PackedInt32Array()
    var t=v[Mesh.ARRAY_INDEX]
    for j in range(0,t.size(),3):
        if map.has(t[j]) and map.has(t[j+1]) and map.has(t[j+2]):
            for k in 3:faces.append(map[t[j+k]])
    array32(ids);array32(faces)
    return ids
func measure(a,lod,ids,name,stage,prop=null):
    var tr=a.transforms()
    save_motion(a,tr,name,stage)
    var coords=PackedVector3Array()
    var base=a.library[a.sex][lod+1][0][0]
    var delta=[0.,0.,0.]
    var foot=[99.,99.,99.,99.]
    var low=[Vector3.ZERO,Vector3.ZERO,Vector3.ZERO,Vector3.ZERO]
    var aft=99.
    var fore=-99.
    for j in ids:
        var p=base[j]
        var v=a.to_global(a.deform(j,tr))
        coords.append(v)
        if p.y<.04:
            var k=(2 if p.x>0 else 0)+(1 if p.z>.040 else 0)
            if foot[k]>v.y:
                foot[k]=v.y
                low[k]=v
            aft=minf(aft,v.z)
            fore=maxf(fore,v.z)
    array32(coords)
    if stage=="rest":
        for j in base.size():
            var q=base[j]
            var group=0 if q.y<.15 else 1 if absf(q.x)>.217 and q.y<a.standard.HandL.y+.057 else 2
            delta[group]=maxf(delta[group],a.orig[lod][j].distance_to(q)*1000)
    var row=[a.sex,lod,name,stage,delta[0],delta[1],delta[2]]
    for k in ["HandL","FootL","Digit0L","Tip0L","Digit1L","Tip1L"]:
        row.append(a.rest[k].distance_to(a.standard[k])*1000)
    for q in foot:row.append(q*1000)
    row.append(aft*1000);row.append(fore*1000)
    for q in low:row.append(q.z*1000)
    if prop!=null:
        var contact=a.contacts(prop,HALF)
        row.append_array([contact[0][0]*1000,contact[0][1]*1000,contact[1],a.patch[0],a.patch[1],a.friction_capacity(.45),int(a.cannot_reach)])
    var strings=PackedStringArray()
    for v in row:strings.append(str(v))
    output.store_csv_line(strings)
func run():
    assert(folder!="")
    output=FileAccess.open(folder.path_join("samples.csv"),FileAccess.WRITE)
    output.store_line("sex,lod,case,stage,foot,hand,other,wrist,ankle,thumb,thumb_tip,index,index_tip,rheel,rball,lheel,lball,aft,fore,rheel_z,rball_z,lheel_z,lball_z,thumb_gap,index_gap,hits,pad0,pad1,limit,unreachable")
    var cases={"neutral":{}}
    for key in HAND+FOOT:
        for value in ([-1,1] if fast else [-1,-.5,.5,1]):cases[key+str(value)]={key:float(value)}
    for side in [-1.,1.]:
        var both={}
        for key in HAND+FOOT:both[key]=side
        cases["all"+str(side)]=both
    cases["mix"]={"Hand":.75,"Digits":-.75,"Thenar":1.,"FingerPad":.5,"PalmDepth":-.5,"Heel":-.75,"Instep":.75,"Toes":.25,"ToePad":-.75,"FootWidth":.5}
    cases["reserve"]={"Hand":-.5,"PalmDepth":.25,"Digits":.75,"FingerPad":-.25,"Thenar":-.75,"FootWidth":-.75,"Instep":.5,"Toes":-.75,"ToePad":.5,"Heel":1.}
    if OS.get_environment("QUICK")=="1":
        cases={"neutral":{},"mix":cases.mix,"all-1":cases["all-1.0"],"all+1":cases["all1.0"]}
    var challenge=OS.get_environment("LIVS_DISTAL_HOLDOUT")
    if challenge!="":
        # Derive a reproducible grid sample only after the artifact has been stored.
        # These are synthetic combinations, not a population distribution.
        assert(challenge.length()==40 and not fast)
        cases={"neutral":{}}
        for j in 8:
            var input={}
            var digits=(challenge+"-"+str(j)).sha256_buffer()
            for k in 10:input[(HAND+FOOT)[k]]=(int(digits[k])%9-4)*.25
            cases["blind"+str(j)]=input
        var trial=FileAccess.open(folder.path_join("held-out.json"),FileAccess.WRITE)
        trial.store_string(JSON.stringify({"seed":challenge,"cases":cases},"  ",true,true)+"\n")
        trial.close()
    if OS.get_environment("FAST_CHECK")=="1":
        for k in HAND:
            for x in [-1.,1.]:
                cases[k+str(x)]={}
                cases[k+str(x)][k]=x
        cases.reserve={"Hand":-.5,"PalmDepth":.25,"Digits":.75,"FingerPad":-.25,"Thenar":-.75}
        cases.pulp={"Hand":-.25,"Digits":-1.,"FingerPad":1.,"Thenar":.75,"PalmDepth":.75}
    # Optional thumb regression. Reuse the same pose, triangle and contact
    # capture path, varying the two dimensions that exposed the metacarpal.
    if OS.get_environment("LIVS_THUMB_GRID")=="1":
        assert(not fast and challenge=="")
        cases={"neutral":{}}
        for w in [.5,.75,1.]:
            for dep in [-1.,-.75,-.5,0.]:
                cases["grid"+str(w)+"_"+str(dep)]={"Hand":w,"PalmDepth":dep}
    var definitions=FileAccess.open(folder.path_join("inputs.json"),FileAccess.WRITE)
    definitions.store_string(JSON.stringify(cases,"",true,true))
    definitions.close()
    for sex in (["M","F"] if OS.get_environment("LIVS_VARIANT")!="1" else ["MX","FX"]):
        var a=load("res://actor.gd").new()
        root.add_child(a)
        a.setup(sex)
        a.position.z=.08
        a.speed=1./30.
        for lod in 2:
            a.far_view=bool(lod)
            a.set_layer(0)
            stream=FileAccess.open(folder.path_join(sex+str(lod)+".samples"),FileAccess.WRITE)
            motion=FileAccess.open(folder.path_join(sex+str(lod)+".fk"),FileAccess.WRITE)
            var ids=header(a,lod)
            for name in cases:
                a.update_body(cases[name])
                a.pose(0,0,0,0,0,0,0,0)
                measure(a,lod,ids,name,"rest")
                if not fast:
                    for j in 10:
                        a.pose(0,0,0,0,float(j+1)*.10,0,0,0)
                        measure(a,lod,ids,name,"fist"+str(j+1))
                    a.pose(0,1,0,0,0,0,0,0)
                    measure(a,lod,ids,name,"squat")
                    for phase in [-1.,-.5,.5,1.]:
                        a.pose(phase,0,0,0,0,0,0,0)
                        measure(a,lod,ids,name,"walk"+str(phase))
                if (name.begins_with("Heel") or name.begins_with("Toe") or name.begins_with("Instep") or name.begins_with("Foot")):continue
                if not fast:
                    for phase in [.34,.57,.73,.86,.94,.98]:
                        a.move_hand(PROP,phase)
                        measure(a,lod,ids,name,"reach"+str(phase),PROP)
                a.move_hand(PROP,1.)
                measure(a,lod,ids,name,"hold",PROP)
                var offset=PROP-a.to_global(a.pivot("HandL").origin)
                for phase in ([1.] if fast else [.25,.5,.75,1.]):
                    var target=PROP+Vector3(-.062,.095,.042)*phase
                    a.move_hand(target,1.)
                    measure(a,lod,ids,name,"carry"+str(phase),a.to_global(a.pivot("HandL").origin)+offset)
            output.flush()
            stream.close()
            motion.close()
            print(sex,lod," cases ",cases.size())
        a.free()
    output.close()
    quit()
