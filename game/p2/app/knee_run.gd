extends RefCounted
var lists={}
const Track=preload("res://knee_track.gd")
func capture(lab,event):
    var path=lab.folder.path_join("%04d.surface"%event.n)
    var f=FileAccess.open(path,FileAccess.WRITE)
    event.knees=[]
    event.speed=lab.cadence
    event.view_id=lab.patella.angle_id if lab.patella.visible else -1
    event.show_leg=lab.patella.side if lab.patella.visible else ""
    event.travel=lab.stride.travel
    event.cuts=[]
    for a in lab.people:
        if lab.patella.visible:
            var side=lab.patella.side
            var origin=a.pivot("Shin"+side).origin
            var planes=[]
            for end in ["Thigh","Foot"]:
                var along=(a.pivot(end+side).origin-origin).normalized()
                var p=origin+along*.140
                var screen=lab.cam.unproject_position(a.to_global(p))
                var across=along.cross(lab.cam.global_basis.z).normalized()
                var edge=lab.cam.unproject_position(a.to_global(p+across*.05))
                planes.append([screen.x,screen.y,edge.x,edge.y,along.dot(lab.cam.global_basis.z)])
            event.cuts.append(planes)
        var lod=int(a.far_view)
        var tag=a.sex+str(lod)
        if not lists.has(tag):
            var ids=PackedInt32Array()
            var ref=a.library[a.sex][lod+1][0][0]
            for j in ref.size():
                if absf(ref[j].y-a.standard.ShinL.y)<.218:ids.append(j)
            lists[tag]=ids
        var tr=a.transforms()
        var raw=PackedVector3Array()
        for j in lists[tag]:raw.append(a.deform(j,tr))
        for joint in tr:raw.append_array([joint.basis.x,joint.basis.y,joint.basis.z,joint.origin])
        f.store_buffer(raw.to_byte_array())
        var values=[]
        var draw=a.sole_nodes.get(lod,a.body) if lab.layer==0 else a.body
        for j in 4:values.append(draw.get_blend_shape_value(12+j))
        event.knees.append({"area":lab.patella.readings[event.knees.size()] if lab.patella.visible else [],"weights":values,"subject":tag,"n":event.n,"stage":event.stage,"options":a.options,"count":lists[tag].size(),"bodies":tr.size(),"effective":a.crouched,"scale":lab.triple(a.scale),"left":Track.measure(a,"L"),"right":Track.measure(a,"R")})
    f.close()
    event.surface_sha256=FileAccess.get_sha256(path)

func compare(lab,label):
    for k in ["skin","bone","tendon"]:
        await lab.record(label+"-"+k,9)
        lab.tap(KEY_L)

func sample(lab):
    lab.who=0
    lab.pair=true
    lab.tap(KEY_7)
    await compare(lab,"rest")
    for j in 5:
        lab.tap(KEY_PERIOD)
        await lab.record("rise-"+str(j),4)
    await compare(lab,"mid")
    lab.tap(KEY_C)
    await lab.record("deep",12)
    await compare(lab,"deep")
    for j in 2:
        lab.tap(KEY_T)
        await compare(lab,["oblique","front"][j])
    lab.drag()
    await lab.record("orbit",6)
    lab.tap(KEY_SPACE);lab.tap(KEY_T)
    lab.tap(KEY_COMMA)
    await lab.record("less",6)
    lab.tap(KEY_C)
    await lab.record("release",16)
    lab.tap(KEY_W);lab.tap(KEY_6)
    await lab.record("slow",43)
    lab.tap(KEY_6)
    await compare(lab,"frozen")
    lab.tap(KEY_6)
    await lab.record("stride",18)
    lab.tap(KEY_8)
    await lab.record("stride",17)
    lab.tap(KEY_W)
    await lab.record("stop",35)
    lab.tap(KEY_8)
    for i in 2:
        var sign=1. if i==0 else -1.
        var values={"Femur":.75,"Shin":-.5,"Pelvis":-.25,"Quadriceps":-.75,"Fat":-.75}
        for key in values:
            lab.change(key,values[key]*sign)
        lab.tap(KEY_TAB)
    for label in ["near","far"]:
        if label=="far":lab.tap(KEY_8)
        lab.tap(KEY_C)
        await lab.record(label+"-squat",12)
        await compare(lab,label)
        lab.tap(KEY_W)
        await lab.record(label+"-walk",44)
        lab.tap(KEY_W)
        await lab.record(label+"-stop",35)
        lab.tap(KEY_C)
        await lab.record(label+"-stand",15)
        lab.tap(KEY_N)
    lab.tap(KEY_7)
    lab.tap(KEY_F3)
    lab.tap(KEY_C)
    await lab.record("full-squat",16)
    lab.tap(KEY_F10)
    await lab.record("saved",6)
