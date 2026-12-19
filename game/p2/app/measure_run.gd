extends RefCounted
const CONTROLS=["HeadHeight","NeckLength","ThoraxLength","TrunkLength","PelvicHeight","UpperArm","Forearm","Femur","Shin","Wrist","Ankle","PelvisDepth","SkullDepth","Shoulders","Pelvis","Height","Skull","RibWidth","RibDepth"]
static func both(lab,name,v):
    for i in 2:
        lab.change(name,v)
        lab.tap(KEY_TAB)
static func sample(lab):
    lab.neutral()
    lab.who=0
    lab.pair=true
    lab.both(KEY_0)
    lab.tap(KEY_F2)
    lab.tap(KEY_M)
    await lab.record("reference",14)
    for field in CONTROLS:
        if field=="Wrist":lab.tap(KEY_F7)
        if field=="Ankle":lab.tap(KEY_F8)
        if field in ["PelvisDepth","SkullDepth","RibDepth"]:lab.tap(KEY_F3)
        if field=="Skull":lab.tap(KEY_F6)
        if field=="SkullDepth":lab.tap(KEY_F9)
        for sign in [-1.,1.]:
            both(lab,field,sign)
            await lab.record(field+("-low" if sign<0 else "-high"),7)
        both(lab,field,0.)
        lab.tap(KEY_F2)
    lab.both(KEY_0)
    for item in [["UpperArm",.75],["Forearm",-.5],["TrunkLength",.5],["Femur",.5],["Shin",-.25],["Shoulders",.5],["Pelvis",.25],["Ankle",.5],["Wrist",-.5],["PelvisDepth",.25],["SkullDepth",-.25],["NeckLength",.5],["HeadHeight",-.25],["ThoraxLength",.25],["PelvicHeight",.25]]:
        both(lab,item[0],item[1])
    await lab.record("athlete",15)
    lab.tap(KEY_L)
    await lab.record("links",12)
    lab.tap(KEY_L)
    await lab.record("tendons",10)
    lab.tap(KEY_L)
    await lab.record("sheet",10)
    lab.tap(KEY_L)
    lab.tap(KEY_N)
    await lab.record("light",12)
    lab.tap(KEY_N)
    lab.tap(KEY_W)
    await lab.record("stride",26)
    lab.tap(KEY_W)
    await lab.record("stop",14)
    lab.tap(KEY_C)
    await lab.record("low",14)
    lab.tap(KEY_C)
    await lab.record("stand",14)
    lab.tap(KEY_R)
    lab.tap(KEY_T)
    await lab.record("lift",16)
    lab.tap(KEY_R)
    lab.tap(KEY_T)
    await lab.record("lower",14)
    lab.tap(KEY_M)
    lab.tap(KEY_F6)
    lab.tap(KEY_B)
    lab.tap(KEY_J)
    await lab.record("face",15)
    lab.tap(KEY_J)
    await lab.record("return",12)
    lab.tap(KEY_F2)
    for i in 2:
        for lod in 2:
            var key="pass-"+str(i)+"-"+str(lod)
            lab.tap(KEY_G)
            await lab.record(key+"-hold",29)
            lab.tap(KEY_K)
            await lab.record(key+"-carry",26)
            lab.tap(KEY_G)
            await lab.record(key+"-free",29)
            lab.tap(KEY_G)
            lab.tap(KEY_N)
        lab.tap(KEY_TAB)
    lab.tap(KEY_V)
    lab.tap(KEY_F2)
    lab.both(KEY_0)
    for item in [["UpperArm",-1.],["Forearm",-1.],["Shoulders",-1.],["Height",1.]]:
        both(lab,item[0],item[1])
    await lab.record("outside",12)
    for i in 2:
        lab.tap(KEY_G)
        await lab.record("short-"+str(i),29)
        lab.tap(KEY_K)
        await lab.record("denied-"+str(i),6)
        lab.tap(KEY_G)
        lab.tap(KEY_TAB)
    lab.tap(KEY_V)
    lab.tap(KEY_F2)
    lab.tap(KEY_M)
    lab.both(KEY_0)
    # Interior combination held out from the corrective poses.
    for pair in [["UpperArm",-.25],["Forearm",.75],["NeckLength",-.5],["ThoraxLength",.75],["TrunkLength",-.25],["PelvicHeight",-.5],["Shin",.5],["Femur",-.25],["Ankle",-.75],["Wrist",.75],["HeadHeight",.5],["SkullDepth",.25],["PelvisDepth",-.5],["Shoulders",-.25]]:
        both(lab,pair[0],pair[1])
    await lab.record("unseen",12)
    lab.change("UpperArm",.75)
    await lab.record("independent",12)
    lab.tap(KEY_M)
    lab.tap(KEY_F5)
    lab.both(KEY_Y)
    lab.tap(KEY_F10)
    await lab.record("saved-segments",10)

static func capture(lab,event):
    event.markers=lab.markers.visible
    for i in 2:
        var a=lab.people[i]
        if not a.visible:continue
        var m=event.models[i]
        m.pivots={}
        m.screen={}
        m.unreachable=a.cannot_reach
        for b in a.rest:
            if b.begins_with("Tip") or b.begins_with("Digit"):continue
            var p=a.to_global(a.pivot(b).origin)
            var uv=lab.cam.unproject_position(p)
            m.pivots[b]=lab.triple(p)
            m.screen[b]=[uv.x,uv.y]
        var tr=a.transforms()
        var v=PackedVector3Array()
        var lod=int(a.far_view)
        for j in a.orig[lod].size():v.append(a.to_global(a.deform(j,tr)))
        var buf=v.to_byte_array()
        var h=HashingContext.new()
        h.start(HashingContext.HASH_SHA256)
        h.update(buf)
        var sha=h.finish().hex_encode()
        m.world_sha=sha
        var path=lab.folder.path_join(sha+".raw")
        if not FileAccess.file_exists(path):
            var f=FileAccess.open(path,FileAccess.WRITE)
            f.store_buffer(buf)
            f.close()
