extends RefCounted
# Drive the same actions as the editable test panel. This never opens the normal profile.
static func sample(lab):
    lab.neutral()
    lab.who=0
    lab.pair=true
    lab.hair_id=[0,0]
    lab.wardrobe()
    lab.tap(KEY_F6)
    lab.zoom=.76
    lab.both(KEY_0)
    for profile in [0,-1,1,2]:
        lab.orbit=0.
        if profile:
            lab.both(KEY_0)
            for name in ["Skull","Lid","Brow","Cheek","Age","Nose","Lip","Ear","Jaw"]:
                var value=profile if profile!=2 else (.75 if name in ["Brow","Nose","Lip","Cheek"] else -.5)
                for i in 2:
                    lab.change(name,value)
                    lab.tap(KEY_TAB)
                await lab.record("edit-%d-%s"%[profile,name],2)
        for lod in 2:
            var label="face-%d-%d-"%[profile,lod]
            lab.orbit=0.
            await lab.record(label+"rest",6)
            lab.tap(KEY_B)
            await lab.record(label+"blink",17)
            lab.tap(KEY_J)
            await lab.record(label+"open",15)
            lab.tap(KEY_B)
            await lab.record(label+"both",17)
            for i in 16:
                lab.orbit=lerpf(0.,1.49,float(i)/15.)
                await lab.record(label+"angle",1)
            lab.tap(KEY_J)
            await lab.record(label+"shut",13)
            lab.orbit=0.
            await lab.record(label+"return",5)
            lab.tap(KEY_N)
    lab.both(KEY_0)
    lab.both(KEY_X)
    lab.tap(KEY_J)
    await lab.record("special-open",13)
    lab.tap(KEY_B)
    await lab.record("special-both",16)
    lab.tap(KEY_J)
    await lab.record("special-return",14)
    lab.both(KEY_X)
    lab.both(KEY_Y)
    lab.tap(KEY_Q);lab.tap(KEY_J)
    await lab.record("turn-open",15)
    lab.tap(KEY_B)
    await lab.record("turn-both",17)
    lab.tap(KEY_Q);lab.tap(KEY_J)
    await lab.record("settle",25)
