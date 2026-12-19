extends RefCounted

const MIX={"Hand":.75,"PalmDepth":-.5,"Digits":-.75,"FingerPad":.5,"Thenar":1.,"FootWidth":.5,"Instep":.75,"Toes":.25,"ToePad":-.75,"Heel":-.75}
const PROPORTION={"Pelvis":.75,"Femur":-.75,"Shin":.5,"WeightShift":.5,"Posture":.25,"FootWidth":-.5,"Height":-.5}
var lists={}
func ids(a):
    var lod=int(a.far_view)
    var tag=a.sex+str(lod)
    if not lists.has(tag):
        var src=a.library[a.sex][lod+1][0][0]
        var list=PackedInt32Array()
        for j in src.size():
            if src[j].y<a.standard.ThighL.y+.124 and absf(src[j].x)<.255:list.append(j)
        lists[tag]=list
    return lists[tag]
func xyz(v):return [v.x,v.y,v.z]
func save(people,stride,path,event):
    var f=FileAccess.open(path,FileAccess.WRITE)
    event.step={"state":stride.state,"phase":stride.phase,"side":stride.side,"station":stride.station,"travel":stride.travel,"arm":stride.signal_arm,"support":[stride.planted(1),stride.planted(-1)]}
    event.legs=[]
    for a in people:
        var model={"sex":a.sex,"lod":int(a.far_view),"joints":{},"lengths":[],"scale":a.scale.y,"input":a.options,"origin":xyz(a.position),"heel_ball":a.region_height.duplicate()}
        for bone in ["Root","Spine","Ribs","ThighL","ThighR","ShinL","ShinR","FootL","FootR","HandL","HandR"]:
            if a.rest.has(bone):model.joints[bone]=xyz(a.to_global(a.pivot(bone).origin))
        model.pelvis=xyz(a.pivot("Root").basis.get_euler())
        model.chest=xyz(a.pivot("Ribs").basis.get_euler())
        for side in ["L","R"]:
            var knee=a.rest["Shin"+side]
            model.lengths.append(knee.distance_to(a.rest["Thigh"+side]))
            model.lengths.append(knee.distance_to(a.rest["Foot"+side]))
        var tr=a.transforms()
        var vertices=PackedVector3Array()
        for j in ids(a):vertices.append(a.to_global(a.deform(j,tr)))
        f.store_buffer(vertices.to_byte_array())
        model.count=vertices.size()
        event.legs.append(model)
    f.close()
    event.surface_sha256=FileAccess.get_sha256(path)

func play(lab,tag,camera,count):
    lab.neutral()
    lab.tap(camera)
    lab.motion.history.clear()
    await lab.record(tag+"-ready",5)
    lab.tap(KEY_W)
    await lab.record(tag+"-walk",count)
    lab.tap(KEY_W)
    await lab.record(tag+"-stop",36)

func sample(lab):
    lab.who=0
    lab.pair=true
    lab.tap(KEY_3)
    await play(lab,"profile",KEY_F3,72)
    await play(lab,"oblique",KEY_F5,55)
    for j in 2:
        for k in MIX:lab.change(k,MIX[k])
        lab.tap(KEY_TAB)
    await play(lab,"mix0",KEY_F8,42)
    lab.tap(KEY_N);lab.tap(KEY_TAB)
    await play(lab,"mix1",KEY_F8,42)
    lab.tap(KEY_TAB);lab.tap(KEY_N)
    lab.both(KEY_0)
    for k in PROPORTION:lab.change(k,PROPORTION[k])
    lab.tap(KEY_TAB)
    lab.change("WeightShift",-.75)
    lab.change("Femur",.75)
    lab.change("Shin",-.25)
    lab.tap(KEY_TAB)
    lab.neutral()
    lab.tap(KEY_F2)
    await lab.record("balance-ready",12)
    lab.tap(KEY_W)
    await lab.record("balance-walk",34)
    lab.tap(KEY_F10)
    await lab.record("balance-saved",6)
    lab.tap(KEY_W)
    await lab.record("balance-stop",36)
    lab.tap(KEY_N)
    await play(lab,"ratio",KEY_F5,53)
    lab.tap(KEY_N)
    lab.both(KEY_0)
    await play(lab,"tap",KEY_F3,2)
    lab.neutral()
    lab.tap(KEY_F5)
    await lab.record("crouch-ready",5)
    lab.tap(KEY_C)
    await lab.record("crouch-down",15)
    lab.tap(KEY_W)
    await lab.record("crouch-walk",42)
    lab.tap(KEY_W)
    await lab.record("crouch-stop",36)
    lab.tap(KEY_C)
    await lab.record("crouch-up",16)
