extends RefCounted
const FIELDS=["Biceps","Triceps","Flexors","Extensors"]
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
    await study(lab,"arm-rest",25)
    for name in ["bone","muscle","support","skin"]:
        lab.tap(KEY_L)
        await study(lab,"arm-"+name,20)
    lab.tap(KEY_F)
    await study(lab,"arm-base",30)
    for field in FIELDS:
        for value in [-1.,.5,1.]:
            both(lab,field,value)
            await study(lab,"arm-"+field+str(roundi(4*value)),12)
        lab.tap(KEY_F)
        await study(lab,"arm-"+field,11)
        lab.tap(KEY_F)
        both(lab,field,0.)
    for field in FIELDS:both(lab,field,1.)
    await study(lab,"arm-combined",24)
    lab.tap(KEY_N)
    await study(lab,"arm-far",18)
    lab.tap(KEY_N)
    both(lab,"Fat",1.)
    both(lab,"ArmShare",1.)
    await study(lab,"arm-fat",24)
    lab.change("Triceps",-.5)
    await study(lab,"arm-isolated",24)
    lab.tap(KEY_F)
    lab.tap(KEY_F2)
    lab.tap(KEY_R)
    await study(lab,"arm-raise",22)
    lab.tap(KEY_T)
    await study(lab,"arm-twist",22)
    lab.tap(KEY_R)
    lab.tap(KEY_T)
    await study(lab,"arm-down",22)
    lab.tap(KEY_D)
    lab.tap(KEY_Y)
    lab.tap(KEY_J)
    lab.tap(KEY_B)
    lab.tap(KEY_F10)
    await study(lab,"arm-saved",10)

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
        for path in a.meta.arm_paths.Muscle:
            var pair=[]
            for first in [int(path[3]),int(path[4])-16]:
                var mean=Vector3.ZERO
                for j in range(first,first+16):
                    for p in range(j*4,j*4+4):
                        mean+=(fk[a.idx[3][p]]*ref[j])*a.wts[3][p]
                pair.append(lab.triple(a.to_global(mean/16.)))
            ends.append(pair)
        event.models[i].attachments=ends
        var joints={}
        for n in a.rest:joints[n]=lab.triple(a.rest[n])
        event.models[i].joints=joints
