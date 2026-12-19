extends RefCounted
static func both(lab,key,x):
    for i in 2:
        lab.change(key,x)
        lab.tap(KEY_TAB)
static func sample(lab):
    lab.neutral()
    lab.who=0
    lab.pair=true
    lab.both(KEY_0)
    lab.tap(KEY_D)
    await lab.record("rest",16)
    for field in ["Biceps","Quadriceps","Fat","Distribution","ArmShare"]:
        for value in [.5,1.,-1.,0.]:
            both(lab,field,value)
            var name=field+"-"+str(roundi(4*value))
            await lab.record(name,11)
            if value==1.:
                lab.tap(KEY_L);lab.tap(KEY_L)
                await lab.record(name+"-muscle",10)
                lab.tap(KEY_L)
                await lab.record(name+"-support",10)
                lab.tap(KEY_L)
                lab.tap(KEY_N)
                await lab.record(name+"-far",10)
                lab.tap(KEY_N)
    lab.tap(KEY_F3)
    for value in [-1.,0.,1.]:
        both(lab,"Distribution",value)
        await lab.record("side-"+str(roundi(4*value)),12)
    lab.both(KEY_0)
    lab.tap(KEY_F5)
    for field in ["Biceps","Quadriceps","Abdominal","Fat","ArmShare","Distribution"]:
        both(lab,field,-1.)
    await lab.record("minimum",16)
    lab.tap(KEY_N)
    await lab.record("minimum-far",16)
    lab.tap(KEY_N)
    lab.both(KEY_0)
    lab.tap(KEY_F6)
    lab.zoom=.76
    for field in ["Skull","Lid","Brow","Cheek","Age","Nose","Lip","Ear","Jaw"]:both(lab,field,1.)
    await lab.record("ears",14)
    lab.tap(KEY_B);lab.tap(KEY_J)
    await lab.record("blink-open",18)
    lab.tap(KEY_J)
    lab.both(KEY_0)
    lab.tap(KEY_D)
    # New combination outside the Cartesian calibration grid.
    for entry in [["ArmShare",.75],["Distribution",-.5],["Fat",.25],["Biceps",.5],["Quadriceps",.25],["Abdominal",.5]]:
        both(lab,entry[0],entry[1])
    await lab.record("mix",14)
    lab.change("ArmShare",-.75)
    await lab.record("individual",12)
    lab.tap(KEY_F10)
    await lab.record("save",6)
static func capture(lab,event):
    for i in 2:
        var a=lab.people[i]
        var lod=int(a.far_view)
        event.models[i].target_ml=a.volume_target
        event.models[i].regional=a.allocation[lod]
        var buf=a.orig[lod].to_byte_array()
        var h=HashingContext.new()
        h.start(HashingContext.HASH_SHA256)
        h.update(buf)
        event.models[i].surface_sha=h.finish().hex_encode()
        if lab.capture=="volume":
            var path=lab.folder.path_join(event.models[i].surface_sha+".raw")
            if not FileAccess.file_exists(path):
                var f=FileAccess.open(path,FileAccess.WRITE)
                f.store_buffer(buf)
                f.close()
