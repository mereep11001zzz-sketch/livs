extends RefCounted
static func buf(file,x):
    var bytes=x.to_byte_array()
    file.store_32(bytes.size())
    file.store_buffer(bytes)
static func produce(a,folder,file_id):
    a.ensure_tissues()
    var tr=a.transforms()
    var tag=a.sex+str(int(a.far_view))
    var data=FileAccess.open(folder.path_join(file_id+".sample"),FileAccess.WRITE)
    var pivots=PackedVector3Array()
    for side in ["L","R"]:
        var hip=a.pivot("Thigh"+side)
        var knee=a.pivot("Shin"+side)
        pivots.append(hip.origin)
        pivots.append(knee.origin)
        pivots.append(hip.basis.z)
    buf(data,pivots)
    for k in [int(a.far_view),2,3,4]:
        var id=folder.path_join(tag+str(k)+".topo")
        var start=0
        var count=a.orig[k].size()
        if k>2:
            start=int(a.meta.thigh[["Muscle","Support"][k-3]][0][2])
        if not FileAccess.file_exists(id):
            var topo=FileAccess.open(id,FileAccess.WRITE)
            var index=a.library[a.sex][k+1][0][Mesh.ARRAY_INDEX]
            buf(topo,index)
            topo.store_32(start)
            topo.close()
        var arr=PackedVector3Array()
        arr.resize(count-start)
        for j in range(start,count):
            if k<2:
                arr[j]=a.deform(j,tr)
            else:
                var p=a.section_vertices[k][j]+a.thigh_fit.offset(k,j)
                # New thigh regions do not carry arm or foot blend shapes.
                var out=Vector3.ZERO
                for z in range(4*j,4*j+4):out+=(tr[a.idx[k][z]]*p)*a.wts[k][z]
                arr[j-start]=out
        buf(data,arr)
    data.close()
    return FileAccess.get_sha256(folder.path_join(file_id+".sample"))

var output
func snapshot(lab,event,last):
    if lab.hip.visible and lab.hip.skin:
        event.skin={"map":lab.hip.paint,"angle":lab.hip.angle_id,"samples":lab.hip.readings.duplicate(true)}
    elif lab.hip.visible:
        event.hip={"side":lab.hip.side,"angle":lab.hip.angle_id,"data":lab.hip.readings.duplicate(true)}
        for item in event.hip.data:
            for part in ["RF","Add"]:item[part].erase("marker")
    if lab.thigh.visible:
        event.section={"areas_cm2":lab.thigh.metrics.duplicate(true),"side":lab.thigh.side,"fraction":lab.thigh.LEVELS[lab.thigh.level]}
    if not last and not event.stage.begins_with("move-"):return
    for a in lab.people:
        var tag=a.sex+str(int(a.far_view))
        var stem="%s-%04d"%[tag,event.n]
        var digest=produce(a,lab.folder,stem)
        var row={"rig":tag,"stem":stem,"digest":digest,"step":event.n,"profile":event.stage,"pose":[a.crouched,a.gait],"allocation":a.allocation[0],"parameters":a.options}
        output.store_line(JSON.stringify(row))
    output.flush()

func sample(lab):
    output=FileAccess.open(lab.folder.path_join("models.jsonl"),FileAccess.WRITE)
    lab.neutral()
    lab.who=0
    lab.both(KEY_0)
    for lod in 2:
        var prefix="low-" if lod else "full-"
        if lod:lab.tap(KEY_N)
        lab.tap(KEY_6)
        await lab.record(prefix+"base",20)
        for side in ["L","R"]:
            if side=="R":lab.tap(KEY_8)
            for level in 5:
                lab.tap(KEY_RIGHT)
                await lab.record(prefix+side+str(lab.thigh.level),6)
        lab.tap(KEY_8)
        lab.change("Quadriceps",1.)
        await lab.record(prefix+"only-M",12)
        lab.tap(KEY_TAB)
        lab.change("Quadriceps",1.)
        lab.tap(KEY_TAB)
        await lab.record(prefix+"high",18)
        var profiles=[{"Quadriceps":.5},{"Quadriceps":-1.},{"Fat":1.},{"Fat":1.,"Distribution":1.},{"Pelvis":-.5,"Femur":.5,"Quadriceps":.75,"ArmShare":-.25,"Glute":.25,"Fat":-.25}]
        var titles=["mid","low","fat","transfer","mix"]
        for j in profiles.size():
            for i in 2:
                lab.tap(KEY_0)
                for key in profiles[j]:lab.change(key,profiles[j][key])
                lab.tap(KEY_TAB)
            await lab.record(prefix+titles[j],15)
        lab.both(KEY_0)
        lab.tap(KEY_6)
        lab.tap(KEY_F5)
        await lab.record(prefix+"skin",10)
        for k in 3:
            lab.tap(KEY_L)
            await lab.record(prefix+lab.LAYERS[lab.layer],10)
        lab.tap(KEY_L)
        lab.tap(KEY_F3)
        lab.tap(KEY_C)
        await lab.record("move-"+prefix+"crouch",16)
        lab.tap(KEY_C)
        await lab.record("move-"+prefix+"up",15)
        lab.tap(KEY_W)
        await lab.record("move-"+prefix+"walk",40)
        lab.tap(KEY_W)
        await lab.record("move-"+prefix+"stop",34)
        lab.tap(KEY_F2)
        await lab.record(prefix+"rest",9)
    lab.tap(KEY_N)
    lab.tap(KEY_9)
    await lab.record("hip-front",26)
    lab.tap(KEY_T)
    await lab.record("hip-medial",18)
    lab.tap(KEY_C)
    await lab.record("move-hip-bend",19)
    lab.tap(KEY_T)
    await lab.record("hip-side",18)
    lab.tap(KEY_8)
    await lab.record("hip-right",15)
    lab.tap(KEY_C)
    await lab.record("move-hip-recover",16)
    lab.tap(KEY_W)
    await lab.record("move-hip-walk",41)
    lab.tap(KEY_W)
    await lab.record("move-hip-stop",34)
    lab.tap(KEY_T)
    for i in 2:
        lab.change("Pelvis",.5 if i==0 else -.5)
        lab.change("PelvisDepth",-.5 if i==0 else .5)
        lab.change("Femur",.25)
        lab.tap(KEY_TAB)
    await lab.record("hip-edited",24)
    lab.tap(KEY_9)
    lab.both(KEY_0)
    lab.tap(KEY_9)
    lab.tap(KEY_L)
    for lod in 2:
        var group="low" if lod else "full"
        if lod:lab.tap(KEY_N)
        await lab.record("skin-"+group+"-rest",15)
        lab.tap(KEY_M)
        lab.tap(KEY_C)
        await lab.record("move-"+group+"-compression",16)
        lab.tap(KEY_T)
        await lab.record("skin-"+group+"-fold",19)
        lab.tap(KEY_M)
        await lab.record("skin-"+group+"-plain",16)
        lab.tap(KEY_M)
        lab.tap(KEY_C)
        await lab.record("move-"+group+"-extend",17)
        lab.tap(KEY_T)
        lab.tap(KEY_W)
        await lab.record("move-"+group+"-gait",40)
        lab.tap(KEY_W)
        await lab.record("move-"+group+"-settle",32)
        lab.tap(KEY_M)
        lab.tap(KEY_T)
    lab.tap(KEY_9)
    output.close()
