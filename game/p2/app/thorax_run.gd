extends RefCounted
const FIELDS=["RibDepth","RibWidth","Pectoral","Chest","ChestWidth","ChestHeight","ChestSet","ChestProfile","Abdominal","Waist"]
static func both(lab,key,x):
    for i in 2:
        lab.change(key,x)
        lab.tap(KEY_TAB)
static func study(lab,name,frames=9):
    await lab.record(name,frames)
static func sample(lab):
    lab.neutral()
    lab.who=0
    lab.pair=true
    lab.both(KEY_0)
    lab.tap(KEY_D)
    await study(lab,"rest",12)
    lab.tap(KEY_Z)
    await study(lab,"section",20)
    lab.tap(KEY_Z)
    for field in FIELDS:
        for value in [-1.,.5,1.]:
            both(lab,field,value)
            await study(lab,field+str(roundi(4*value)))
        lab.tap(KEY_Z)
        await study(lab,field+"-cut",12)
        lab.tap(KEY_Z)
        lab.tap(KEY_N)
        await study(lab,field+"-far",6)
        lab.tap(KEY_N)
        both(lab,field,0.)
    lab.both(KEY_0)
    lab.orbit=PI*.5
    lab.zoom=.86
    for value in [-1.,0.,1.]:
        both(lab,"Chest",value)
        await study(lab,"side"+str(roundi(value)),12)
    lab.tap(KEY_D)
    for field in FIELDS:both(lab,field,-1.)
    await study(lab,"minimum")
    for field in FIELDS:both(lab,field,1.)
    await study(lab,"maximum")
    lab.tap(KEY_N)
    await study(lab,"maximum-far")
    lab.tap(KEY_N)
    lab.both(KEY_0)
    # Maximum anterior edits, smaller head. Compare the same movement at both distances.
    for field in ["RibDepth","RibWidth","Chest","ChestSet","ChestWidth","ChestHeight","Pectoral","ChestProfile"]:both(lab,field,1.)
    both(lab,"Skull",-1.)
    both(lab,"Ear",-1.)
    lab.both(KEY_Y);lab.both(KEY_Y)
    lab.tap(KEY_D)
    for i in 2:
        var prefix="long"+str(i)
        lab.head_clock=lab.rig_frame
        for a in lab.people:
            a.previous=0.
            a.swing=0.
            a.angular=0.
        lab.tap(KEY_Q)
        await study(lab,prefix+"-start",12)
        lab.tap(KEY_B);lab.tap(KEY_J)
        await study(lab,prefix+"-blink",18)
        lab.tap(KEY_J)
        await study(lab,prefix+"-turn",8)
        lab.tap(KEY_Q)
        await study(lab,prefix+"-settle",34)
        lab.tap(KEY_N)
    lab.both(KEY_Y);lab.both(KEY_Y)
    lab.both(KEY_0)
    # Interior profile separate from the binary corner cases and individual calibration.
    var mix=[-.25,.5,.75,.5,-.75,.25,.5,-.25,.75,-.25]
    for i in FIELDS.size():both(lab,FIELDS[i],mix[i])
    lab.orbit=.60
    for layer in ["mixed","ribs","fan","fascia"]:
        await study(lab,layer,14)
        lab.tap(KEY_L)
    lab.tap(KEY_Z)
    await study(lab,"mixed-cut",16)
    lab.tap(KEY_Z)
    lab.change("ChestHeight",-.75)
    await study(lab,"isolated",12)
    lab.tap(KEY_F2)
    lab.tap(KEY_R)
    await study(lab,"raise",14)
    lab.tap(KEY_R)
    await study(lab,"down",14)
    lab.tap(KEY_D)
    lab.tap(KEY_F10)
    await study(lab,"save",9)

static func capture(lab,event):
    event.chart=lab.chart.visible
    for i in 2:
        var a=lab.people[i]
        var lod=int(a.far_view)
        a.ensure_tissues()
        var measurements=[]
        for index in [lod,2,3,4]:
            var pos=a.meshes[index].mesh.surface_get_arrays(0)[0]
            var buf=pos.to_byte_array()
            var h=HashingContext.new()
            h.start(HashingContext.HASH_SHA256)
            h.update(buf)
            var token=h.finish().hex_encode()
            measurements.append(token)
            var path=lab.folder.path_join(token+".raw")
            if not FileAccess.file_exists(path):
                var f=FileAccess.open(path,FileAccess.WRITE)
                f.store_buffer(buf)
                f.close()
        event.models[i].parts=measurements
        var fk=a.transforms()
        var ref=a.meshes[3].mesh.surface_get_arrays(0)[0]
        var ends=[]
        for band in [4,16,27,29,31,49,51,53]:
            for offset in [0,60]:
                var j=70*a.fibre_index(band)+offset
                var part=Vector3.ZERO
                for p in range(j*4,j*4+4):
                    part+=(fk[a.idx[3][p]]*ref[j])*a.wts[3][p]
                ends.append(lab.triple(a.to_global(part)))
        event.models[i].attachments=ends
