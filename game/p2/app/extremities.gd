extends RefCounted
# Candidate H08. Send the same key events as manual comparison and save the
# deformed vertices after the final pose. Called only during this test.
const HAND=["Hand","PalmDepth","Digits","FingerPad","Thenar"]
const FOOT=["FootWidth","Instep","Toes","ToePad","Heel"]
var groups={}
func indices(a):
    var lod=int(a.far_view)
    var tag=a.sex+str(lod)
    if not groups.has(tag):
        var v=a.library[a.sex][lod+1][0][0]
        var ids=PackedInt32Array()
        for j in v.size():
            var p=v[j]
            if p.y<.15 or (absf(p.x)>.217 and p.y<a.standard.HandL.y+.057):ids.append(j)
        groups[tag]=ids
    return groups[tag]

func capture(lab,event):
    var path=lab.folder.path_join("%04d.surface"%event.n)
    var file=FileAccess.open(path,FileAccess.WRITE)
    for i in 2:
        var a=lab.people[i]
        if not a.visible:continue
        var tf=a.transforms()
        var vertices=PackedVector3Array()
        for id in indices(a):vertices.append(a.to_global(a.deform(id,tf)))
        var data=vertices.to_byte_array()
        file.store_buffer(data)
        event.models[i].distal=vertices.size()
        event.models[i].support_mm=a.region_height.map(func(x):return x*1000.)
        event.models[i].pivots={}
        for bone in ["HandL","Digit0L","Tip0L","Digit1L","Tip1L","FootL"]:
            event.models[i].pivots[bone]=lab.triple(a.to_global(a.pivot(bone).origin))
    file.close()
    event.surface_sha256=FileAccess.get_sha256(path)

func apply(lab,key,value):
    for i in 2:
        lab.change(key,value)
        lab.tap(KEY_TAB)

func sample(lab):
    lab.neutral()
    lab.pair=true
    lab.who=0
    for set_id in 2:
        var names=HAND if not set_id else FOOT
        lab.tap(KEY_1 if not set_id else KEY_2)
        for name in names:
            lab.both(KEY_0)
            for n in [-1.,0.,1.]:
                apply(lab,name,n)
                await lab.record(name+["-min","-base","-max"][int(n)+1],7)
            if name=="Thenar":
                lab.orbit=-.78
                await lab.record("web",7)
                lab.orbit=0.
        lab.both(KEY_0)
    for i in 2:
        for n in HAND+FOOT:
            lab.change(n,[.75,-.5,-.75,.5,1.,.5,.75,.25,-.75,-.75][(HAND+FOOT).find(n)])
        lab.tap(KEY_TAB)
    for lod in 2:
        var prefix="lod"+str(lod)+"-"
        lab.pair=true
        lab.tap(KEY_2)
        await lab.record(prefix+"heel",10)
        lab.tap(KEY_C)
        await lab.record(prefix+"squat",15)
        lab.tap(KEY_C)
        await lab.record(prefix+"stand",14)
        lab.tap(KEY_F8);lab.tap(KEY_W)
        await lab.record(prefix+"walk",42)
        lab.tap(KEY_W)
        await lab.record(prefix+"stop",12)
        lab.neutral()
        lab.tap(KEY_1);lab.tap(KEY_H)
        await lab.record(prefix+"close",14)
        lab.tap(KEY_H)
        await lab.record(prefix+"open",14)
        for actor in 2:
            var name=lab.people[actor].sex+str(lod)
            lab.tap(KEY_G)
            await lab.record(name+"-reach",30)
            lab.tap(KEY_K)
            await lab.record(name+"-carry",26)
            if actor==1 and lod==1:
                lab.tap(KEY_B);lab.tap(KEY_F10)
                await lab.record("saved",5)
            lab.tap(KEY_G)
            await lab.record(name+"-release",30)
            lab.tap(KEY_G)
            lab.tap(KEY_TAB)
        lab.tap(KEY_N)
