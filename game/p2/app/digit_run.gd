extends RefCounted
# The same controls as interactive use. Freeze at ten percent intervals.
func capture(lab,event):
    lab.distal.capture(lab,event)
    var motion=FileAccess.open(lab.folder.path_join("%04d.fk"%event.n),FileAccess.WRITE)
    event.angles=[]
    event.thumb_bend=[]
    for a in lab.people:
        event.angles.append(lab.fingers.angles(a))
        event.thumb_bend.append(lab.fingers.thumb_bend(a))
        if not a.visible:continue
        var data=PackedVector3Array()
        for t in a.transforms():
            var world=a.global_transform*t
            data.append_array([world.basis.x,world.basis.y,world.basis.z,world.origin])
        motion.store_buffer(data.to_byte_array())
    motion.close()
    event.fk_sha256=FileAccess.get_sha256(lab.folder.path_join("%04d.fk"%event.n))

func sample(lab):
    lab.who=0
    lab.pair=true
    lab.tap(KEY_4)
    await lab.record("open",12)
    for j in 10:
        lab.tap(KEY_PERIOD)
        await lab.record("curl-"+str(j+1),4)
        if j in [4,9]:
            lab.tap(KEY_L)
            await lab.record("structure-"+str(j+1),14)
            lab.tap(KEY_L)
            await lab.record("skin-"+str(j+1),10)
    for j in 10:
        lab.tap(KEY_COMMA)
        await lab.record("unfold-"+str(j+1),2)
    lab.tap(KEY_TAB)
    lab.tap(KEY_H)
    await lab.record("automatic",18)
    lab.tap(KEY_H)
    await lab.record("reopen",17)
    for i in 2:
        for k in ["Hand","Digits","Thenar","PalmDepth","FingerPad"]:
            lab.change(k,{"Hand":.75,"Digits":-.75,"Thenar":1.,"PalmDepth":-.50,"FingerPad":.5}[k])
        lab.tap(KEY_TAB)
    for l in 2:
        lab.orbit=-1.83
        var name="near" if l==0 else "far"
        await lab.record(name+"-open",9)
        lab.tap(KEY_H)
        await lab.record(name+"-shut",17)
        lab.tap(KEY_L)
        await lab.record(name+"-bones",12)
        lab.tap(KEY_L)
        lab.tap(KEY_H)
        await lab.record(name+"-release",15)
        lab.tap(KEY_N)
    lab.tap(KEY_4)
    for i in 2:
        var tag=lab.people[lab.who].sex
        lab.tap(KEY_G)
        await lab.record(tag+"-reach",30)
        lab.tap(KEY_K)
        await lab.record(tag+"-carry",26)
        lab.tap(KEY_G)
        await lab.record(tag+"-drop",30)
        lab.tap(KEY_G)
        lab.tap(KEY_TAB)
    lab.pair=true
    lab.tap(KEY_4)
    lab.tap(KEY_H)
    await lab.record("closing",8)
    lab.tap(KEY_F10)
    await lab.record("saved",7)
