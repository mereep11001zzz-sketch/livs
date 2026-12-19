extends RefCounted
static func sample(lab):
    lab.neutral()
    lab.pair=true
    lab.who=0
    lab.both(KEY_0)
    for i in 2:
        for lod in 2:
            var name=["M","F"][i]+str(lod)+"-"
            lab.tap(KEY_S)
            await lab.record(name+"rest",16)
            lab.tap(KEY_M)
            lab.tap(KEY_R)
            await lab.record(name+"half",5)
            await lab.record(name+"raised",19)
            lab.tap(KEY_M)
            for layer in ["bone","muscle","support","skin"]:
                lab.tap(KEY_L)
                await lab.record(name+layer,11)
            lab.tap(KEY_R)
            await lab.record(name+"down",13)
            lab.tap(KEY_W)
            await lab.record(name+"walk",32)
            lab.tap(KEY_W)
            await lab.record(name+"stop",12)
            lab.tap(KEY_G)
            lab.tap(KEY_S)
            await lab.record(name+"reach",17)
            await lab.record(name+"hold",15)
            lab.tap(KEY_K)
            await lab.record(name+"carry",30)
            lab.tap(KEY_M)
            await lab.record(name+"edges",13)
            lab.tap(KEY_G)
            lab.tap(KEY_S)
            await lab.record(name+"release",30)
            lab.tap(KEY_G)
            lab.tap(KEY_N)
        lab.tap(KEY_TAB)
